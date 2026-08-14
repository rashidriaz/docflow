import ctypes
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class ColorTokens:
    background: str
    surface: str
    surface_hover: str
    border: str
    accent: str
    accent_hover: str
    text_primary: str
    text_muted: str
    success: str
    error: str
    warning: str


# Deep indigo-navy: clearly dark but not harsh black
DARK = ColorTokens(
    background="#1C1E2E",
    surface="#252840",
    surface_hover="#2F3450",
    border="#363B5C",
    accent="#6079F8",
    accent_hover="#7A91FF",
    text_primary="#DCE1FA",
    text_muted="#5E647E",
    success="#4CAF7D",
    error="#E5636E",
    warning="#F0AB3C",
)

LIGHT = ColorTokens(
    background="#EEF0FB",
    surface="#FFFFFF",
    surface_hover="#E4E9FF",
    border="#C8CDE8",
    accent="#4A5EE8",
    accent_hover="#3A4ED8",
    text_primary="#1A1C2E",
    text_muted="#5A607E",
    success="#2D9F5C",
    error="#CC3B48",
    warning="#C07030",
)


def apply_titlebar_theme(win_id: int, dark: bool) -> None:
    """Force dark/light title bar via DWM on Windows 11."""
    if sys.platform != "win32":
        return
    try:
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        value = ctypes.c_int(1 if dark else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(win_id),
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(value),
            ctypes.sizeof(value),
        )
    except Exception:
        pass


def get_tokens(dark: bool) -> ColorTokens:
    return DARK if dark else LIGHT


