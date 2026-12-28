"""Composition root — wires all layers and launches the application."""
import sys
import traceback
from pathlib import Path

_LOG = Path.home() / "docflow_crash.log"

def _excepthook(exc_type, exc_value, exc_tb):
    _LOG.write_text("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = _excepthook

import threading

def _thread_excepthook(args):
    msg = "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback))
    with _LOG.open("a") as f:
        f.write(f"\n--- Thread exception in {args.thread} ---\n{msg}")

threading.excepthook = _thread_excepthook

if sys.platform == "win32":
    import ctypes

    # Running via `python main.py`, Windows taskbars the window under
    # python.exe's own icon regardless of setWindowIcon -- an explicit
    # AppUserModelID is what makes Windows treat this as its own app.
    # argtypes/restype must be set explicitly: without them, ctypes' default
    # guess for how to marshal the Python str can produce a stdcall
    # stack-frame mismatch and crash the process outright (seen as exit code
    # -2147483645 / STATUS_BREAKPOINT) rather than raising a catchable error.
    try:
        _set_app_id = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        _set_app_id.argtypes = [ctypes.c_wchar_p]
        _set_app_id.restype = ctypes.c_long
        _set_app_id(ctypes.c_wchar_p("DocFlow.DesktopApp"))
    except OSError:
        pass

    import subprocess

    # docling's own TesseractOcrCliModel shells out via raw subprocess.Popen/run
    # with no console suppression (unlike pytesseract, which already sets
    # STARTF_USESHOWWINDOW/SW_HIDE) -- every OCR call it makes flashes a console
    # window on a windowed (console=False) build. Patching Popen process-wide is
    # the standard fix for this class of bug: it silences any subprocess call
    # from any library, not just the ones we can edit.
    _original_popen_init = subprocess.Popen.__init__

    def _popen_init_no_window(self, *args, **kwargs):
        kwargs.setdefault("creationflags", subprocess.CREATE_NO_WINDOW)
        _original_popen_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = _popen_init_no_window

from typing import Callable

from PyQt6.QtWidgets import QApplication

from docflow.features.conversion.use_case import ConvertDocumentsUseCase
from docflow.features.file_browser.use_case import ScanFolderUseCase
from docflow.features.llm.dtos import LLMConfigDTO
from docflow.features.llm.use_case import ConfigureLLMUseCase
from docflow.features.settings.dtos import SettingsDTO
from docflow.features.settings.use_case import LoadSettingsUseCase, SaveSettingsUseCase
from docflow.infrastructure.docling_adapter import DoclingAdapter
from docflow.infrastructure.json_settings_adapter import JsonSettingsAdapter
from docflow.infrastructure.markitdown_adapter import MarkItDownAdapter
from docflow.infrastructure.null_llm_adapter import NullLLMAdapter
from docflow.infrastructure.routing_adapter import RoutingAdapter
from docflow.infrastructure.ollama_adapter import OllamaAdapter
from docflow.infrastructure.system_theme import detect_system_theme
from docflow.presentation.app import DocFlowApp
from docflow.presentation.app_icon import build_app_icon


def _build_convert_factory(
    configure_llm: ConfigureLLMUseCase,
) -> Callable[[SettingsDTO], ConvertDocumentsUseCase]:
    def factory(settings: SettingsDTO) -> ConvertDocumentsUseCase:
        llm_provider = configure_llm.execute(
            LLMConfigDTO(
                mode=settings.image_mode,
                endpoint=settings.ollama_endpoint,
                model=settings.ollama_model,
            )
        )
        ocr_lang = settings.ocr_language if settings.ocr_enabled else None
        md_adapter = MarkItDownAdapter(llm_provider, settings.enable_plugins)
        docling_adapter = DoclingAdapter(ocr_language=ocr_lang)
        converter = RoutingAdapter(md_adapter, docling_adapter)
        return ConvertDocumentsUseCase(converter)

    return factory


def _headless_convert(source: str, output_dir: str, result_path: str) -> None:
    """Diagnostic-only entry point: run one real conversion through the exact
    production wiring, with no GUI, and write the result to result_path as
    JSON. Exists so the actual compiled build can be verified end-to-end
    (`DocFlow.exe --headless-convert <src> <out_dir> <result.json>`) without
    a human clicking through the GUI -- a windowed (console=False) build has
    nowhere else for output to go.
    """
    import json

    from docflow.features.conversion.dtos import ConversionRequestDTO

    null_llm = NullLLMAdapter()
    configure_llm = ConfigureLLMUseCase(null_provider=null_llm, ollama_provider_factory=OllamaAdapter)
    settings = SettingsDTO(output_dir=output_dir, ocr_enabled=True, ocr_language="eng")
    use_case = _build_convert_factory(configure_llm)(settings)
    request = ConversionRequestDTO(source_paths=[source], output_dir=output_dir, threads=1)
    try:
        results = use_case.execute(request)
        payload = [
            {
                "source_path": r.source_path,
                "output_path": r.output_path,
                "success": r.success,
                "error_message": r.error_message,
            }
            for r in results
        ]
    except Exception:
        payload = {"fatal_error": traceback.format_exc()}
    Path(result_path).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main() -> None:
    if len(sys.argv) >= 5 and sys.argv[1] == "--headless-convert":
        _headless_convert(sys.argv[2], sys.argv[3], sys.argv[4])
        return

    settings_repo = JsonSettingsAdapter()
    load_settings = LoadSettingsUseCase(settings_repo, detect_system_theme=detect_system_theme)
    save_settings = SaveSettingsUseCase(settings_repo)

    null_llm = NullLLMAdapter()
    configure_llm = ConfigureLLMUseCase(
        null_provider=null_llm,
        ollama_provider_factory=OllamaAdapter,
    )

    app = QApplication(sys.argv)
    app.setApplicationName("DocFlow")
    app.setWindowIcon(build_app_icon())

    window = DocFlowApp.create_window(
        scan_use_case=ScanFolderUseCase(),
        load_settings=load_settings,
        save_settings=save_settings,
        convert_use_case_factory=_build_convert_factory(configure_llm),
    )
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
