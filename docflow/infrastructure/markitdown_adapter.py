import io
import re
import threading
import zipfile
from pathlib import Path

from docflow.domain.ports.llm_port import ILLMProvider

# Matches markitdown's placeholder for embedded images: ![alt](data:image/TYPE;base64...)
_PLACEHOLDER_RE = re.compile(r'!\[.*?\]\(data:image/[^;]+;base64\.\.\.\)', re.DOTALL)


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
        result = self._md.convert(str(source_path))
        text = result.text_content
        if self._ocr_language and _PLACEHOLDER_RE.search(text):
            text = self._replace_placeholders(source_path, text)
        output_path.write_text(text, encoding="utf-8")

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

        elif suffix == ".pdf":
            try:
                import pypdfium2 as pdfium
                pdf = pdfium.PdfDocument(str(source_path))
                for page in pdf:
                    bitmap = page.render(scale=2)
                    images.append(bitmap.to_pil())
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
