"""Flatten sample_invoice.pdf to a PNG at scan-like DPI, so docling is forced through
its OCR path instead of reading the PDF's embedded text layer directly (the first
run silently used the text layer, which doesn't test OCR/stamp robustness at all --
real scanned audit documents have no text layer)."""
from pathlib import Path

import pypdfium2 as pdfium

SRC = Path(__file__).parent / "sample_invoice.pdf"
OUT = Path(__file__).parent / "sample_invoice_scan.png"

pdf = pdfium.PdfDocument(str(SRC))
page = pdf[0]
scale = 300 / 72  # 300 DPI
bitmap = page.render(scale=scale)
pil_img = bitmap.to_pil()
pil_img.save(OUT)
print(f"wrote {OUT} ({pil_img.size})")
