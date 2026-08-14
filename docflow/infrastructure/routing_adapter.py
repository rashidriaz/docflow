from pathlib import Path

from docflow.infrastructure.tesseract_adapter import IMAGE_EXTENSIONS


class RoutingAdapter:
    """Routes image files to OCR, everything else to markItDown."""

    def __init__(self, markitdown_adapter, ocr_adapter) -> None:
        self._md = markitdown_adapter
        self._ocr = ocr_adapter

    def convert(self, source_path: Path, output_path: Path) -> None:
        if source_path.suffix.lower() in IMAGE_EXTENSIONS:
            self._ocr.convert(source_path, output_path)
        else:
            self._md.convert(source_path, output_path)
