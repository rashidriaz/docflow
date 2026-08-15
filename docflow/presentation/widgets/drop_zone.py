import os

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QMouseEvent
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

_FILE_FILTER = (
    "Documents (*.pdf *.docx *.doc *.pptx *.ppt *.xlsx *.xls *.odt *.odp *.ods "
    "*.html *.htm *.txt *.rtf *.csv *.json *.xml *.epub *.zip "
    "*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.gif);;All Files (*)"
)


class DropZone(QFrame):
    folder_selected = pyqtSignal(str)
    files_selected  = pyqtSignal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("drop_zone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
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

        hint = QLabel("Click to browse files, or drop files / a folder here")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setObjectName("muted")

        browse_btn = QPushButton("Browse…")
        browse_btn.setFixedWidth(120)
        browse_btn.clicked.connect(self._on_browse)

        full_layout.addWidget(self._icon)
        full_layout.addWidget(hint)
        full_layout.addWidget(browse_btn, alignment=Qt.AlignmentFlag.AlignCenter)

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

        add_btn = QPushButton("Add More…")
        add_btn.setObjectName("ghost")
        add_btn.setFixedHeight(28)
        add_btn.clicked.connect(self._on_browse)

        compact_layout.addWidget(folder_icon)
        compact_layout.addWidget(self._path_label)
        compact_layout.addWidget(add_btn)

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

    def _on_browse(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Select Files", filter=_FILE_FILTER)
        if files:
            self.files_selected.emit(files)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_browse()
        super().mousePressEvent(event)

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
        dirs  = [p for p in paths if os.path.isdir(p)]
        files = [p for p in paths if os.path.isfile(p)]
        if dirs:
            self.folder_selected.emit(dirs[0])
        if files:
            self.files_selected.emit(files)

    def _set_drag_hover(self, active: bool) -> None:
        self.setProperty("drag_hover", active)
        self.style().polish(self)
