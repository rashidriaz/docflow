from pathlib import Path
from typing import Callable

from docflow.infrastructure.tesseract_adapter import _setup_tesseract


class DoclingAdapter:
    """IDocumentConverter backed by docling, for every format it has a native
    backend for: PDF, DOCX, PPTX, XLSX, XLS, HTML, CSV, and standalone images
    (routed here by RoutingAdapter via DOCLING_EXTENSIONS). Only JSON/XML --
    which docling doesn't parse -- still go to MarkItDownAdapter.

    docling runs real layout and table-structure analysis and this adapter
    exports HTML (not markdown), so a detected table -- including one that
    started as pixels, e.g. a scanned table or a photographed one -- round-
    trips as a real <table> instead of degrading into flat OCR text with no
    rows or columns. PDF and standalone images share PdfPipelineOptions (both
    run docling's StandardPdfPipeline, image input is just a one-page case of
    it) so `do_ocr` applies to both; DOCX/PPTX/XLSX/HTML/CSV use docling's
    declarative SimplePipeline instead, which never runs OCR itself, so
    _fill_unread_pictures below (not the do_ocr flag) is what actually OCRs
    embedded pictures for those formats -- it operates on doc.pictures, which
    is populated the same way regardless of source format. OCR reuses the
    same bundled tesseract.exe used elsewhere, so no new offline model has to
    be bundled for text recognition -- only docling's own layout/table
    models, which still need to be verified as bundleable for the PyInstaller
    build (see prototype/FINDINGS.md).
    """

    def __init__(self, ocr_language: str | None = None) -> None:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
        from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption

        # PDF and IMAGE both need this FormatOption -- they're the only
        # pipelines where `do_ocr`/table-structure are meaningful. Every
        # other format docling supports (DOCX/PPTX/XLSX/XLS/HTML/CSV) gets
        # its default SimplePipeline automatically; DocumentConverter
        # doesn't need them listed here.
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
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
                InputFormat.IMAGE: ImageFormatOption(pipeline_options=pipeline_options),
            }
        )

    # docling holds every page's/picture's rendered image for the WHOLE
    # document in memory simultaneously (PictureItem.image is populated once,
    # up front, for the entire doc -- not generated on demand per access) --
    # measured 3.45GB peak RSS converting a 150-page/450-picture PDF that's
    # only 8.5MB on disk. That's the real cause behind "large PDFs skip
    # pages": it's heap exhaustion, not (only) the OCR timeout fixed earlier.
    # Batching by page_range (which docling's own convert() supports) cut
    # that to ~2.0GB on the same file by discarding each batch's
    # DoclingDocument before the next one starts. Tested batch=5 vs batch=20
    # on that same file: peak was identical either way (2028MB vs 2026MB) --
    # the ~2GB remaining is a fixed floor from the loaded layout/table-
    # structure model weights themselves (paid once, shared across batches
    # and files), not from batch size. So 20 is picked for speed (fewer,
    # bigger batches = less re-parse overhead per page), not memory: going
    # lower buys nothing.
    _PAGE_BATCH_SIZE = 20

    def convert(
        self,
        source_path: Path,
        output_path: Path,
        on_progress: Callable[[str], None] | None = None,
    ) -> Path:
        # Deliberately not wrapped in try/except: a conversion failure must
        # surface as a visible per-file error (use_case catches it), never a
        # silently skipped or partial page.
        if source_path.suffix.lower() == ".pdf":
            html = self._convert_pdf_batched(source_path, on_progress)
        else:
            result = self._converter.convert(str(source_path))
            doc = result.document
            if self._ocr_language:
                self._fill_unread_pictures(doc)
            # html_head='': docling's default head embeds a multi-KB <style>
            # block (measured: ~1150 extra tokens on a 5-row table, cl100k_base)
            # that serves human-facing viewing, not AI ingestion -- this
            # adapter's whole point. Dropping it keeps the <table> markup,
            # which is the actual payload.
            html = doc.export_to_html(formula_to_mathml=False, html_head="")
        html_path = output_path.with_suffix(".html")
        html_path.write_text(html, encoding="utf-8")
        return html_path

    def _convert_pdf_batched(self, source_path: Path, on_progress: Callable[[str], None] | None) -> str:
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(source_path))
        total_pages = len(pdf)
        pdf.close()

        head = None
        bodies = []
        for start in range(1, total_pages + 1, self._PAGE_BATCH_SIZE):
            end = min(start + self._PAGE_BATCH_SIZE - 1, total_pages)
            # A real 64-page/1.1MB bank statement took 257s end to end with no
            # feedback until fully done -- looked identical to a hang. Each
            # batch already completes independently, so reporting here is
            # free: it's the actual unit of work, not a fake progress tick.
            if on_progress:
                on_progress(f"{source_path.name}: pages {start}-{end} of {total_pages}")
            result = self._converter.convert(str(source_path), page_range=(start, end))
            doc = result.document
            if self._ocr_language:
                self._fill_unread_pictures(doc)
            # HTML instead of markdown: docling's own markdown export
            # already gets simple tables right (same table-structure model
            # either way) -- HTML earns its place specifically on merged/
            # spanned cells, which pipe-table syntax cannot represent at all.
            # Verified: a table with one cell spanning 4 columns round-trips
            # as <td colspan="4"> in HTML; the same table exported to
            # markdown silently duplicates that one value into all 4 plain
            # cells, which reads as 4 independent values instead of 1 -- a
            # real data-corruption risk on subtotal/grand-total rows, not
            # just a formatting difference. formula_to_mathml=False: business
            # documents don't have LaTeX formulas, and leaving it on pulls in
            # latex2mathml's data file for no benefit. html_head='': see the
            # comment on the non-batched branch above -- same token-bloat fix.
            batch_html = doc.export_to_html(formula_to_mathml=False, html_head="")
            if head is None:
                head = batch_html.split("<body>", 1)[0]
            bodies.append(batch_html.split("<body>", 1)[1].rsplit("</body>", 1)[0])
            del doc, result  # let this batch's pictures/pages be freed before the next one starts

        return f"{head}<body>{''.join(bodies)}</body></html>"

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
