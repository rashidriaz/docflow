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
        if ocr_language:
            pipeline_options.ocr_options = TesseractCliOcrOptions(
                lang=[ocr_language], tesseract_cmd=_setup_tesseract()
            )

        self._converter = DocumentConverter(
            format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
        )

    def convert(self, source_path: Path, output_path: Path) -> None:
        # Deliberately not wrapped in try/except: a conversion failure must
        # surface as a visible per-file error (use_case catches it), never a
        # silently skipped or partial page.
        result = self._converter.convert(str(source_path))
        output_path.write_text(result.document.export_to_markdown(), encoding="utf-8")
