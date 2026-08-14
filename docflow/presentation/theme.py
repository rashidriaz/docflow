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


DARK = ColorTokens(
    background="#141414",
    surface="#1E1E1E",
    surface_hover="#262626",
    border="#2E2E2E",
    accent="#5B8BFF",
    accent_hover="#7AA3FF",
    text_primary="#F0F0F0",
    text_muted="#767676",
    success="#4CAF50",
    error="#F44336",
    warning="#FF9800",
)

LIGHT = ColorTokens(
    background="#F5F5F5",
    surface="#FFFFFF",
    surface_hover="#F0F0F0",
    border="#E0E0E0",
    accent="#3B6EFF",
    accent_hover="#2B5EEF",
    text_primary="#111111",
    text_muted="#767676",
    success="#388E3C",
    error="#D32F2F",
    warning="#F57C00",
)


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
        min-height: 28px;
    }}
    QPushButton:hover   {{ background-color: {t.surface_hover}; border-color: {t.accent}; }}
    QPushButton:pressed {{ background-color: {t.border}; }}
    QPushButton:disabled {{ color: {t.text_muted}; border-color: {t.border}; }}

    QPushButton#accent {{
        background-color: {t.accent};
        border: none;
        color: #FFFFFF;
        font-weight: 600;
        min-height: 38px;
        min-width: 150px;
        font-size: 14px;
        border-radius: 8px;
    }}
    QPushButton#accent:hover    {{ background-color: {t.accent_hover}; }}
    QPushButton#accent:pressed  {{ background-color: {t.accent}; }}
    QPushButton#accent:disabled {{ background-color: {t.border}; color: {t.text_muted}; }}

    QPushButton#ghost {{
        background-color: transparent;
        border: none;
        color: {t.text_muted};
        padding: 4px 8px;
        min-height: 24px;
        min-width: 0px;
    }}
    QPushButton#ghost:hover {{ color: {t.text_primary}; background-color: {t.surface}; border-radius: 4px; }}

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
        border: 1px solid {t.border};
        border-radius: 6px;
        padding: 6px 10px;
        color: {t.text_primary};
        min-height: 28px;
        selection-background-color: {t.accent};
    }}
    QLineEdit:focus {{ border-color: {t.accent}; }}

    /* ── Scroll ── */
    QScrollArea {{
        background-color: {t.surface};
        border: 1px solid {t.border};
        border-radius: 8px;
    }}
    QScrollArea > QWidget > QWidget {{ background-color: {t.surface}; }}

    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {t.border};
        border-radius: 3px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {t.text_muted}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}

    /* ── Checkboxes ── */
    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{
        width: 16px; height: 16px;
        border: 2px solid {t.border};
        border-radius: 4px;
        background: {t.surface};
    }}
    QCheckBox::indicator:checked  {{ background: {t.accent}; border-color: {t.accent}; }}
    QCheckBox::indicator:hover    {{ border-color: {t.accent}; }}

    /* ── Radio ── */
    QRadioButton {{ spacing: 8px; }}
    QRadioButton::indicator {{
        width: 15px; height: 15px;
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
    }}

    /* ── Progress ── */
    QProgressBar {{
        background: {t.border};
        border: none;
        border-radius: 3px;
        max-height: 6px;
        font-size: 0px;
    }}
    QProgressBar::chunk {{ background: {t.accent}; border-radius: 3px; }}

    /* ── Semantic labels ── */
    QLabel#muted   {{ color: {t.text_muted}; }}
    QLabel#title   {{ font-size: 17px; font-weight: 700; color: {t.text_primary}; }}
    QLabel#section {{
        font-size: 11px; font-weight: 600;
        color: {t.text_muted}; letter-spacing: 1px;
    }}
    QLabel#success {{ color: {t.success}; font-weight: 600; }}
    QLabel#error   {{ color: {t.error};   font-weight: 600; }}

    /* ── Structural frames ── */
    QFrame#separator {{
        background-color: {t.border};
        max-height: 1px; min-height: 1px;
    }}
    QFrame#header {{
        background-color: {t.surface};
        border-bottom: 1px solid {t.border};
    }}
    QFrame#output_bar {{
        background-color: {t.surface};
        border-top: 1px solid {t.border};
    }}
    QFrame#action_bar {{
        background-color: {t.background};
        border-top: 1px solid {t.border};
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

    /* ── File list item ── */
    QWidget#file_item {{
        border-bottom: 1px solid {t.border};
        background-color: transparent;
    }}
    QWidget#file_item:hover {{ background-color: {t.surface_hover}; }}

    /* ── Group boxes (settings dialog) ── */
    QGroupBox {{
        font-weight: 600; font-size: 11px;
        color: {t.text_muted};
        border: 1px solid {t.border};
        border-radius: 8px;
        margin-top: 10px;
        padding: 12px 12px 8px 12px;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 6px;
        background-color: {t.background};
        letter-spacing: 0.8px;
    }}
    """
