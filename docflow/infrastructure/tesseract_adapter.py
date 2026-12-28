import os
import shutil
import sys
from pathlib import Path


def _setup_tesseract() -> str:
    """Return tesseract.exe path and set TESSDATA_PREFIX when bundled."""
    if getattr(sys, "frozen", False):
        tess_dir = Path(sys._MEIPASS) / "tesseract"  # type: ignore[attr-defined]
        os.environ["TESSDATA_PREFIX"] = str(tess_dir / "tessdata")
        return str(tess_dir / "tesseract.exe")
    # Running from source (dev/CI): prefer the repo's own vendored copy so OCR
    # works without requiring a separate system Tesseract install, but still
    # honor a system install on PATH if the vendor folder isn't present.
    vendor_exe = Path(__file__).resolve().parents[2] / "vendor" / "tesseract" / "tesseract.exe"
    if vendor_exe.exists():
        os.environ["TESSDATA_PREFIX"] = str(vendor_exe.parent / "tessdata")
        return str(vendor_exe)
    return shutil.which("tesseract") or "tesseract"
