"""Composition root — wires all layers and launches the application."""
import sys
from typing import Callable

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
        converter = MarkItDownAdapter(llm_provider, settings.enable_plugins)
        return ConvertDocumentsUseCase(converter)

    return factory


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
