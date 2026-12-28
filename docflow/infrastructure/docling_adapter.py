import ctypes
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Callable, Optional

from docflow.infrastructure.tesseract_adapter import _setup_tesseract


def _build_document_converter(ocr_language: str | None):
    """Builds one docling DocumentConverter (loads layout + table-structure +
    OCR model weights). Shared by the main process (small files, non-PDF
    formats) and by each page-batch worker process (large PDFs) so the
    model-loading cost is paid once per process, not once per batch.
    """
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
    from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption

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
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
            InputFormat.IMAGE: ImageFormatOption(pipeline_options=pipeline_options),
        }
    )


def _fill_unread_pictures(doc, ocr_language: str) -> None:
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
        ocr_text = _ocr_image(img, ocr_language) if img else ""
        if ocr_text:
            doc.insert_text(sibling=picture, label=DocItemLabel.TEXT, text=ocr_text, after=True)


def _ocr_image(img, ocr_language: str) -> str:
    import threading
    import pytesseract

    pytesseract.pytesseract.tesseract_cmd = _setup_tesseract()
    result = [""]

    def _run() -> None:
        try:
            result[0] = pytesseract.image_to_string(img, lang=ocr_language)
            if not result[0].strip():
                # Default page-segmentation (psm 3) can return nothing at all on
                # an isolated crop with little surrounding context -- exactly the
                # shape of a picture/stamp/label region. psm 11 (sparse text,
                # no order) recovers text psm 3 misses entirely on these crops.
                result[0] = pytesseract.image_to_string(img, lang=ocr_language, config="--psm 11")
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


# Measured: batch=5 vs batch=20 on the same file gave identical peak RSS --
# the per-process floor comes from loaded model weights and native allocator
# behavior (see _PER_WORKER_MEMORY_FLOOR), not batch size. 20 is picked for
# speed (fewer, bigger batches = less re-parse overhead per page), not
# memory: going lower buys nothing.
_PAGE_BATCH_SIZE = 20


def _page_batches(start_page: int, end_page: int, batch_size: int) -> list[tuple[int, int]]:
    return [
        (s, min(s + batch_size - 1, end_page)) for s in range(start_page, end_page + 1, batch_size)
    ]


# ---------------------------------------------------------------------------
# Table-boundary stitching: docling converts each page-range batch in total
# isolation, so a table that spans a batch boundary comes back as two
# separate <table> fragments -- rows before the cut in one batch's HTML, rows
# after the cut in the next batch's HTML, with no shared knowledge between
# them. _try_merge_table_boundary detects that exact shape at a batch-to-
# batch boundary and splices the rows back into one <table>.
# ---------------------------------------------------------------------------
_ROW_RE = re.compile(r"<tr\b.*?</tr>", re.IGNORECASE | re.DOTALL)
_CELL_OPEN_RE = re.compile(r"<t[dh]\b([^>]*)>", re.IGNORECASE)
_COLSPAN_RE = re.compile(r'colspan\s*=\s*"?(\d+)"?', re.IGNORECASE)


def _row_column_count(row_html: str) -> int:
    total = 0
    for attrs in _CELL_OPEN_RE.findall(row_html):
        m = _COLSPAN_RE.search(attrs)
        total += int(m.group(1)) if m else 1
    return total


def _try_merge_table_boundary(merged: str, next_body: str) -> str | None:
    """If `merged` ends with a table and `next_body` starts with one of the
    same column count, returns the combined string with the two tables
    spliced into one. Returns None (caller just concatenates) when the
    boundary doesn't look like a split table.

    ponytail: a text-level heuristic, not real layout analysis -- a
    standalone table that happens to start right where a batch ends, with
    the same column count as the table ending the previous batch, merges by
    mistake. Upgrade path: have docling report cross-page table continuation
    directly (e.g. via TableItem provenance spanning the cut) instead of
    guessing from the exported HTML text.
    """
    tail = merged.rstrip()
    if not tail.endswith("</table>"):
        return None
    table_start = tail.rfind("<table")
    if table_start == -1:
        return None
    prev_table = tail[table_start:]
    prev_prefix = tail[:table_start]

    head = next_body.lstrip()
    if not head.lower().startswith("<table"):
        return None
    close_at = head.lower().find("</table>")
    if close_at == -1:
        return None
    close_at += len("</table>")
    next_table = head[:close_at]
    rest = head[close_at:]

    prev_rows = _ROW_RE.findall(prev_table)
    next_rows = _ROW_RE.findall(next_table)
    if not prev_rows or not next_rows:
        return None
    if _row_column_count(prev_rows[0]) != _row_column_count(next_rows[0]):
        return None

    merged_table = prev_table[: prev_table.rfind("</table>")] + "".join(next_rows) + "</table>"
    return prev_prefix + merged_table + rest


