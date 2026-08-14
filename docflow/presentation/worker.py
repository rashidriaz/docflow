from PyQt6.QtCore import QThread, pyqtSignal

from docflow.features.conversion.dtos import (
    ConversionProgressDTO,
    ConversionRequestDTO,
    ConversionResultDTO,
)
from docflow.features.conversion.use_case import ConvertDocumentsUseCase


class ConversionWorker(QThread):
    """Runs ConvertDocumentsUseCase off the main thread, emitting Qt signals."""

    file_done = pyqtSignal(object)    # ConversionResultDTO
    progress  = pyqtSignal(object)    # ConversionProgressDTO
    finished_all = pyqtSignal(list)   # list[ConversionResultDTO]

    def __init__(
        self,
        use_case: ConvertDocumentsUseCase,
        request: ConversionRequestDTO,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._use_case = use_case
        self._request = request
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    def run(self) -> None:
        results = self._use_case.execute(
            self._request,
            on_file_done=self.file_done.emit,
            on_progress=self.progress.emit,
            should_stop=lambda: self._cancel_requested,
        )
        self.finished_all.emit(results)
