import os
import sys
from pathlib import Path

IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".gif"})


def _setup_tesseract() -> str:
    """Return tesseract.exe path and set TESSDATA_PREFIX when bundled."""
    if getattr(sys, "frozen", False):
        tess_dir = Path(sys._MEIPASS) / "tesseract"  # type: ignore[attr-defined]
        os.environ["TESSDATA_PREFIX"] = str(tess_dir / "tessdata")
        return str(tess_dir / "tesseract.exe")
    return "tesseract"


class TesseractOCRAdapter:
    def __init__(self, language: str = "eng") -> None:
        import pytesseract
        pytesseract.pytesseract.tesseract_cmd = _setup_tesseract()
        self._lang = language

    def convert(self, source_path: Path, output_path: Path) -> None:
        import threading
        import pytesseract
        from PIL import Image

        result = [""]

        def _run() -> None:
            try:
                result[0] = pytesseract.image_to_string(Image.open(source_path), lang=self._lang)
            except Exception as exc:
                result[0] = f"[OCR failed: {exc}]"

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        t.join(timeout=30)
        output_path.write_text(f"# {source_path.stem}\n\n{result[0].strip()}\n", encoding="utf-8")
