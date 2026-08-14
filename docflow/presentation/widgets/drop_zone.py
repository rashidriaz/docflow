import os

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class DropZone(QFrame):
    folder_selected = pyqtSignal(str)
    files_selected = pyqtSignal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("drop_zone")
        self.setAcceptDrops(True)
        self._setup_ui()
        self._set_compact(False)

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── Full mode ─────────────────────────────────────────────
        self._full_widget = QWidget()
        full_layout = QVBoxLayout(self._full_widget)
        full_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        full_layout.setSpacing(6)
        full_layout.setContentsMargins(20, 16, 20, 16)

        self._icon = QLabel("📁")
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon.setStyleSheet("font-size: 28px; background: transparent;")

        hint = QLabel("Drop files or a folder here, or use the buttons below")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setObjectName("muted")

        btn_row = QHBoxLayout()
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_row.setSpacing(8)

        browse_folder_btn = QPushButton("Browse Folder")
        browse_folder_btn.setFixedWidth(130)
        browse_folder_btn.clicked.connect(self._on_browse_folder)

        browse_files_btn = QPushButton("Add Files…")
        browse_files_btn.setFixedWidth(110)
        browse_files_btn.clicked.connect(self._on_browse_files)

        btn_row.addWidget(browse_folder_btn)
        btn_row.addWidget(browse_files_btn)

        full_layout.addWidget(self._icon)
        full_layout.addWidget(hint)
        full_layout.addLayout(btn_row)

        # ── Compact mode ──────────────────────────────────────────
        self._compact_widget = QWidget()
        compact_layout = QHBoxLayout(self._compact_widget)
        compact_layout.setContentsMargins(16, 0, 12, 0)
        compact_layout.setSpacing(8)

        folder_icon = QLabel("📁")
        folder_icon.setStyleSheet("font-size: 16px; background: transparent;")
        folder_icon.setFixedWidth(22)

        self._path_label = QLabel("")
        self._path_label.setObjectName("muted")
        self._path_label.setStyleSheet("font-size: 12px; background: transparent;")
        self._path_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        add_files_btn = QPushButton("Add Files")
        add_files_btn.setObjectName("ghost")
        add_files_btn.setFixedHeight(28)
        add_files_btn.clicked.connect(self._on_browse_files)

        change_btn = QPushButton("Change")
        change_btn.setObjectName("ghost")
        change_btn.setFixedHeight(28)
        change_btn.clicked.connect(self._on_browse_folder)

        compact_layout.addWidget(folder_icon)
        compact_layout.addWidget(self._path_label)
        compact_layout.addWidget(add_files_btn)
        compact_layout.addWidget(change_btn)

        outer.addWidget(self._full_widget)
        outer.addWidget(self._compact_widget)

    def set_current_path(self, path: str) -> None:
        self._path_label.setText(path)
        self._set_compact(bool(path))

    def _set_compact(self, compact: bool) -> None:
        self._full_widget.setVisible(not compact)
        self._compact_widget.setVisible(compact)
        if compact:
            self.setMinimumHeight(44)
            self.setMaximumHeight(44)
            self.setProperty("compact", True)
        else:
            self.setMinimumHeight(110)
            self.setMaximumHeight(130)
            self.setProperty("compact", False)
        self.style().polish(self)

    def _on_browse_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Folder")
        if path:
            self.folder_selected.emit(path)

    def _on_browse_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Files",
            "",
            "Documents (*.pdf *.docx *.doc *.pptx *.ppt *.xlsx *.xls *.odt *.odp *.ods "
            "*.html *.htm *.txt *.rtf *.csv *.json *.xml *.epub *.zip "
            "*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.gif);;All Files (*)",
        )
        if paths:
            self.files_selected.emit(paths)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_drag_hover(True)

    def dragLeaveEvent(self, event) -> None:
        self._set_drag_hover(False)

    def dropEvent(self, event: QDropEvent) -> None:
        self._set_drag_hover(False)
        urls = event.mimeData().urls()
        if not urls:
            return
        paths = [u.toLocalFile() for u in urls]
        dirs = [p for p in paths if os.path.isdir(p)]
        files = [p for p in paths if os.path.isfile(p)]
        if dirs:
            self.folder_selected.emit(dirs[0])
        if files:
            self.files_selected.emit(files)

    def _set_drag_hover(self, active: bool) -> None:
        self.setProperty("drag_hover", active)
        self.style().polish(self)
