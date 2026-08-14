from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

# rgba(r, g, b, a) where a is 0-255 in Qt stylesheets
_BADGE_STYLES: dict[str, tuple[str, str]] = {
    "ready":      ("rgba(96, 121, 248, 40)",  "#8A9DFB"),
    "converting": ("rgba(240, 171, 60, 40)",   "#F0AB3C"),
    "done":       ("rgba(76, 175, 125, 40)",   "#4CAF7D"),
    "error":      ("rgba(229, 99, 110, 40)",   "#E5636E"),
}
_BADGE_STYLES_LIGHT: dict[str, tuple[str, str]] = {
    "ready":      ("rgba(74, 94, 232, 25)",    "#4A5EE8"),
    "converting": ("rgba(192, 112, 48, 25)",   "#C07030"),
    "done":       ("rgba(45, 159, 92, 25)",    "#2D9F5C"),
    "error":      ("rgba(204, 59, 72, 25)",    "#CC3B48"),
}
_BADGE_LABELS: dict[str, str] = {
    "ready":      "Ready",
    "converting": "Converting...",
    "done":       "Done",
    "error":      "Error",
}


class StatusBadge(QLabel):
    def __init__(self, status: str = "ready", dark: bool = True, parent=None) -> None:
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedWidth(96)
        self._dark = dark
        self.set_status(status)

    def set_status(self, status: str) -> None:
        self._status = status
        palette = _BADGE_STYLES if self._dark else _BADGE_STYLES_LIGHT
        bg, fg = palette.get(status, palette["ready"])
        self.setText(_BADGE_LABELS.get(status, status))
        self.setStyleSheet(
            f"QLabel {{ background-color: {bg}; color: {fg}; "
            f"border-radius: 4px; padding: 2px 8px; "
            f"font-size: 11px; font-weight: 600; }}"
        )

    def update_theme(self, dark: bool) -> None:
        self._dark = dark
        self.set_status(self._status)
