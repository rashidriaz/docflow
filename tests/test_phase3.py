"""Phase 3 E2E test — real markItDown conversion, real settings, live GUI.

Run: python tests/test_phase3.py

Creates a temp folder with a real .html and .txt file, wires the actual
use cases (no mocks), and launches the full app pointed at that folder.
Converts both files and verifies .html output exists.

Can also be run headless (no GUI) with: python tests/test_phase3.py --headless
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

HEADLESS = "--headless" in sys.argv


def test_e2e_conversion_headless(tmp_src: str, tmp_out: str) -> None:
    """Exercises the full stack without a GUI."""
    from docflow.features.conversion.dtos import ConversionRequestDTO
    from docflow.features.conversion.use_case import ConvertDocumentsUseCase
    from docflow.features.file_browser.use_case import ScanFolderUseCase
    from docflow.features.llm.dtos import LLMConfigDTO
    from docflow.features.llm.use_case import ConfigureLLMUseCase
    from docflow.features.settings.use_case import LoadSettingsUseCase
    from docflow.infrastructure.json_settings_adapter import JsonSettingsAdapter
    from docflow.infrastructure.markitdown_adapter import MarkItDownAdapter
    from docflow.infrastructure.null_llm_adapter import NullLLMAdapter
    from docflow.infrastructure.ollama_adapter import OllamaAdapter

    # ── File browser feature ──────────────────────────────────────────────────
    scan = ScanFolderUseCase()
    result = scan.execute(tmp_src)
    assert result.total_count == 1, f"Expected 1 file (html only), got {result.total_count}"
    names = {f.name for f in result.files}
    assert "sample.html" in names
    assert "notes.txt" not in names  # .txt not in supported extensions

    # ── Settings feature ──────────────────────────────────────────────────────
    os.environ["LOCALAPPDATA"] = tmp_out  # Redirect config to temp dir
    settings = LoadSettingsUseCase(JsonSettingsAdapter()).execute()
    assert settings.threads >= 1
    assert settings.image_mode == "off"

    # ── LLM feature ───────────────────────────────────────────────────────────
    null_llm = NullLLMAdapter()
    configure_llm = ConfigureLLMUseCase(null_llm, OllamaAdapter)
    provider = configure_llm.execute(LLMConfigDTO(mode="off", endpoint="", model=""))
    assert not provider.is_available()

    # ── Conversion feature ────────────────────────────────────────────────────
    converter = MarkItDownAdapter(provider, enable_plugins=False)
    use_case = ConvertDocumentsUseCase(converter)

    html_path = str(Path(tmp_src) / "sample.html")
    request = ConversionRequestDTO(
        source_paths=[html_path],
        output_dir=tmp_out,
        threads=1,
    )
    progress_log: list = []
    results = use_case.execute(request, on_progress=lambda p: progress_log.append(p))

    assert len(results) == 1
    assert results[0].success, f"Conversion failed: {results[0].error_message}"
    out_file = Path(tmp_out) / "sample.html.html"
    assert out_file.exists(), "Output .html file not created"
    content = out_file.read_text(encoding="utf-8")
    assert "DocFlow" in content, "Expected file content in HTML output"
    assert len(progress_log) == 1

    print("PASS headless E2E: scan -> settings -> llm -> convert -> html output")


def _launch_gui(tmp_src: str) -> None:
    from PyQt6.QtWidgets import QApplication
    from docflow.features.conversion.use_case import ConvertDocumentsUseCase
    from docflow.features.file_browser.use_case import ScanFolderUseCase
    from docflow.features.llm.dtos import LLMConfigDTO
    from docflow.features.llm.use_case import ConfigureLLMUseCase
    from docflow.features.settings.dtos import SettingsDTO
    from docflow.features.settings.use_case import LoadSettingsUseCase, SaveSettingsUseCase
    from docflow.infrastructure.json_settings_adapter import JsonSettingsAdapter
    from docflow.infrastructure.markitdown_adapter import MarkItDownAdapter
    from docflow.infrastructure.null_llm_adapter import NullLLMAdapter
    from docflow.infrastructure.ollama_adapter import OllamaAdapter
    from docflow.presentation.app import DocFlowApp

    null_llm = NullLLMAdapter()
    configure_llm = ConfigureLLMUseCase(null_llm, OllamaAdapter)

    def factory(settings: SettingsDTO) -> ConvertDocumentsUseCase:
        provider = configure_llm.execute(
            LLMConfigDTO(settings.image_mode, settings.ollama_endpoint, settings.ollama_model)
        )
        return ConvertDocumentsUseCase(MarkItDownAdapter(provider, settings.enable_plugins))

    settings_repo = JsonSettingsAdapter()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("DocFlow — Phase 3 Test")

    window = DocFlowApp.create_window(
        scan_use_case=ScanFolderUseCase(),
        load_settings=LoadSettingsUseCase(settings_repo),
        save_settings=SaveSettingsUseCase(settings_repo),
        convert_use_case_factory=factory,
    )
    # Pre-load the temp folder so the file list is populated on open
    window._on_folder_selected(tmp_src)
    window.show()
    import sys as _sys
    from PyQt6.QtWidgets import QApplication
    _sys.exit(QApplication.instance().exec())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp_src, \
         tempfile.TemporaryDirectory() as tmp_out:

        # Create real test files
        (Path(tmp_src) / "sample.html").write_text(
            "<html><body><h1>DocFlow</h1><p>Test document.</p></body></html>",
            encoding="utf-8",
        )
        (Path(tmp_src) / "notes.txt").write_text("ignored", encoding="utf-8")

        if HEADLESS:
            test_e2e_conversion_headless(tmp_src, tmp_out)
            print("\nAll Phase 3 headless tests passed.")
        else:
            # Run headless first, then launch GUI
            test_e2e_conversion_headless(tmp_src, tmp_out)
            print("\nHeadless tests passed. Launching GUI (close the window to exit)...")
            _launch_gui(tmp_src)
