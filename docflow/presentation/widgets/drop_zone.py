import os

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class DropZone(QFrame):
    folder_selected = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("drop_zone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(110)
        self.setMaximumHeight(130)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)
        layout.setContentsMargins(20, 16, 20, 16)

        icon = QLabel("📁")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size: 28px; background: transparent;")

        hint = QLabel("Drop a folder here, or click Browse")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setObjectName("muted")

        row = QHBoxLayout()
        row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.setSpacing(8)

        self._path_label = QLabel("")
        self._path_label.setObjectName("muted")
        self._path_label.setStyleSheet("font-size: 12px; background: transparent;")

        browse_btn = QPushButton("Browse Folder")
        browse_btn.setFixedWidth(130)
        browse_btn.clicked.connect(self._on_browse)

        row.addWidget(self._path_label)
        row.addWidget(browse_btn)

        layout.addWidget(icon)
        layout.addWidget(hint)
        layout.addLayout(row)

    def set_current_path(self, path: str) -> None:
        self._path_label.setText(path)

    def _on_browse(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Folder")
        if path:
            self.folder_selected.emit(path)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_drag_hover(True)

    def dragLeaveEvent(self, event) -> None:
        self._set_drag_hover(False)

    def dropEvent(self, event: QDropEvent) -> None:
        self._set_drag_hover(False)
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if os.path.isdir(path):
                self.folder_selected.emit(path)

    def _set_drag_hover(self, active: bool) -> None:
        self.setProperty("drag_hover", active)
        self.style().polish(self)
