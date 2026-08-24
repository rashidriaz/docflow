from pathlib import Path
from typing import Callable

from docflow.infrastructure.tesseract_adapter import IMAGE_EXTENSIONS

# Everything docling has a native backend for -- real layout/table-structure
# analysis instead of markItDown's flat-text conversion. JSON/XML have no
# docling backend, so those still go to markItDown.
DOCLING_EXTENSIONS = frozenset({
    ".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm", ".csv",
})


class RoutingAdapter:
    """Routes image files to OCR, docling-native formats to docling, the rest to markItDown."""

    def __init__(self, markitdown_adapter, docling_adapter, ocr_adapter=None) -> None:
        self._md = markitdown_adapter
        self._docling = docling_adapter
        self._ocr = ocr_adapter

    def convert(
        self,
        source_path: Path,
        output_path: Path,
        on_progress: Callable[[str], None] | None = None,
    ) -> Path:
        suffix = source_path.suffix.lower()
        if self._ocr is not None and suffix in IMAGE_EXTENSIONS:
            return self._ocr.convert(source_path, output_path, on_progress)
        elif suffix in DOCLING_EXTENSIONS:
            return self._docling.convert(source_path, output_path, on_progress)
        else:
            return self._md.convert(source_path, output_path, on_progress)