def _stream_merge_and_write(ordered_paths: list[tuple[int, Path]], out_f) -> None:
    """Reads each batch's spilled HTML body from disk in page order and
    writes it straight to out_f -- never accumulating the document, or even
    a whole batch, in memory beyond what's needed to check one boundary.
    Everything except a possible trailing <table> is flushed to disk the
    moment it's read; only a trailing table is ever held back, and only
    until the next batch confirms whether it's a continuation
    (_try_merge_table_boundary) or a boundary to flush as-is. A table
    spanning many batches holds just that one table in memory while it
    keeps growing, not the surrounding document.
    """
    pending_table: str | None = None
    for _, path in ordered_paths:
        body = path.read_text(encoding="utf-8")

        if pending_table is not None:
            held_table = pending_table
            pending_table = None
            merged = _try_merge_table_boundary(held_table, body)
            if merged is not None:
                body = merged  # absorbed; keep checking the combined tail below
            else:
                out_f.write(held_table)

        stripped = body.rstrip()
        if stripped.endswith("</table>"):
            table_start = stripped.rfind("<table")
            out_f.write(stripped[:table_start])
            pending_table = stripped[table_start:]
        else:
            out_f.write(body)

    if pending_table is not None:
        out_f.write(pending_table)


# ---------------------------------------------------------------------------
# Page-batch worker process: builds its own DocumentConverter exactly once
# (via the pool initializer) and reuses it for every batch it's handed, so
# the model-loading cost is amortized across many batches, not repeated.
# ---------------------------------------------------------------------------
_worker_converter = None
_worker_ocr_language: Optional[str] = None


def _worker_init(ocr_language: Optional[str]) -> None:
    global _worker_converter, _worker_ocr_language
    _worker_ocr_language = ocr_language
    _worker_converter = _build_document_converter(ocr_language)


def _convert_page_batch(source_path_str: str, start: int, end: int, spill_dir_str: str) -> tuple[int, str, str]:
    """Runs inside a worker process. Writes this batch's HTML body straight
    to a temp file in the shared spill directory and returns only the path
    (plus the small head fragment) -- not the body string itself -- so a
    large batch's HTML never has to be pickled across the process boundary
    or held in the orchestrator's memory alongside every other batch's.
    """
    result = _worker_converter.convert(source_path_str, page_range=(start, end))
    doc = result.document
    if _worker_ocr_language:
        _fill_unread_pictures(doc, _worker_ocr_language)
    batch_html = doc.export_to_html(formula_to_mathml=False, html_head="")
    head, rest = batch_html.split("<body>", 1)
    body = rest.rsplit("</body>", 1)[0]
    spill_path = Path(spill_dir_str) / f"batch_{start:06d}.html"
    spill_path.write_text(body, encoding="utf-8")
    del doc, result, body, batch_html
    return start, head, str(spill_path)


def _available_memory_bytes() -> int:
    """Best-effort free-RAM probe, stdlib-only (no psutil dependency) so this
    doesn't add a new install requirement just to size a worker pool. Falls
    back to a conservative 4GB assumption on detection failure -- the actual
    deploy machine could have far less RAM than whatever dev box this runs
    on, so under-detecting (and running fewer workers) is the safe failure
    mode, not over-detecting.
    """
    try:
        if sys.platform == "win32":
            class _MemStatusEx(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = _MemStatusEx()
            stat.dwLength = ctypes.sizeof(_MemStatusEx)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))  # type: ignore[attr-defined]
            return int(stat.ullAvailPhys)
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except Exception:
        pass
    return 4 * 1024 ** 3


