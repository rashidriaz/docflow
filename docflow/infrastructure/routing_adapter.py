from pathlib import Path
from typing import Callable

# Everything docling has a native backend for -- real layout/table-structure
# analysis instead of markItDown's flat-text conversion or a flat OCR dump.
# Standalone images run docling's same StandardPdfPipeline as PDFs (a photo
# or scan of a table round-trips as a real <table>, not raw OCR text with no
# rows/columns). JSON/XML have no docling backend, so those still go to
# markItDown. .gif has no docling image backend either -- rare enough as a
# document source to let it fall through to markItDown's error path.
DOCLING_EXTENSIONS = frozenset({
    ".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm", ".csv",
    ".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif",
})


class RoutingAdapter:
    """Routes docling-native formats (including images) to docling, the rest to markItDown."""

    def __init__(self, markitdown_adapter, docling_adapter) -> None:
        self._md = markitdown_adapter
        self._docling = docling_adapter

    def convert(
        self,
        source_path: Path,
        output_path: Path,
        on_progress: Callable[[str], None] | None = None,
    ) -> Path:
        suffix = source_path.suffix.lower()
        if suffix in DOCLING_EXTENSIONS:
            return self._docling.convert(source_path, output_path, on_progress)
        else:
            return self._md.convert(source_path, output_path, on_progress)
