from typing import Callable

from PyQt6.QtCore import QThread, pyqtSignal

from docflow.features.conversion.dtos import (
    ConversionProgressDTO,
    ConversionRequestDTO,
    ConversionResultDTO,
)
from docflow.features.conversion.use_case import ConvertDocumentsUseCase
from docflow.features.settings.dtos import SettingsDTO


class ConversionWorker(QThread):
    """Runs ConvertDocumentsUseCase off the main thread, emitting Qt signals.

    Takes the use_case FACTORY, not a pre-built use_case: constructing a
    converter (DoclingAdapter in particular) loads real ML model weights,
    which is slow enough to freeze the UI if done on the calling thread. Doing
    that construction inside run() keeps it off the UI thread entirely.
    """

    file_done = pyqtSignal(object)    # ConversionResultDTO
    progress  = pyqtSignal(object)    # ConversionProgressDTO
    finished_all = pyqtSignal(list)   # list[ConversionResultDTO]
    init_failed = pyqtSignal(str)     # converter construction raised
    status = pyqtSignal(str)          # sub-file progress, e.g. "file.pdf: pages 21-40 of 64"

    def __init__(
        self,
        use_case_factory: Callable[[SettingsDTO], ConvertDocumentsUseCase],
        settings: SettingsDTO,
        request: ConversionRequestDTO,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._use_case_factory = use_case_factory
        self._settings = settings
        self._request = request
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    def run(self) -> None:
        try:
            use_case = self._use_case_factory(self._settings)
        except Exception as exc:
            self.init_failed.emit(str(exc))
            return
        results = use_case.execute(
            self._request,
            on_file_done=self.file_done.emit,
            on_progress=self.progress.emit,
            should_stop=lambda: self._cancel_requested,
            on_status=self.status.emit,
        )
        self.finished_all.emit(results)
