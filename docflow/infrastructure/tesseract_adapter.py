import os
import sys
from pathlib import Path


def _setup_tesseract() -> str:
    """Return tesseract.exe path and set TESSDATA_PREFIX when bundled."""
    if getattr(sys, "frozen", False):
        tess_dir = Path(sys._MEIPASS) / "tesseract"  # type: ignore[attr-defined]
        os.environ["TESSDATA_PREFIX"] = str(tess_dir / "tessdata")
        return str(tess_dir / "tesseract.exe")
    return "tesseract"
