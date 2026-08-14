from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

_BADGE_STYLES: dict[str, tuple[str, str]] = {
    "ready":      ("#1E2A4A", "#5B8BFF"),
    "converting": ("#2D2000", "#FF9800"),
    "done":       ("#1A3020", "#4CAF50"),
    "error":      ("#3A1515", "#F44336"),
}
_BADGE_LABELS: dict[str, str] = {
    "ready":      "Ready",
    "converting": "Converting...",
    "done":       "Done",
    "error":      "Error",
}

# Light-mode overrides for badge backgrounds
_BADGE_STYLES_LIGHT: dict[str, tuple[str, str]] = {
    "ready":      ("#E8EEFF", "#3B6EFF"),
    "converting": ("#FFF3E0", "#E65100"),
    "done":       ("#E8F5E9", "#2E7D32"),
    "error":      ("#FFEBEE", "#C62828"),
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
