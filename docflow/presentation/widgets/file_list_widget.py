from PyQt6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtWidgets import (
    QCheckBox,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from docflow.presentation.theme import DARK, ColorTokens
from docflow.presentation.view_models.file_vm import FileViewModel
from docflow.presentation.widgets.status_badge import StatusBadge

_STAGGER_MS = 25
_STAGGER_CAP = 20
FILE_CAP = 300


class FileItemWidget(QWidget):
    selection_changed = pyqtSignal(str, bool)
    remove_requested  = pyqtSignal(str)
    open_requested    = pyqtSignal(str)
    convert_requested = pyqtSignal(str)
    stop_requested    = pyqtSignal(str)

    def __init__(self, vm: FileViewModel, tokens: ColorTokens = DARK, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("file_item")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._vm = vm
        self._tokens = tokens
        self._output_path: str = ""
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        self._checkbox = QCheckBox()
        self._checkbox.setAccessibleName(f"Select {self._vm.name}")
        self._checkbox.setChecked(self._vm.selected)
        self._checkbox.toggled.connect(
            lambda checked: self.selection_changed.emit(self._vm.path, checked)
        )

        self._name_label = QLabel(self._vm.name)
        self._name_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._name_label.setStyleSheet("background: transparent;")

        self._size_label = QLabel(self._vm.size_display)
        self._size_label.setObjectName("muted")
        self._size_label.setFixedWidth(60)
        self._size_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._size_label.setStyleSheet("background: transparent; font-size: 12px;")

        self._ext_label = QLabel(self._vm.extension_display)
        self._ext_label.setObjectName("muted")
        self._ext_label.setFixedWidth(42)
        self._ext_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._ext_label.setStyleSheet("background: transparent; font-size: 12px;")

        self._badge = StatusBadge(self._vm.status, self._tokens)

        # Per-file action: "Convert" for ready files, "Retry" for failed ones
        self._action_btn = QPushButton("Convert")
        self._action_btn.setObjectName("ghost")
        self._action_btn.setFixedHeight(26)
        self._action_btn.clicked.connect(self._on_action)

        self._open_btn = QPushButton("Open")
        self._open_btn.setObjectName("ghost")
        # Not setFixedWidth: the label becomes "Open <EXT>" once a file is
        # done (e.g. "Open HTML"), which a width sized for "Open" clips.
        self._open_btn.setMinimumWidth(52)
        self._open_btn.setFixedHeight(26)
        self._open_btn.setToolTip("Open source file")
        self._open_btn.clicked.connect(self._on_open)

        self._remove_btn = QPushButton("✕")
        self._remove_btn.setObjectName("ghost")
        self._remove_btn.setFixedSize(32, 32)
        self._remove_btn.setToolTip("Remove from list")
        self._remove_btn.clicked.connect(lambda: self.remove_requested.emit(self._vm.path))

        layout.addWidget(self._checkbox)
        layout.addWidget(self._name_label)
        layout.addWidget(self._size_label)
        layout.addWidget(self._ext_label)
        layout.addWidget(self._badge)
        layout.addWidget(self._action_btn)
        layout.addWidget(self._open_btn)
        layout.addWidget(self._remove_btn)
        self.setFixedHeight(50)

        self._refresh_buttons()

    def _on_action(self) -> None:
        if self._vm.status == "converting":
            self.stop_requested.emit(self._vm.path)
        elif self._vm.status == "error":
            self._vm.status = "ready"
            self._badge.set_status("ready")
            self.convert_requested.emit(self._vm.path)
        else:
            self.convert_requested.emit(self._vm.path)

    def _on_open(self) -> None:
        self.open_requested.emit(self._output_path if self._output_path else self._vm.path)

    def _refresh_buttons(self) -> None:
        status = self._vm.status
        if status == "converting":
            self._action_btn.setText("Stop")
            self._action_btn.setVisible(True)
            self._action_btn.setEnabled(True)
        elif status == "error":
            self._action_btn.setText("Retry")
            self._action_btn.setVisible(True)
            self._action_btn.setEnabled(True)
        elif status == "ready":
            self._action_btn.setText("Convert")
            self._action_btn.setVisible(True)
            self._action_btn.setEnabled(True)
        elif status == "done":
            self._action_btn.setText("Convert Again")
            self._action_btn.setVisible(True)
            self._action_btn.setEnabled(True)
        else:
            self._action_btn.setVisible(False)

        if status == "done" and self._output_path:
            ext = self._output_path.rsplit(".", 1)[-1].upper()
            self._open_btn.setText(f"Open {ext}")
            self._open_btn.setToolTip(f"Open: {self._output_path}")

    def update_status(self, status: str, output_path: str = "", error: str = "") -> None:
        self._vm.status = status
        self._vm.error_message = error
        self._badge.set_status(status)
        if status == "done" and output_path:
            self._output_path = output_path
        if error:
            self._name_label.setToolTip(error)
        # Re-enable controls once terminal state is reached
        if status in ("done", "error"):
            self._checkbox.setEnabled(True)
            self._remove_btn.setEnabled(True)
        self._refresh_buttons()

    def lock(self) -> None:
        """Lock this file row while its conversion is in progress."""
        self._checkbox.setEnabled(False)
        self._remove_btn.setEnabled(False)

    def set_interactive(self, enabled: bool) -> None:
        """Batch-level enable/disable (doesn't override per-file lock)."""
        if self._vm.status == "converting":
            return  # locked by conversion — don't touch
        self._checkbox.setEnabled(enabled)
        self._remove_btn.setEnabled(enabled)
        self._action_btn.setEnabled(enabled)

    def set_selected(self, selected: bool) -> None:
        self._checkbox.blockSignals(True)
        self._checkbox.setChecked(selected)
        self._checkbox.blockSignals(False)
        self._vm.selected = selected

    def update_theme(self, tokens: ColorTokens) -> None:
        self._tokens = tokens
        self._badge.update_theme(tokens)

    @property
    def vm(self) -> FileViewModel:
        return self._vm


class FileListWidget(QScrollArea):
    selection_changed = pyqtSignal(str, bool)
    remove_requested  = pyqtSignal(str)
    open_requested    = pyqtSignal(str)
    convert_requested = pyqtSignal(str)
    stop_requested    = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._items: dict[str, FileItemWidget] = {}
        self._animations: list[QPropertyAnimation] = []
        self._tokens: ColorTokens = DARK
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumHeight(0)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._layout.addStretch()

        self.setWidget(self._container)

    def populate(self, vms: list[FileViewModel]) -> None:
        self.clear()
        self.append_items(vms)

    def append_items(self, vms: list[FileViewModel]) -> None:
        remaining = FILE_CAP - len(self._items)
        for i, vm in enumerate(vms[:remaining]):
            if vm.path in self._items:
                continue
            item = FileItemWidget(vm, self._tokens)
            item.selection_changed.connect(self.selection_changed)
            item.remove_requested.connect(self._on_remove)
            item.open_requested.connect(self.open_requested)
            item.convert_requested.connect(self.convert_requested)
            item.stop_requested.connect(self.stop_requested)
            self._items[vm.path] = item
            self._layout.insertWidget(self._layout.count() - 1, item)
            self._animate_in(item, min(i, _STAGGER_CAP) * _STAGGER_MS)

    def remove_selected(self) -> None:
        for path in list(self._items.keys()):
            if self._items[path].vm.selected:
                self._on_remove(path)

    def _on_remove(self, path: str) -> None:
        if path not in self._items:
            return
        item = self._items.pop(path)
        self._layout.removeWidget(item)
        item.deleteLater()
        self.remove_requested.emit(path)

    def clear(self) -> None:
        for anim in self._animations:
            anim.stop()
        self._animations.clear()
        for item in self._items.values():
            self._layout.removeWidget(item)
            item.deleteLater()
        self._items.clear()

    def update_file_status(
        self, path: str, status: str, output_path: str = "", error: str = ""
    ) -> None:
        if path in self._items:
            self._items[path].update_status(status, output_path, error)

    def lock_file(self, path: str) -> None:
        if path in self._items:
            self._items[path].lock()

    def select_all(self) -> None:
        for item in self._items.values():
            if item.vm.status != "converting":
                item.set_selected(True)

    def deselect_all(self) -> None:
        for item in self._items.values():
            if item.vm.status != "converting":
                item.set_selected(False)

    def apply_filter(self, text: str) -> None:
        q = text.lower()
        for item in self._items.values():
            item.setVisible(not q or q in item.vm.name.lower())

    def set_interactive(self, enabled: bool) -> None:
        for item in self._items.values():
            item.set_interactive(enabled)

    def update_theme(self, tokens: ColorTokens) -> None:
        self._tokens = tokens
        for item in self._items.values():
            item.update_theme(tokens)

    def _show_context_menu(self, pos) -> None:
        menu = QMenu(self)
        menu.addAction("Select All", self.select_all)
        menu.addAction("Deselect All", self.deselect_all)
        menu.addSeparator()
        menu.addAction("Remove Selected", self.remove_selected)
        menu.exec(self.mapToGlobal(pos))

    @property
    def selected_paths(self) -> list[str]:
        return [
            path
            for path, item in self._items.items()
            if item.isVisible() and item.vm.selected
        ]

    @property
    def visible_count(self) -> int:
        return sum(1 for item in self._items.values() if item.isVisible())

    def _animate_in(self, widget: QWidget, delay_ms: int) -> None:
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(0.0)
        widget.setGraphicsEffect(effect)

        def _start() -> None:
            anim = QPropertyAnimation(effect, b"opacity")
            anim.setDuration(180)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)

            def _done():
                widget.setGraphicsEffect(None)
                if anim in self._animations:
                    self._animations.remove(anim)

            anim.finished.connect(_done)
            self._animations.append(anim)
            anim.start()

        QTimer.singleShot(delay_ms, _start)