def build_stylesheet(t: ColorTokens) -> str:
    return f"""
    QMainWindow  {{ background-color: {t.background}; }}
    QDialog      {{ background-color: {t.background}; }}

    QWidget {{
        font-family: "Segoe UI", sans-serif;
        font-size: 13px;
        color: {t.text_primary};
        background-color: transparent;
    }}

    /* ── Buttons ── */
    QPushButton {{
        background-color: {t.surface};
        border: 1px solid {t.border};
        border-radius: 6px;
        padding: 5px 14px;
        color: {t.text_primary};
        min-height: 30px;
    }}
    QPushButton:hover   {{ background-color: {t.surface_hover}; border-color: {t.accent}; }}
    QPushButton:pressed {{ background-color: {t.border}; }}
    QPushButton:disabled {{ color: {t.text_muted}; border-color: {t.border}; }}

    QPushButton#accent {{
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {t.accent_hover}, stop:1 {t.accent});
        border: none;
        color: #FFFFFF;
        font-weight: 600;
        min-height: 40px;
        min-width: 160px;
        font-size: 14px;
        border-radius: 8px;
        padding: 0 24px;
    }}
    QPushButton#accent:hover    {{
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #94ADFF, stop:1 {t.accent_hover});
    }}
    QPushButton#accent:pressed  {{ background-color: {t.accent}; }}
    QPushButton#accent:disabled {{ background-color: {t.border}; color: {t.text_muted}; }}

    QPushButton#ghost {{
        background-color: transparent;
        border: none;
        color: {t.text_muted};
        padding: 4px 10px;
        min-height: 26px;
        min-width: 0px;
        border-radius: 5px;
    }}
    QPushButton#ghost:hover   {{ color: {t.text_primary}; background-color: {t.surface}; }}
    QPushButton#ghost:pressed {{ background-color: {t.border}; }}

    QPushButton#link {{
        background-color: transparent;
        border: none;
        color: {t.accent};
        padding: 4px 0px;
        min-height: 20px;
        min-width: 0px;
        text-decoration: underline;
    }}
    QPushButton#link:hover {{ color: {t.accent_hover}; }}

    /* ── Inputs ── */
    QLineEdit {{
        background-color: {t.surface};
        border: 1.5px solid {t.border};
        border-radius: 6px;
        padding: 6px 10px;
        color: {t.text_primary};
        min-height: 28px;
        selection-background-color: {t.accent};
    }}
    QLineEdit:hover {{ border-color: {t.accent}; }}
    QLineEdit:focus {{ border-color: {t.accent}; background-color: {t.surface_hover}; }}

    /* ── Scroll ── */
    QScrollArea {{
        background-color: {t.surface};
        border: 1.5px solid {t.border};
        border-radius: 8px;
    }}
    QScrollArea > QWidget > QWidget {{ background-color: {t.surface}; }}

    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {t.border};
        border-radius: 4px;
        min-height: 32px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {t.text_muted}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}

    /* ── Focus rings ── */
    QPushButton:focus {{
        border-color: {t.accent};
        outline: none;
    }}
    QPushButton#accent:focus {{
        outline: 2px solid {t.accent_hover};
        outline-offset: 2px;
    }}
    QCheckBox:focus::indicator  {{ border-color: {t.accent}; }}
    QRadioButton:focus::indicator {{ border-color: {t.accent}; }}
    QSlider:focus::handle:horizontal {{ border: 2px solid {t.accent_hover}; }}

    /* ── Checkboxes ── */
    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{
        width: 17px; height: 17px;
        border: 2px solid {t.border};
        border-radius: 4px;
        background: {t.surface};
    }}
    QCheckBox::indicator:checked {{ background: {t.accent}; border-color: {t.accent}; }}
    QCheckBox::indicator:hover   {{ border-color: {t.accent}; }}

    /* ── Radio ── */
    QRadioButton {{ spacing: 8px; }}
    QRadioButton::indicator {{
        width: 16px; height: 16px;
        border: 2px solid {t.border};
        border-radius: 8px;
        background: {t.surface};
    }}
    QRadioButton::indicator:checked {{ background: {t.accent}; border-color: {t.accent}; }}
    QRadioButton::indicator:hover   {{ border-color: {t.accent}; }}

    /* ── Slider ── */
    QSlider::groove:horizontal {{
        background: {t.border}; height: 4px; border-radius: 2px;
    }}
    QSlider::sub-page:horizontal  {{ background: {t.accent}; border-radius: 2px; }}
    QSlider::handle:horizontal {{
        background: {t.accent};
        width: 16px; height: 16px;
        margin: -6px 0;
        border-radius: 8px;
        border: 2px solid {t.surface};
    }}

    /* ── Progress ── */
    QProgressBar {{
        background: {t.border};
        border: none;
        border-radius: 4px;
        max-height: 8px;
    }}
    QProgressBar::chunk {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {t.accent}, stop:1 {t.accent_hover});
        border-radius: 4px;
    }}

    /* ── Semantic labels ── */
    QLabel#muted   {{ color: {t.text_muted}; }}
    QLabel#title   {{ font-size: 17px; font-weight: 700; color: {t.text_primary}; }}
    QLabel#section {{ font-size: 11px; font-weight: 600; color: {t.text_muted}; letter-spacing: 0.8px; }}
    QLabel#success {{ color: {t.success}; font-weight: 600; }}
    QLabel#error   {{ color: {t.error};   font-weight: 600; }}

    /* ── Filter bar — QFrame so borders paint via style engine ── */
    QFrame#filter_bar {{
        background-color: {t.background};
        border-top: 1px solid {t.border};
        border-bottom: 1px solid {t.border};
    }}
    QFrame#filter_bar QLineEdit {{
        padding: 3px 10px;
    }}

    /* ── List widget (settings dialog OCR language list) ── */
    QListWidget {{
        background-color: {t.surface};
        border: 1.5px solid {t.border};
        border-radius: 6px;
        outline: none;
    }}
    QListWidget::item {{
        color: {t.text_primary};
        padding: 4px 8px;
        border-radius: 4px;
    }}
    QListWidget::item:hover {{ background-color: {t.surface_hover}; }}
    QListWidget::item:selected {{ background-color: {t.surface_hover}; }}

    /* ── Header ghost buttons — needs higher contrast against surface bg ── */
    QFrame#header QPushButton#ghost {{
        color: {t.text_primary};
        font-size: 13px;
    }}
    QFrame#header QPushButton#ghost:hover {{
        color: {t.text_primary};
        background-color: {t.border};
    }}

    /* ── Structural frames ── */
    QFrame#separator {{
        background-color: {t.border};
        max-height: 1px; min-height: 1px;
    }}
    QFrame#header {{
        background-color: {t.surface};
        border-bottom: 1.5px solid {t.border};
    }}
    QFrame#output_bar {{
        background-color: {t.surface};
        border-bottom: 1px solid {t.border};
    }}
    QFrame#action_bar {{
        background-color: {t.surface};
        border-top: 1.5px solid {t.border};
    }}

    /* ── Drop zone ── */
    QFrame#drop_zone {{
        background-color: {t.surface};
        border: 2px dashed {t.border};
        border-radius: 10px;
    }}
    QFrame#drop_zone[drag_hover="true"] {{
        border-color: {t.accent};
        background-color: {t.surface_hover};
    }}
    QFrame#drop_zone[compact="true"] {{
        border: none;
        border-bottom: 1px solid {t.border};
        border-radius: 0px;
        background-color: transparent;
    }}

    /* ── File list item ── */
    QWidget#file_item {{
        border-bottom: 1px solid {t.border};
        background-color: transparent;
    }}
    QWidget#file_item:hover {{ background-color: {t.surface_hover}; }}

    /* ── Group boxes (settings dialog) ── */
    QGroupBox {{
        font-weight: 600;
        font-size: 11px;
        color: {t.text_muted};
        background-color: {t.background};
        border: 1.5px solid {t.border};
        border-radius: 8px;
        margin-top: 12px;
        padding: 14px 12px 10px 12px;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 6px;
        background-color: {t.background};
        letter-spacing: 0.8px;
    }}

    /* ── List item checkboxes ── */
    QListWidget::indicator {{
        width: 17px; height: 17px;
        border: 2px solid {t.border};
        border-radius: 4px;
        background: {t.surface};
    }}
    QListWidget::indicator:checked {{ background: {t.accent}; border-color: {t.accent}; }}
    QListWidget::indicator:hover   {{ border-color: {t.accent}; }}
    """
