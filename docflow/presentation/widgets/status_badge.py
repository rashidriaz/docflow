from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QProgressBar, QStackedWidget

from docflow.presentation.theme import DARK, ColorTokens

_LABELS: dict[str, str] = {
    "ready": "Ready",
    "done":  "Done  ✓",
    "error": "Error",
}


def _hex_to_rgba(hex_color: str, alpha: int) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"


class StatusBadge(QStackedWidget):
    """Badge that shows an animated progress bar while converting."""

    def __init__(self, status: str = "ready", tokens: ColorTokens = DARK, parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(100)
        self.setFixedHeight(24)
        self._tokens = tokens
        self._status = status

        self._label = QLabel()
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._bar = QProgressBar()
        self._bar.setRange(0, 0)  # indeterminate animation
        self._bar.setTextVisible(True)
        self._bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._bar.setFormat("Converting…")

        self.addWidget(self._label)   # index 0
        self.addWidget(self._bar)     # index 1

        self.set_status(status)

    def set_status(self, status: str) -> None:
        self._status = status
        t = self._tokens
        if status == "converting":
            bg    = _hex_to_rgba(t.warning, 35)
            chunk = _hex_to_rgba(t.warning, 90)
            self._bar.setStyleSheet(
                f"QProgressBar {{ background-color: {bg}; border: none; border-radius: 4px; "
                f"color: {t.warning}; font-size: 11px; font-weight: 600; "
                f"text-align: center; max-height: 24px; }}"
                f"QProgressBar::chunk {{ background-color: {chunk}; border-radius: 4px; }}"
            )
            self.setCurrentIndex(1)
        else:
            if status == "ready":   bg, fg = _hex_to_rgba(t.accent, 40),  t.accent_hover
            elif status == "done":  bg, fg = _hex_to_rgba(t.success, 40), t.success
            elif status == "error": bg, fg = _hex_to_rgba(t.error, 40),   t.error
            else:                   bg, fg = _hex_to_rgba(t.accent, 40),  t.accent_hover
            self._label.setText(_LABELS.get(status, status))
            self._label.setStyleSheet(
                f"QLabel {{ background-color: {bg}; color: {fg}; "
                f"border-radius: 4px; padding: 2px 8px; "
                f"font-size: 11px; font-weight: 600; }}"
            )
            self.setCurrentIndex(0)

    def update_theme(self, tokens: ColorTokens) -> None:
        self._tokens = tokens
        self.set_status(self._status)
