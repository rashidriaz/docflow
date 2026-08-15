from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget


class ProgressPanel(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._anim: QPropertyAnimation | None = None
        self._setup_ui()
        self.reset()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(False)
        self._bar.setMaximumHeight(8)

        info_row = QHBoxLayout()
        self._count_label = QLabel("")
        self._count_label.setObjectName("muted")
        self._count_label.setStyleSheet("font-size: 12px;")

        self._file_label = QLabel("")
        self._file_label.setObjectName("muted")
        self._file_label.setStyleSheet("font-size: 12px;")
        self._file_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        info_row.addWidget(self._count_label)
        info_row.addWidget(self._file_label)

        layout.addWidget(self._bar)
        layout.addLayout(info_row)

    def update(self, completed: int, total: int, current_file: str) -> None:
        if self._bar.maximum() == 0:   # switch from indeterminate to determinate
            self._bar.setRange(0, 100)
        pct = int(completed / total * 100) if total else 0
        self._animate_bar(pct)
        self._count_label.setText(f"{completed} / {total} files")
        self._file_label.setText(current_file)

    def start(self, total: int) -> None:
        """Show indeterminate state at the very beginning of a batch."""
        self._bar.setRange(0, 0)   # indeterminate / marquee
        self._count_label.setObjectName("muted")
        self._count_label.setText(f"0 / {total} files")
        self._file_label.setText("Starting…")

    def reset(self) -> None:
        if self._anim:
            self._anim.stop()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._count_label.setObjectName("muted")
        self._count_label.setText("")
        self._file_label.setText("")

    def finish(self, succeeded: int, total: int, failed: int = 0) -> None:
        if self._bar.maximum() == 0:   # still indeterminate — switch first
            self._bar.setRange(0, 100)
        self._animate_bar(100)
        if failed > 0:
            self._count_label.setObjectName("error")
            self._count_label.setText(f"{succeeded} done · {failed} failed")
        else:
            self._count_label.setObjectName("success")
            self._count_label.setText(f"{succeeded} / {total} completed")
        self._count_label.style().polish(self._count_label)
        self._file_label.setText("")

    def _animate_bar(self, target: int) -> None:
        if self._anim:
            self._anim.stop()
        self._anim = QPropertyAnimation(self._bar, b"value")
        self._anim.setDuration(300)
        self._anim.setStartValue(self._bar.value())
        self._anim.setEndValue(target)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.start()