# Per-worker RAM floor, re-measured directly against the real worker path:
# model loading costs ~345MB RSS, then one real batch jumps it to ~950MB,
# then RSS creeps ~13-14MB per further batch -- native OCR/PyTorch allocator
# caching, not a Python-level leak (every batch already discards its
# DoclingDocument via `del`). That creep is the part spillover (see
# _stream_merge_and_write) can't fix, because it isn't Python-level data we
# control -- it's memory inside the native OCR/inference libraries. The real
# fix is to stop any one worker process from living long enough for it to
# matter: _MAX_BATCHES_PER_WORKER recycles the process periodically, so this
# floor only has to cover the model load plus a handful of batches' worth of
# creep, not an entire document's worth -- a true minimum rather than a
# budget sized for worst-case cumulative growth.
_PER_WORKER_MEMORY_FLOOR = int(1.25 * 1024 ** 3)

# ProcessPoolExecutor's own max_tasks_per_child (stdlib, 3.11+): once a
# worker has run this many batch tasks, the pool kills it and starts a fresh
# one before handing out more work. At the measured ~13-14MB/batch creep,
# 10 batches caps growth at ~135MB above the ~950MB-1GB floor -- comfortably
# inside _PER_WORKER_MEMORY_FLOOR's headroom, regardless of total document
# length.
_MAX_BATCHES_PER_WORKER = 10


