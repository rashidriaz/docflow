from pathlib import Path

from docflow.infrastructure.tesseract_adapter import _setup_tesseract


class DoclingAdapter:
    """IDocumentConverter for PDFs, backed by docling.

    Replaces MarkItDown's flat-text PDF path: docling runs real layout and
    table-structure analysis, so tables round-trip as actual markdown tables
    instead of degrading into stray "NaN" text. OCR (when enabled) reuses the
    same bundled tesseract.exe as TesseractOCRAdapter, so no new offline model
    has to be bundled for text recognition -- only docling's own layout/table
    models, which still need to be verified as bundleable for the PyInstaller
    build (see prototype/FINDINGS.md).
    """

    def __init__(self, ocr_language: str | None = None) -> None:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_table_structure = True
        pipeline_options.do_ocr = bool(ocr_language)
        pipeline_options.generate_picture_images = bool(ocr_language)
        if ocr_language:
            pipeline_options.ocr_options = TesseractCliOcrOptions(
                lang=[ocr_language], tesseract_cmd=_setup_tesseract()
            )

        self._ocr_language = ocr_language
        self._converter = DocumentConverter(
            format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
        )

    def convert(self, source_path: Path, output_path: Path) -> None:
        # Deliberately not wrapped in try/except: a conversion failure must
        # surface as a visible per-file error (use_case catches it), never a
        # silently skipped or partial page.
        result = self._converter.convert(str(source_path))
        doc = result.document
        text = doc.export_to_markdown()
        if self._ocr_language:
            text = self._fill_unread_pictures(doc, text)
        output_path.write_text(text, encoding="utf-8")

    def _fill_unread_pictures(self, doc, text: str) -> str:
        # docling only OCRs a page when that page has no native text layer, so
        # an embedded picture on an otherwise-text page is silently skipped --
        # never even attempted. That's worse than a misread: it's a dropped
        # image the old MarkItDown adapter used to guarantee OCR coverage for.
        # Every unread picture becomes its own "<!-- image -->" placeholder in
        # export order, so replacing them in order lines each one back up with
        # its picture.
        placeholder = "<!-- image -->"
        if placeholder not in text:
            return text

        parts = text.split(placeholder)
        pictures = [p for p in doc.pictures if not p.captions]
        rebuilt = [parts[0]]
        for i, picture in enumerate(pictures):
            if i + 1 >= len(parts):
                break
            img = picture.get_image(doc)
            ocr_text = self._ocr_image(img) if img else ""
            rebuilt.append(ocr_text if ocr_text else placeholder)
            rebuilt.append(parts[i + 1])
        rebuilt.extend(parts[len(pictures) + 1:])
        return "".join(rebuilt)

    def _ocr_image(self, img) -> str:
        import threading
        import pytesseract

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
