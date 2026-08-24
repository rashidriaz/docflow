import os
import sys
from pathlib import Path
from typing import Callable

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

    def convert(
        self,
        source_path: Path,
        output_path: Path,
        on_progress: Callable[[str], None] | None = None,
    ) -> Path:
        import html
        import threading
        import pytesseract
        from PIL import Image

        result = [""]

        def _run() -> None:
            try:
                img = Image.open(source_path)
                result[0] = pytesseract.image_to_string(img, lang=self._lang)
                if not result[0].strip():
                    result[0] = pytesseract.image_to_string(img, lang=self._lang, config="--psm 11")
            except Exception as exc:
                result[0] = f"[OCR failed: {exc}]"

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        t.join(timeout=600)
        if t.is_alive():
            result[0] = "[OCR timeout: exceeded 600s]"
        # escape() so OCR'd text containing <, >, & can't break out of <pre>
        # and produce invalid/truncated HTML.
        title = html.escape(source_path.stem)
        body = html.escape(result[0].strip())
        doc = f"<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>{title}</title></head><body><h1>{title}</h1><pre>{body}</pre></body></html>"
        html_path = output_path.with_suffix(".html")
        html_path.write_text(doc, encoding="utf-8")
        return html_path
