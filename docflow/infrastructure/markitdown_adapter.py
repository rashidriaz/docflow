import io
import re
import threading
import zipfile
from pathlib import Path

from docflow.domain.ports.llm_port import ILLMProvider

# Matches markitdown's placeholder for embedded images: ![alt](data:image/TYPE;base64...)
_PLACEHOLDER_RE = re.compile(r'!\[.*?\]\(data:image/[^;]+;base64\.\.\.\)', re.DOTALL)

# pandas renders missing xlsx cells as the literal string "NaN" in the HTML/markdown table
_NAN_CELL_RE = re.compile(r'\bNaN\b')


class MarkItDownAdapter:
    """IDocumentConverter backed by Microsoft markItDown."""

    def __init__(
        self,
        llm_provider: ILLMProvider,
        enable_plugins: bool = False,
        ocr_language: str | None = None,
    ) -> None:
        from markitdown import MarkItDown

        client = llm_provider.get_openai_compatible_client() if llm_provider.is_available() else None
        model = llm_provider.get_model_name() if llm_provider.is_available() else None
        self._md = MarkItDown(
            llm_client=client,
            llm_model=model,
            enable_plugins=enable_plugins,
        )
        self._ocr_language = ocr_language

    def convert(self, source_path: Path, output_path: Path) -> None:
        suffix = source_path.suffix.lower()
        if self._ocr_language and suffix == ".pdf":
            text = self._convert_pdf_inline(source_path)
        else:
            result = self._md.convert(str(source_path))
            text = result.text_content
            if suffix == ".xlsx":
                text = _NAN_CELL_RE.sub("", text)
            if self._ocr_language:
                if _PLACEHOLDER_RE.search(text):
                    text = self._replace_placeholders(source_path, text)
                elif suffix == ".xlsx":
                    text = self._insert_xlsx_sheet_images(source_path, text)
        output_path.write_text(text, encoding="utf-8")

    def _convert_pdf_inline(self, source_path: Path) -> str:
        # Re-run markitdown's own per-page PDF extraction (instead of calling
        # its whole-document convert()) so each page's OCR'd images land right
        # after that page's text, keeping output order == document order.
        # Deliberately NOT wrapped in a broad try/except: a failure here should
        # surface as a visible per-file error (use_case catches it), not silently
        # fall back to a no-OCR conversion that looks like images were skipped.
        import pdfminer.high_level
        import pdfplumber
        import pypdfium2 as pdfium
        from pypdfium2.raw import FPDF_PAGEOBJ_IMAGE
        from markitdown.converters._pdf_converter import (
            _extract_form_content_from_words,
            _merge_partial_numbering_lines,
        )

        image_doc = pdfium.PdfDocument(str(source_path))
        chunks = []
        with pdfplumber.open(str(source_path)) as pdf:
            for page_idx, page in enumerate(pdf.pages):
                page_text = _extract_form_content_from_words(page)
                if page_text is None:
                    # Match markitdown's own fallback: pdfminer gives better
                    # prose/table spacing than pdfplumber's plain extract_text.
                    page_text = pdfminer.high_level.extract_text(
                        str(source_path), page_numbers=[page_idx]
                    )
                page.close()
                if page_text and page_text.strip():
                    chunks.append(page_text.strip())

                for obj in image_doc[page_idx].get_objects(filter=(FPDF_PAGEOBJ_IMAGE,)):
                    try:
                        ocr_text = self._ocr_image(obj.get_bitmap().to_pil())
                    except Exception:
                        ocr_text = ""
                    if ocr_text:
                        chunks.append(ocr_text)

        text = _merge_partial_numbering_lines("\n\n".join(chunks).strip())
        return text if text else self._md.convert(str(source_path)).text_content

    def _insert_xlsx_sheet_images(self, source_path: Path, text: str) -> str:
        import openpyxl

        try:
            wb = openpyxl.load_workbook(source_path)
        except Exception:
            return text

        for ws in wb.worksheets:
            images = getattr(ws, "_images", None)
            if not images:
                continue
            ocr_texts = []
            for img in images:
                try:
                    from PIL import Image
                    pil_img = Image.open(io.BytesIO(img._data()))
                    ocr_text = self._ocr_image(pil_img)
                except Exception:
                    ocr_text = ""
                if ocr_text:
                    ocr_texts.append(ocr_text)
            if not ocr_texts:
                continue

            heading = f"## {ws.title}\n"
            insert_at = text.find(heading)
            if insert_at == -1:
                continue
            next_heading = text.find("\n## ", insert_at + len(heading))
            insert_at = len(text) if next_heading == -1 else next_heading
            block = "\n\n" + "\n\n".join(ocr_texts)
            text = text[:insert_at] + block + text[insert_at:]

        return text

    def _replace_placeholders(self, source_path: Path, text: str) -> str:
        images = self._extract_images(source_path)
        if not images:
            return text
        ocr_texts = [self._ocr_image(img) for img in images]
        idx = 0

        def _sub(match: re.Match) -> str:
            nonlocal idx
            result = ocr_texts[idx] if idx < len(ocr_texts) else ""
            idx += 1
            return result

        return _PLACEHOLDER_RE.sub(_sub, text)

    def _extract_images(self, source_path: Path) -> list:
        from PIL import Image

        suffix = source_path.suffix.lower()
        images = []

        if suffix in (".docx", ".pptx"):
            media_prefix = "word/media/" if suffix == ".docx" else "ppt/media/"
            try:
                with zipfile.ZipFile(source_path) as z:
                    for name in sorted(n for n in z.namelist() if n.startswith(media_prefix)):
                        try:
                            images.append(Image.open(io.BytesIO(z.read(name))).copy())
                        except Exception:
                            pass
            except Exception:
                pass

        return images

    def _ocr_image(self, img) -> str:
        import pytesseract
        from docflow.infrastructure.tesseract_adapter import _setup_tesseract

        pytesseract.pytesseract.tesseract_cmd = _setup_tesseract()
        result = [""]

        def _run() -> None:
            try:
                result[0] = pytesseract.image_to_string(img, lang=self._ocr_language)
            except Exception as exc:
                result[0] = f"[OCR error: {exc}]"

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        t.join(timeout=30)
        return result[0].strip()
