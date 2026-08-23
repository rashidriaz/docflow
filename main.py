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
from typing import Callable

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer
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
from docflow.infrastructure.tesseract_adapter import TesseractOCRAdapter
from docflow.infrastructure.ollama_adapter import OllamaAdapter
from docflow.presentation.app import DocFlowApp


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
        md_adapter = MarkItDownAdapter(llm_provider, settings.enable_plugins, ocr_language=ocr_lang)
        docling_adapter = DoclingAdapter(ocr_language=ocr_lang)
        ocr_adapter = TesseractOCRAdapter(settings.ocr_language) if settings.ocr_enabled else None
        converter = RoutingAdapter(md_adapter, docling_adapter, ocr_adapter)
        return ConvertDocumentsUseCase(converter)

    return factory


def _build_app_icon() -> QIcon:
    """Multi-resolution icon from SVG for crisp rendering on all DPI and taskbar."""
    svg = Path(__file__).parent / "resources" / "logo.svg"
    if svg.exists():
        renderer = QSvgRenderer(str(svg))
        if renderer.isValid():
            icon = QIcon()
            for size in (16, 24, 32, 48, 64, 128, 256):
                px = QPixmap(size, size)
                px.fill(Qt.GlobalColor.transparent)
                p = QPainter(px)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                renderer.render(p)
                p.end()
                icon.addPixmap(px)
            return icon

    # Fallback: draw "DF" rounded-rect in accent colour
    px = QPixmap(64, 64)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QBrush(QColor("#6079F8")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(0, 0, 64, 64, 14, 14)
    p.setPen(QColor("#FFFFFF"))
    f = QFont("Segoe UI", 22, QFont.Weight.Bold)
    p.setFont(f)
    p.drawText(px.rect(), Qt.AlignmentFlag.AlignCenter, "DF")
    p.end()
    return QIcon(px)


def main() -> None:
    settings_repo = JsonSettingsAdapter()
    load_settings = LoadSettingsUseCase(settings_repo)
    save_settings = SaveSettingsUseCase(settings_repo)

    null_llm = NullLLMAdapter()
    configure_llm = ConfigureLLMUseCase(
        null_provider=null_llm,
        ollama_provider_factory=OllamaAdapter,
    )

    app = QApplication(sys.argv)
    app.setApplicationName("DocFlow")
    app.setWindowIcon(_build_app_icon())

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
