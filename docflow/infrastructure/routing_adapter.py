from pathlib import Path

from docflow.infrastructure.tesseract_adapter import IMAGE_EXTENSIONS


class RoutingAdapter:
    """Routes image files to OCR, PDFs to docling, everything else to markItDown."""

    def __init__(self, markitdown_adapter, docling_adapter, ocr_adapter=None) -> None:
        self._md = markitdown_adapter
        self._docling = docling_adapter
        self._ocr = ocr_adapter

    def convert(self, source_path: Path, output_path: Path) -> Path:
        suffix = source_path.suffix.lower()
        if self._ocr is not None and suffix in IMAGE_EXTENSIONS:
            return self._ocr.convert(source_path, output_path)
        elif suffix == ".pdf":
            return self._docling.convert(source_path, output_path)
        else:
            return self._md.convert(source_path, output_path)
