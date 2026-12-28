"""Shared multi-resolution app icon, built from resources/logo.svg so the
taskbar, Alt-Tab, and title bar all get crisp icons at every size Windows
asks for instead of one blurry rasterization of the vector source.
"""
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

_LOGO_PATH = Path(__file__).parent.parent.parent / "resources" / "logo.svg"


def build_app_icon() -> QIcon:
    if _LOGO_PATH.exists():
        renderer = QSvgRenderer(str(_LOGO_PATH))
        if renderer.isValid():
            icon = QIcon()
            for size in (16, 24, 32, 48, 64, 128, 256):
                px = QPixmap(size, size)
                px.fill(Qt.GlobalColor.transparent)
                p = QPainter(px)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                renderer.render(p)
                p.end()
                icon.addPixmap(px)
            return icon

    # Fallback: draw "DF" rounded-rect in accent colour
    px = QPixmap(64, 64)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QBrush(QColor("#6079F8")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(0, 0, 64, 64, 14, 14)
    p.setPen(QColor("#FFFFFF"))
    p.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
    p.drawText(px.rect(), Qt.AlignmentFlag.AlignCenter, "DF")
    p.end()
    return QIcon(px)
