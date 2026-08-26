# DocFlow

A Windows desktop app that converts documents and images into clean, structured HTML — built to feed LLMs and RAG pipelines without wasting tokens on noise. Drop a folder or individual files onto it, click **Convert**, and get `.html` files with real `<table>` markup, not flattened guesswork.

<video src="https://raw.githubusercontent.com/rashidriaz/docflow/docling-ocr-prototype/docs/demo.mp4" controls muted width="720" poster="https://raw.githubusercontent.com/rashidriaz/docflow/docling-ocr-prototype/docs/demo-poster.jpg"></video>

<img width="1912" height="1133" alt="image" src="https://github.com/user-attachments/assets/a3cf8eb6-b9ec-4e24-94a7-1f484262428e" />


---

## What it does

- Converts **PDF, DOCX, PPTX, XLSX, HTML, CSV** via [docling](https://github.com/docling-project/docling) — real layout and table-structure analysis, not flat text extraction. A table docling detects, including one that started as pixels in a scan or photo, round-trips as an actual `<table>` — the shape an LLM can parse directly instead of re-deriving rows and columns from a wall of text.
- Converts **standalone images (PNG, JPG, BMP, TIFF)** the same way — docling runs its full layout + table-structure + OCR pipeline on a photographed or scanned page, not just a flat OCR text dump
- Converts **JSON/XML** to HTML via [Microsoft MarkItDown](https://github.com/microsoft/markitdown) (docling has no native backend for these)
- Extracts and OCRs **images embedded inside DOCX and PPTX** files — scanned pages, screenshots, inserted pictures
- Handles **large scanned PDFs without exhausting memory** — converts in page batches instead of loading the whole document's rendered images at once
- Optional **local LLM image captioning** via [Ollama](https://ollama.com) (LLaVA or any multimodal model)
- Converts **multiple files in parallel** (configurable thread count)
- Dark and light theme, drag-and-drop, per-file status, cancel mid-batch

---

## Download

Grab the latest release from the [Releases page](https://github.com/rashidriaz/docflow/releases).

1. Download `DocFlow-vX.Y.zip`
2. Unzip anywhere
3. Run `DocFlow.exe`

No Python, no installer, no dependencies. Tesseract is bundled inside.

---

## Supported file types

| Type | Format | How |
|------|--------|-----|
| Documents | `.pdf` | docling layout + table-structure analysis, batched by page; Tesseract OCR for scanned pages |
| Documents | `.docx`, `.pptx` | docling text + structure; Tesseract for embedded images |
| Spreadsheets | `.xlsx`, `.xls` | docling |
| Web | `.html`, `.htm` | docling |
| Data | `.csv` | docling |
| Data | `.json`, `.xml` | MarkItDown (no docling backend for these) |
| Images | `.png`, `.jpg`, `.jpeg`, `.bmp`, `.tiff`, `.tif` | docling's layout + table-structure + OCR pipeline |
| Images | `.gif` | MarkItDown (no docling image backend for this format) |

Every path above outputs `.html`, not Markdown — that's what lets a detected table survive as a real `<table>` instead of degrading into flat text.

---

## Usage

### Basic

1. Launch `DocFlow.exe`
2. On first run, choose an output folder (or click **Change** anytime)
3. Drag a folder or individual files onto the drop zone — or click the drop zone to browse
4. Select which files to convert (all selected by default)
5. Click **Convert All** or right-click a single file → **Convert**
6. `.html` files appear in the output folder

### Filtering

Type in the filter box to narrow the file list by name. **All** / **None** buttons select or deselect everything visible.

### Per-file controls

Each row shows a status badge and two action buttons:
- **Convert** — convert that file alone without touching the rest
- **Stop** — cancel just that file's conversion

The **Stop All** button cancels the entire batch.

---

## Settings

Open **⚙ Settings** from the header.

| Setting | Default | Description |
|---------|---------|-------------|
| Output folder | *(none)* | Where `.html` files are written |
| Threads | 4 | Files converted in parallel |
| OCR | Enabled, `eng` | Language code(s) passed to Tesseract. Use `+` for multiple: `eng+fra` |
| Image mode | Off | Set to **Ollama** to use a local multimodal LLM for image descriptions instead of OCR |
| Ollama endpoint | `http://localhost:11434/v1` | URL of your Ollama server |
| Ollama model | `llava` | Model name — must be a multimodal model |
| MarkItDown plugins | Disabled | Enable experimental MarkItDown plugin converters |
| Remember last folder | Enabled | Re-opens the last browsed folder on next launch |
| Theme | Dark | Dark or light |

Settings are stored in `%APPDATA%\DocFlow\settings.json`.

---

## OCR languages

Tesseract ships with English (`eng`) only. To add more languages:

1. Download the `.traineddata` file for your language from [tessdata](https://github.com/tesseract-ocr/tessdata)
2. Place it next to the bundled `tessdata` folder inside the DocFlow directory:
   `DocFlow\_internal\tesseract\tessdata\`
3. Set the language code in Settings → OCR Language

Common codes: `ara` (Arabic), `fra` (French), `deu` (German), `zho_sim` (Chinese Simplified), `jpn` (Japanese), `urd` (Urdu).

---

## Ollama / local LLM image captioning

DocFlow can send images to a local Ollama model for a natural-language description instead of OCR.

1. Install [Ollama](https://ollama.com) and pull a multimodal model:
   ```
   ollama pull llava
   ```
2. In DocFlow Settings → Image Mode → **Ollama**
3. Set the endpoint (`http://localhost:11434/v1`) and model name (`llava`)

> **Known gap:** since PDF/DOCX/PPTX/standalone images now route through docling (Tesseract-only OCR, no LLM wiring), this setting currently has no effect there — it's only reachable by MarkItDown's JSON/XML fallback path, which has no images to describe. Tracked as a follow-up; Image Mode is effectively inert until docling's picture-description pipeline is wired to the Ollama provider.

---

## Building from source

### Requirements

- Python 3.12
- Windows 10/11

### Setup

```powershell
git clone https://github.com/rashidriaz/docflow.git
cd docflow
pip install -r requirements.txt
python main.py
```

### Build the distributable exe

```powershell
.\build.ps1
```

The script:
1. Copies Tesseract from `C:\Program Files\Tesseract-OCR` into `vendor\tesseract\` (installs via winget if not present)
2. Runs PyInstaller with `DocFlow.spec`
3. Outputs `dist\DocFlow\DocFlow.exe`

Zip `dist\DocFlow\` and distribute.

> **Note:** `DocFlow.spec` contains absolute paths to the Python site-packages directory and is git-ignored. Re-generate it with `pyinstaller --collect-data magika main.py` if needed, then restore the `vendor/tesseract` datas entry.

---

## Architecture

```
docflow/
├── domain/               # Entities and port interfaces (no dependencies)
│   ├── document.py
│   ├── conversion_result.py
│   └── ports/
│       ├── converter_port.py
│       ├── llm_port.py
│       └── settings_port.py
├── features/             # Use cases (application logic)
│   ├── conversion/       # ConvertDocumentsUseCase
│   ├── file_browser/     # ScanFolderUseCase
│   ├── llm/              # ConfigureLLMUseCase
│   └── settings/         # LoadSettingsUseCase, SaveSettingsUseCase
├── infrastructure/       # Concrete adapters
│   ├── docling_adapter.py      # docling: layout + table-structure + OCR, batched PDF pages
│   ├── markitdown_adapter.py   # MarkItDown fallback for JSON/XML, rendered to HTML
│   ├── tesseract_adapter.py    # Shared bundled-tesseract.exe setup (used by docling_adapter)
│   ├── routing_adapter.py      # Routes docling-native formats vs markItDown fallback
│   ├── ollama_adapter.py       # Local LLM via Ollama
│   ├── null_llm_adapter.py     # No-op LLM (OCR-only mode)
│   └── json_settings_adapter.py
└── presentation/         # PyQt6 UI
    ├── main_window.py
    ├── app.py
    ├── worker.py          # QThread wrapper for conversion
    ├── theme.py
    ├── dialogs/
    └── widgets/
main.py                   # Composition root — wires all layers
```

The architecture follows a ports-and-adapters (hexagonal) pattern. The domain and feature layers have no knowledge of Qt, MarkItDown, or Tesseract — those are all swappable infrastructure concerns.

---

## Crash log

If the app crashes silently, check `%USERPROFILE%\docflow_crash.log`.

---

## License

MIT
