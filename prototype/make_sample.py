"""Generate a synthetic test invoice PDF: table + colored stamp overlapping text + handwritten-style note.

This is NOT a claim about real-world OCR accuracy on actual scanned audit documents
(real scans have skew, noise, compression artifacts this won't have) -- it only proves
the docling pipeline mechanically extracts structure/tables/flagged regions correctly
before we touch real samples.
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle

OUT = Path(__file__).parent / "sample_invoice.pdf"


def build():
    c = canvas.Canvas(str(OUT), pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 16)
    c.drawString(1 * inch, height - 1 * inch, "ACME CONGLOMERATE - INVOICE #INV-2026-0042")

    c.setFont("Helvetica", 10)
    c.drawString(1 * inch, height - 1.3 * inch, "Bill To: Regional Ops Division")
    c.drawString(1 * inch, height - 1.5 * inch, "Date: 2026-08-15")

    # --- Table ---
    data = [
        ["Item", "Qty", "Unit Price", "Total"],
        ["Steel Beams", "12", "$450.00", "$5,400.00"],
        ["Welding Labor", "40 hrs", "$65.00", "$2,600.00"],
        ["Site Inspection", "1", "$1,200.00", "$1,200.00"],
        ["", "", "Grand Total", "$9,200.00"],
    ]
    table = Table(data, colWidths=[2 * inch, 1 * inch, 1.3 * inch, 1.3 * inch])
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))
    tw, th = table.wrap(0, 0)
    table.drawOn(c, 1 * inch, height - 3.3 * inch)

    # --- Handwritten-style note (italic serifs approximate cursive spacing) ---
    c.setFont("Helvetica-Oblique", 12)
    c.setFillColor(colors.darkblue)
    c.drawString(1.2 * inch, height - 4.0 * inch, "Approved for payment - JS 8/16")
    c.setFillColor(colors.black)

    # --- Stamp: red circle overlapping the grand-total text region ---
    c.saveState()
    c.setFillColor(colors.Color(1, 0, 0, alpha=0.35))
    c.setStrokeColor(colors.red)
    c.setLineWidth(2)
    stamp_cx, stamp_cy = 6.3 * inch, height - 3.15 * inch
    c.circle(stamp_cx, stamp_cy, 0.55 * inch, stroke=1, fill=1)
    c.setFont("Helvetica-Bold", 8)
    c.setFillColor(colors.red)
    c.drawCentredString(stamp_cx, stamp_cy + 5, "AUDITED")
    c.drawCentredString(stamp_cx, stamp_cy - 8, "2026-08-19")
    c.restoreState()

    c.showPage()
    c.save()
    print(f"wrote {OUT}")


if __name__ == "__main__":
    build()
