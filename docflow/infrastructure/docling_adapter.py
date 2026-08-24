from pathlib import Path

from docflow.infrastructure.tesseract_adapter import _setup_tesseract


class DoclingAdapter:
    """IDocumentConverter backed by docling, for every format it has a native
    backend for: PDF, DOCX, PPTX, XLSX, XLS, HTML, CSV (routed here by
    RoutingAdapter via DOCLING_EXTENSIONS). Only JSON/XML -- which docling
    doesn't parse -- still go to MarkItDownAdapter.

    docling runs real layout and table-structure analysis and this adapter
    exports HTML (not markdown), so a detected table -- including one that
    started as pixels, e.g. a scanned table -- round-trips as a real <table>
    instead of degrading into flat text or stray "NaN". Only the PDF pipeline
    does its own OCR (do_ocr, PDF-specific); DOCX/PPTX/XLSX/HTML/CSV use
    docling's declarative SimplePipeline, which never runs OCR itself, so
    _fill_unread_pictures below (not the do_ocr flag) is what actually OCRs
    embedded pictures for every format -- it operates on doc.pictures, which
    is populated the same way regardless of source format. OCR reuses the
    same bundled tesseract.exe as TesseractOCRAdapter, so no new offline model
    has to be bundled for text recognition -- only docling's own layout/table
    models, which still need to be verified as bundleable for the PyInstaller
    build (see prototype/FINDINGS.md).
    """

    def __init__(self, ocr_language: str | None = None) -> None:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption

        # Only PDF needs an explicit FormatOption -- its pipeline is the one
        # place `do_ocr` is meaningful. Every other format docling supports
        # (DOCX/PPTX/XLSX/XLS/HTML/CSV) gets its default SimplePipeline
        # automatically; DocumentConverter doesn't need them listed here.
        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_table_structure = True
        pipeline_options.do_ocr = bool(ocr_language)
        pipeline_options.generate_picture_images = bool(ocr_language)
        # images_scale defaults to 1.0 -- too low-res for Tesseract to read
        # reliably (confirmed: garbled "ror code coder cl werkapace cabled"
        # at 1.0 vs correct "error_code: codex_cli_workspace_disabled" at
        # 2.0, on the same real image). 2.0 matches what the pre-docling
        # pypdfium2-based extraction used; scale=3/4 tested identical to 2.0,
        # so this isn't undershooting.
        if ocr_language:
            pipeline_options.images_scale = 2.0
            pipeline_options.ocr_options = TesseractCliOcrOptions(
                lang=[ocr_language], tesseract_cmd=_setup_tesseract()
            )

        self._ocr_language = ocr_language
        self._converter = DocumentConverter(
            format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
        )

    def convert(self, source_path: Path, output_path: Path) -> Path:
        # Deliberately not wrapped in try/except: a conversion failure must
        # surface as a visible per-file error (use_case catches it), never a
        # silently skipped or partial page.
        result = self._converter.convert(str(source_path))
        doc = result.document
        if self._ocr_language:
            self._fill_unread_pictures(doc)
        # HTML instead of markdown: a table docling detects (including one that
        # was only ever pixels in the source, e.g. a scanned table) round-trips
        # as a real <table> here. Markdown can't represent that -- it only has
        # pipe-tables for content the exporter already parsed as a grid.
        # formula_to_mathml=False: business documents don't have LaTeX formulas,
        # and leaving it on pulls in latex2mathml's data file for no benefit.
        html = doc.export_to_html(formula_to_mathml=False)
        html_path = output_path.with_suffix(".html")
        html_path.write_text(html, encoding="utf-8")
        return html_path

    def _fill_unread_pictures(self, doc) -> None:
        from docling_core.types.doc.labels import DocItemLabel

        # docling only OCRs a page when that page has no native text layer, so
        # an embedded picture on an otherwise-text page is silently skipped --
        # never even attempted. That's worse than a misread: it's a dropped
        # image the old MarkItDown adapter used to guarantee OCR coverage for.
        # Insert the OCR'd text as a real sibling node right after the picture
        # in the document tree (not string-splitting the rendered output) so
        # it survives whichever export format runs afterward.
        for picture in doc.pictures:
            if picture.captions:
                continue
            img = picture.get_image(doc)
            ocr_text = self._ocr_image(img) if img else ""
            if ocr_text:
                doc.insert_text(sibling=picture, label=DocItemLabel.TEXT, text=ocr_text, after=True)

    def _ocr_image(self, img) -> str:
        import threading
        import pytesseract

        pytesseract.pytesseract.tesseract_cmd = _setup_tesseract()
        result = [""]

        def _run() -> None:
            try:
                result[0] = pytesseract.image_to_string(img, lang=self._ocr_language)
                if not result[0].strip():
                    # Default page-segmentation (psm 3) can return nothing at all on
                    # an isolated crop with little surrounding context -- exactly the
                    # shape of a picture/stamp/label region. psm 11 (sparse text,
                    # no order) recovers text psm 3 misses entirely on these crops.
                    result[0] = pytesseract.image_to_string(img, lang=self._ocr_language, config="--psm 11")
            except Exception as exc:
                result[0] = f"[OCR error: {exc}]"

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        # ponytail: large/dense pages can legitimately take minutes under Tesseract;
        # a short timeout here silently drops content instead of erroring, which is
        # worse than being slow. 10 min covers large scanned pages; timeout still
        # reports rather than silently swallowing the page.
        t.join(timeout=600)
        if t.is_alive():
            return "[OCR timeout: exceeded 600s]"
        return result[0].strip()
