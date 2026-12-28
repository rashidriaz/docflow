# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

React (Vite build), embedded in the existing PyQt6 desktop shell via QWebEngineView. A thin JS↔Python bridge (QWebChannel) carries file picks, conversion progress, and results between the React UI and the existing Python backend (hexagonal architecture: features/infrastructure/domain). Chosen over replacing PyQt6 with Electron/Tauri to keep the existing native file dialogs, PyInstaller packaging, and backend untouched.

## Users

A single technical user (and similarly small teams) running the app locally on their own machine to convert documents for ingestion into AI/LLM pipelines (RAG, document QA, agents). Not a hosted multi-tenant product -- no accounts, no server.

## Product Purpose

DocFlow converts documents -- PDF, DOCX, PPTX, XLSX/XLS, HTML, CSV, and standalone images, including large scanned PDFs (confirmed up to 580 pages / ~1GB in this session's own testing) -- into AI-ready HTML. It runs docling's real layout and table-structure analysis plus OCR (bundled Tesseract) rather than flat text extraction, so a table -- even one that started as pixels in a scanned document -- round-trips as a real `<table>` with rows, columns, and merged cells intact, not degraded text.

## Positioning

Competing document-to-text tools (MarkItDown-style converters) flatten tables into plain text or markdown, which silently corrupts merged/spanned cells (a value spanning 4 columns duplicates into 4 independent cells). DocFlow's docling-based pipeline preserves real table structure as HTML, which a neighboring flatten-to-markdown tool cannot truthfully claim.

## Operating Context

User selects one or more files (or a folder) to convert. Large scanned PDFs take meaningful wall-clock time (minutes, not seconds, especially on constrained hardware -- confirmed in this session's own benchmarking) and are processed as parallel page-batches across worker processes, sized dynamically from the live machine's free CPU/RAM. The user needs visibility into: which file is converting, page-range/batch progress within that file (the backend already emits this), how many parallel workers are active, and where the finished HTML output lands. OCR language is a per-run setting (currently English). This is a batch/background job, not a live-typing editor -- the dominant UX need is confidence that a multi-minute job is progressing, not blocked.

## Capabilities and Constraints

- No GPU assumed on the deploy machine; conversion is CPU-bound and can be slow for large scanned files -- the UI must not imply near-instant conversion.
- Conversion runs in the existing Python backend unchanged; this redesign only replaces the presentation layer.
- Worker/parallelism count is decided by the backend at runtime (not user-configurable in this round).
- [Assumption, not yet confirmed by the user: output files are written next to the source file or to a user-chosen output folder, matching the existing PyQt6 app's current behavior. Carry this forward unless corrected.]

## Brand Commitments

None established -- no existing name treatment, logo, or palette beyond the plain PyQt6 app being replaced. "DocFlow" is the working product name.

## Evidence on Hand

No user-supplied screenshots, logos, or brand assets. The existing PyQt6 UI (being replaced) and this session's own real benchmark output (page/worker/throughput figures) are the only project-specific evidence on hand; no customer testimonials, case studies, or pricing exist and none should be fabricated.

## Product Principles

- Visibility over speed theater: never fake smooth progress on a job that is genuinely CPU-bound and can take minutes -- show real batch/worker state.
- One task, done well: this is a single-purpose conversion tool, not a dashboard -- resist adding unrelated surface area.
- Respect the user's hardware honesty: the backend already reports real worker counts and resource constraints; the UI should surface that truth, not hide it behind generic spinners.
