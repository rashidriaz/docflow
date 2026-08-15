# DocFlow

A Windows desktop app that converts documents and images into clean, AI-readable Markdown. Drop a folder or individual files onto it, click **Convert**, and get `.md` files ready for LLMs, RAG pipelines, or just archiving.

<img width="1912" height="1133" alt="image" src="https://github.com/user-attachments/assets/a3cf8eb6-b9ec-4e24-94a7-1f484262428e" />


---

## What it does

- Converts **PDF, DOCX, PPTX, XLSX, HTML, CSV, JSON, XML** to Markdown via [Microsoft MarkItDown](https://github.com/microsoft/markitdown)
- Converts **images (PNG, JPG, BMP, TIFF, GIF)** to Markdown via [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (bundled — nothing to install)
- Extracts and OCRs **images embedded inside DOCX and PPTX** files — scanned pages, screenshots, inserted pictures
- OCRs **scanned PDFs** by rendering each page and running Tesseract on it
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
| Documents | `.pdf` | MarkItDown (pdfminer text extraction) + Tesseract page render for scanned PDFs |
| Documents | `.docx`, `.pptx` | MarkItDown text + Tesseract for embedded images |
| Spreadsheets | `.xlsx`, `.xls` | MarkItDown |
| Web | `.html`, `.htm` | MarkItDown |
| Data | `.csv`, `.json`, `.xml` | MarkItDown |
| Images | `.png`, `.jpg`, `.jpeg`, `.bmp`, `.tiff`, `.tif`, `.gif` | Tesseract OCR |

---

## Usage

### Basic

1. Launch `DocFlow.exe`
2. On first run, choose an output folder (or click **Change** anytime)
3. Drag a folder or individual files onto the drop zone — or click the drop zone to browse
4. Select which files to convert (all selected by default)
5. Click **Convert All** or right-click a single file → **Convert**
6. `.md` files appear in the output folder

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
| Output folder | *(none)* | Where `.md` files are written |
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

Instead of OCR, DocFlow can send images to a local Ollama model for a natural-language description.

1. Install [Ollama](https://ollama.com) and pull a multimodal model:
   ```
   ollama pull llava
   ```
2. In DocFlow Settings → Image Mode → **Ollama**
3. Set the endpoint (`http://localhost:11434/v1`) and model name (`llava`)

This replaces Tesseract for image files. For embedded images inside DOCX/PPTX, Tesseract is always used regardless of this setting.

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
│   ├── markitdown_adapter.py   # MarkItDown + embedded-image OCR
│   ├── tesseract_adapter.py    # Standalone image → text
│   ├── routing_adapter.py      # Routes images vs documents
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