def _pick_page_workers(total_pages: int) -> int:
    """Picks the worker-process count fresh for every conversion call, from
    whatever CPU/RAM this machine actually has free right now -- never a
    number baked in at build time. More free RAM or idle cores than last
    time -> more workers next call; less -> fewer. Never more workers than
    pages (a worker with zero pages is pure overhead), never fewer than 1.
    """
    cpu = os.cpu_count() or 1
    mem_cap = max(1, _available_memory_bytes() // _PER_WORKER_MEMORY_FLOOR)
    return max(1, min(cpu, mem_cap, total_pages))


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

    Large PDFs are converted page-batch-parallel across a process pool
    (_convert_pdf_batched_parallel), one task per _PAGE_BATCH_SIZE-page
    batch, dynamically scheduled across whatever worker count the machine's
    live core/RAM state allows (_pick_page_workers) -- never hardcoded.
    Two memory controls work together to keep this safe on constrained
    hardware: _MAX_BATCHES_PER_WORKER recycles a worker process after a few
    batches so no single process's native-allocator growth accumulates for
    an entire document, letting _PER_WORKER_MEMORY_FLOOR be a true minimum;
    and every batch spills its HTML straight to a temp file (_stream_merge_
    and_write) instead of staying in memory until the whole document is
    assembled, so peak memory stays bounded regardless of document length.
    Because docling converts each batch with no knowledge of its neighbors,
    a table spanning a batch boundary comes back as two fragments;
    _try_merge_table_boundary detects and splices these back into one
    <table> while streaming, so the final HTML preserves the source table
    structure regardless of where the page cuts fell.
    """

    def __init__(self, ocr_language: str | None = None) -> None:
        self._ocr_language = ocr_language
        self._converter = _build_document_converter(ocr_language)

    def convert(
        self,
        source_path: Path,
        output_path: Path,
        on_progress: Callable[[str], None] | None = None,
    ) -> Path:
        # Deliberately not wrapped in try/except: a conversion failure must
        # surface as a visible per-file error (use_case catches it), never a
        # silently skipped or partial page.
        html_path = output_path.with_suffix(".html")
        if source_path.suffix.lower() == ".pdf":
            self._convert_pdf_batched(source_path, html_path, on_progress)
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
            html_path.write_text(html, encoding="utf-8")
        return html_path

    # docling holds every page's/picture's rendered image for the WHOLE
    # document in memory simultaneously (PictureItem.image is populated once,
    # up front, for the entire doc -- not generated on demand per access) --
    # measured 3.45GB peak RSS converting a 150-page/450-picture PDF that's
    # only 8.5MB on disk. That's the real cause behind "large PDFs skip
    # pages": it's heap exhaustion, not (only) the OCR timeout fixed earlier.
    # Batching by page_range (which docling's own convert() supports) cuts
    # that down by discarding each batch's DoclingDocument before the next
    # one starts -- see _PAGE_BATCH_SIZE for the batch-size-vs-memory
    # measurement, and _PER_WORKER_MEMORY_FLOOR for what's left after that.
    def _convert_pdf_batched(
        self, source_path: Path, html_path: Path, on_progress: Callable[[str], None] | None
    ) -> None:
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(source_path))
        total_pages = len(pdf)
        pdf.close()

        batches = _page_batches(1, total_pages, _PAGE_BATCH_SIZE)
        worker_count = _pick_page_workers(total_pages)
        if worker_count <= 1:
            # Small file, or a memory/core-constrained machine: parallel
            # worker processes would only add pool startup overhead and a
            # second model-loading cost for no benefit. Convert batches one
            # at a time in this process, reusing self._converter.
            self._convert_pdf_batched_sequential(source_path, batches, html_path, on_progress)
        else:
            self._convert_pdf_batched_parallel(source_path, batches, worker_count, html_path, on_progress)

    def _convert_pdf_batched_sequential(
        self,
        source_path: Path,
        batches: list[tuple[int, int]],
        html_path: Path,
        on_progress: Callable[[str], None] | None,
    ) -> None:
        total_pages = batches[-1][1] if batches else 0
        spill_dir = Path(tempfile.mkdtemp(prefix="docflow_spill_"))
        try:
            head = ""
            ordered_paths: list[tuple[int, Path]] = []
            for start, end in batches:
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
                batch_head, rest = batch_html.split("<body>", 1)
                body = rest.rsplit("</body>", 1)[0]
                if not head:
                    head = batch_head
                spill_path = spill_dir / f"batch_{start:06d}.html"
                spill_path.write_text(body, encoding="utf-8")
                ordered_paths.append((start, spill_path))
                del doc, result, body, batch_html  # freed before the next batch starts

            with open(html_path, "w", encoding="utf-8") as out_f:
                out_f.write(head)
                out_f.write("<body>")
                _stream_merge_and_write(ordered_paths, out_f)
                out_f.write("</body></html>")
        finally:
            shutil.rmtree(spill_dir, ignore_errors=True)

    def _convert_pdf_batched_parallel(
        self,
        source_path: Path,
        batches: list[tuple[int, int]],
        worker_count: int,
        html_path: Path,
        on_progress: Callable[[str], None] | None,
    ) -> None:
        from concurrent.futures import ProcessPoolExecutor, as_completed

        total_pages = batches[-1][1] if batches else 0
        total_batches = len(batches)
        spill_dir = Path(tempfile.mkdtemp(prefix="docflow_spill_"))
        try:
            batch_paths: dict[int, Path] = {}
            head = ""
            completed = 0

            with ProcessPoolExecutor(
                max_workers=worker_count,
                initializer=_worker_init,
                initargs=(self._ocr_language,),
                max_tasks_per_child=_MAX_BATCHES_PER_WORKER,
            ) as pool:
                futures = {
                    pool.submit(_convert_page_batch, str(source_path), start, end, str(spill_dir)): (start, end)
                    for start, end in batches
                }
                for future in as_completed(futures):
                    start, batch_head, path_str = future.result()
                    if not head:
                        head = batch_head
                    batch_paths[start] = Path(path_str)
                    completed += 1
                    if on_progress:
                        s, e = futures[future]
                        on_progress(
                            f"{source_path.name}: pages {s}-{e} of {total_pages} "
                            f"({completed}/{total_batches} batches, {worker_count} parallel workers)"
                        )

            ordered_paths = [(s, batch_paths[s]) for s in sorted(batch_paths)]
            with open(html_path, "w", encoding="utf-8") as out_f:
                out_f.write(head)
                out_f.write("<body>")
                _stream_merge_and_write(ordered_paths, out_f)
                out_f.write("</body></html>")
        finally:
            shutil.rmtree(spill_dir, ignore_errors=True)

    def _fill_unread_pictures(self, doc) -> None:
        _fill_unread_pictures(doc, self._ocr_language)

    def _ocr_image(self, img) -> str:
        return _ocr_image(img, self._ocr_language)
