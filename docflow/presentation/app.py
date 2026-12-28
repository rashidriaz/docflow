from typing import Callable

from docflow.features.conversion.use_case import ConvertDocumentsUseCase
from docflow.features.file_browser.use_case import ScanFolderUseCase
from docflow.features.settings.dtos import SettingsDTO
from docflow.features.settings.use_case import LoadSettingsUseCase, SaveSettingsUseCase
from docflow.presentation.web_main_window import MainWindow


class DocFlowApp:
    """Factory for the main application window.

    Accepts use-case instances so real and mock implementations
    can both be injected (production vs. visual tests).
    """

    @staticmethod
    def create_window(
        scan_use_case: ScanFolderUseCase,
        load_settings: LoadSettingsUseCase,
        save_settings: SaveSettingsUseCase,
        convert_use_case_factory: Callable[[SettingsDTO], ConvertDocumentsUseCase],
    ) -> MainWindow:
        return MainWindow(
            scan_use_case=scan_use_case,
            load_settings=load_settings,
            save_settings=save_settings,
            convert_use_case_factory=convert_use_case_factory,
        )
