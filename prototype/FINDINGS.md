# Docling prototype — findings

Branch: `docling-ocr-prototype`. Goal: check whether `docling` (in place of MarkItDown)
actually fixes the 4 real problems (stamps/handwriting misread, tables not preserved,
large PDFs dropping pages, markdown as a lossy output format) before touching
`docflow`'s adapters.

## Setup
- `prototype/.venv` — scratch venv, `pip install docling reportlab` (not committed).
- `prototype/make_sample.py` — generates a synthetic invoice: real table, a semi-transparent
  red "AUDITED" stamp overlapping the total column, an italic "handwritten" approval note.
- `prototype/run_docling.py` — converts the PDF directly (docling silently reads the
  PDF's embedded text layer here, no OCR involved — not a real test).
- `prototype/rasterize.py` — flattens the PDF to a 300 DPI PNG to force OCR, since real
  scanned audit documents have no text layer at all.
- `prototype/run_docling_ocr.py` — same conversion, but on the rasterized PNG with
  `do_ocr=True`, so this one actually exercises OCR + layout analysis.

## Results

**Table structure**: preserved correctly in both runs — real markdown table, correct
cells, no MarkItDown-style stray `NaN` text. This is a real win over the current adapter.

**Stamp isolation — confirmed gap**: in both the text-layer run and the forced-OCR run,
the "AUDITED 2026-08-19" stamp text bled directly into the adjacent table cell
(`"$1,200.00 AUDITED"`, `"$9,200.002026-08-19"`) instead of being segmented as its own
element. `pictures: 0` in both JSON outputs — docling's default layout model didn't
detect the stamp as a distinct visual region at all. **This means stamp isolation still
needs explicit handling** (e.g. color-based masking, or a dedicated stamp/seal detector)
on top of docling, not something it solves out of the box.

**Header handling**: the invoice title was correctly detected but labeled `page_header`,
which `export_to_markdown()` drops by default (it's treated as a running header, not
body text) — a config/export-option fix, not a real extraction failure.

**"Handwritten" note**: captured accurately in both runs, but mislabeled `section_header`
instead of body text — cosmetic. Caveat: this note was rendered in an italic PDF font,
not real handwriting, so **this test does not validate handwriting-recognition
robustness at all** — TrOCR (or any handwriting-specific model) is still untested.

## What this prototype does and doesn't prove
- Proves: docling's table-structure extraction is genuinely better than MarkItDown's
  today, and is worth adopting for that alone.
- Proves: stamp overlays are not automatically isolated by docling's default pipeline —
  confirms real risk the original plan's OpenCV-masking idea was pointed at, though the
  fix doesn't have to be OpenCV/HSV specifically.
- Does NOT prove: OCR accuracy on real noisy scans (skew, compression artifacts, actual
  ink stamps), or handwriting recognition — this was a clean synthetic PDF, not a real
  scan. Needs testing against an actual (anonymized) sample document before any adapter
  change ships.
- Does NOT address: offline model bundling. Docling's layout/table/OCR models were
  downloaded from the internet on first run here — production build must bundle these
  the same way `vendor/tessdata` bundles Tesseract's data today, or the air-gap
  requirement breaks.
