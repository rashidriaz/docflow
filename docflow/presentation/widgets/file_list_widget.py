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
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from docflow.presentation.view_models.file_vm import FileViewModel
from docflow.presentation.widgets.status_badge import StatusBadge

_STAGGER_MS = 25
_STAGGER_CAP = 20   # Max items that get stagger delay; rest appear instantly


class FileItemWidget(QWidget):
    selection_changed = pyqtSignal(str, bool)   # path, selected

    def __init__(self, vm: FileViewModel, dark: bool = True, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("file_item")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._vm = vm
        self._dark = dark
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 16, 10)
        layout.setSpacing(12)

        self._checkbox = QCheckBox()
        self._checkbox.setChecked(self._vm.selected)
        self._checkbox.toggled.connect(
            lambda checked: self.selection_changed.emit(self._vm.path, checked)
        )

        self._name_label = QLabel(self._vm.name)
        self._name_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self._name_label.setStyleSheet("background: transparent;")

        self._size_label = QLabel(self._vm.size_display)
        self._size_label.setObjectName("muted")
        self._size_label.setFixedWidth(64)
        self._size_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._size_label.setStyleSheet("background: transparent; font-size: 12px;")

        self._ext_label = QLabel(self._vm.extension_display)
        self._ext_label.setObjectName("muted")
        self._ext_label.setFixedWidth(46)
        self._ext_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._ext_label.setStyleSheet("background: transparent; font-size: 12px;")

        self._badge = StatusBadge(self._vm.status, self._dark)

        layout.addWidget(self._checkbox)
        layout.addWidget(self._name_label)
        layout.addWidget(self._size_label)
        layout.addWidget(self._ext_label)
        layout.addWidget(self._badge)
        self.setFixedHeight(50)

    def update_status(self, status: str, error: str = "") -> None:
        self._vm.status = status
        self._vm.error_message = error
        self._badge.set_status(status)
        if error:
            self._name_label.setToolTip(error)

    def set_selected(self, selected: bool) -> None:
        self._checkbox.blockSignals(True)
        self._checkbox.setChecked(selected)
        self._checkbox.blockSignals(False)
        self._vm.selected = selected

    def set_enabled_interactive(self, enabled: bool) -> None:
        self._checkbox.setEnabled(enabled)

    def update_theme(self, dark: bool) -> None:
        self._dark = dark
        self._badge.update_theme(dark)

    @property
    def vm(self) -> FileViewModel:
        return self._vm


class FileListWidget(QScrollArea):
    selection_changed = pyqtSignal(str, bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._items: dict[str, FileItemWidget] = {}
        self._animations: list[QPropertyAnimation] = []
        self._dark = True
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._layout.addStretch()

        self.setWidget(self._container)

    def populate(self, vms: list[FileViewModel]) -> None:
        self.clear()
        for i, vm in enumerate(vms):
            item = FileItemWidget(vm, self._dark)
            item.selection_changed.connect(self.selection_changed)
            self._items[vm.path] = item

            # Insert before the stretch at the end
            self._layout.insertWidget(self._layout.count() - 1, item)
            self._animate_in(item, min(i, _STAGGER_CAP) * _STAGGER_MS)

    def clear(self) -> None:
        for anim in self._animations:
            anim.stop()
        self._animations.clear()
        for item in self._items.values():
            self._layout.removeWidget(item)
            item.deleteLater()
        self._items.clear()

    def update_file_status(self, path: str, status: str, error: str = "") -> None:
        if path in self._items:
            self._items[path].update_status(status, error)

    def select_all(self) -> None:
        for item in self._items.values():
            item.set_selected(True)

    def deselect_all(self) -> None:
        for item in self._items.values():
            item.set_selected(False)

    def apply_filter(self, text: str) -> None:
        q = text.lower()
        for item in self._items.values():
            visible = not q or q in item.vm.name.lower()
            item.setVisible(visible)

    def set_interactive(self, enabled: bool) -> None:
        for item in self._items.values():
            item.set_enabled_interactive(enabled)

    def update_theme(self, dark: bool) -> None:
        self._dark = dark
        for item in self._items.values():
            item.update_theme(dark)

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

    @property
    def selected_count(self) -> int:
        return len(self.selected_paths)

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
            anim.finished.connect(lambda: self._animations.remove(anim) if anim in self._animations else None)
            self._animations.append(anim)
            anim.start()

        QTimer.singleShot(delay_ms, _start)
