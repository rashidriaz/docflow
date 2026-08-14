import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QRadioButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from docflow.features.settings.dtos import SettingsDTO
from docflow.presentation.theme import apply_titlebar_theme

_LANG_LABELS: dict[str, str] = {
    "eng": "English",
    "fra": "French",
    "deu": "German",
    "spa": "Spanish",
    "ita": "Italian",
    "por": "Portuguese",
    "rus": "Russian",
    "chi_sim": "Chinese (Simplified)",
    "chi_tra": "Chinese (Traditional)",
    "jpn": "Japanese",
    "kor": "Korean",
    "ara": "Arabic",
    "hin": "Hindi",
    "tur": "Turkish",
    "pol": "Polish",
    "nld": "Dutch",
    "osd": "Orientation & Script",
}


def _tessdata_dir() -> Path | None:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "tesseract" / "tessdata"
    candidates = [
        Path("vendor/tesseract/tessdata"),
        Path("C:/Program Files/Tesseract-OCR/tessdata"),
    ]
    return next((p for p in candidates if p.is_dir()), None)


def _available_languages() -> list[str]:
    d = _tessdata_dir()
    if not d:
        return ["eng"]
    langs = sorted(
        p.stem for p in d.glob("*.traineddata") if p.stem != "osd"
    )
    return langs or ["eng"]


class SettingsDialog(QDialog):
    def __init__(self, current: SettingsDTO, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setFixedWidth(480)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self._initial = current
        self.result_settings: SettingsDTO | None = None
        self._setup_ui(current)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        dark = self._initial.theme == "dark"
        apply_titlebar_theme(int(self.winId()), dark)

    def _setup_ui(self, s: SettingsDTO) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        layout.addWidget(self._build_conversion_group(s))
        layout.addWidget(self._build_ocr_group(s))
        layout.addWidget(self._build_llm_group(s))
        layout.addWidget(self._build_prefs_group(s))
        layout.addSpacing(8)
        layout.addLayout(self._build_buttons())

    def _build_conversion_group(self, s: SettingsDTO) -> QGroupBox:
        group = QGroupBox("CONVERSION")
        layout = QVBoxLayout(group)
        layout.setSpacing(10)

        row = QHBoxLayout()
        thread_lbl = QLabel("Parallel threads")
        row.addWidget(thread_lbl)
        row.addStretch()

        self._thread_val = QLabel(str(s.threads))
        self._thread_val.setFixedWidth(24)
        self._thread_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self._thread_slider = QSlider(Qt.Orientation.Horizontal)
        self._thread_slider.setRange(1, 16)
        self._thread_slider.setValue(s.threads)
        self._thread_slider.setFixedWidth(160)
        self._thread_slider.valueChanged.connect(lambda v: self._thread_val.setText(str(v)))

        row.addWidget(self._thread_slider)
        row.addWidget(self._thread_val)
        layout.addLayout(row)

        hint = QLabel("Higher values speed up batch conversions.")
        hint.setObjectName("muted")
        hint.setStyleSheet("font-size: 11px; background: transparent;")
        layout.addWidget(hint)

        self._plugins_check = QCheckBox("Enable markItDown plugins")
        self._plugins_check.setChecked(s.enable_plugins)
        layout.addWidget(self._plugins_check)

        return group

    def _build_ocr_group(self, s: SettingsDTO) -> QGroupBox:
        group = QGroupBox("OCR")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        self._ocr_check = QCheckBox("Enable image OCR  (Tesseract — bundled)")
        self._ocr_check.setChecked(s.ocr_enabled)
        self._ocr_check.toggled.connect(self._refresh_ocr_fields)
        layout.addWidget(self._ocr_check)

        self._ocr_fields = QWidget()
        fields_layout = QVBoxLayout(self._ocr_fields)
        fields_layout.setContentsMargins(0, 4, 0, 0)
        fields_layout.setSpacing(6)

        fields_layout.addWidget(QLabel("Languages"))

        self._lang_list = QListWidget()
        self._lang_list.setFixedHeight(100)
        self._lang_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)

        selected = set(s.ocr_language.split("+")) if s.ocr_language else {"eng"}
        for code in _available_languages():
            label = _LANG_LABELS.get(code, code)
            item = QListWidgetItem(f"{label}  ({code})")
            item.setData(Qt.ItemDataRole.UserRole, code)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if code in selected else Qt.CheckState.Unchecked
            )
            self._lang_list.addItem(item)

        fields_layout.addWidget(self._lang_list)

        hint = QLabel("Add more languages by placing .traineddata files in the tessdata folder.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        hint.setStyleSheet("font-size: 11px; background: transparent;")
        fields_layout.addWidget(hint)

        layout.addWidget(self._ocr_fields)
        self._refresh_ocr_fields()

        return group

    def _refresh_ocr_fields(self) -> None:
        self._ocr_fields.setVisible(self._ocr_check.isChecked())
        self.adjustSize()

    def _build_llm_group(self, s: SettingsDTO) -> QGroupBox:
        group = QGroupBox("IMAGE DESCRIPTIONS")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        self._radio_off = QRadioButton("Off  (skip images)")
        self._radio_ollama = QRadioButton("Local Ollama  (runs entirely on this machine)")

        if s.image_mode == "ollama":
            self._radio_ollama.setChecked(True)
        else:
            self._radio_off.setChecked(True)

        self._radio_off.toggled.connect(self._refresh_llm_fields)

        layout.addWidget(self._radio_off)
        layout.addWidget(self._radio_ollama)

        self._llm_fields = QWidget()
        fields_layout = QVBoxLayout(self._llm_fields)
        fields_layout.setContentsMargins(20, 4, 0, 0)
        fields_layout.setSpacing(6)

        ep_row = QHBoxLayout()
        ep_row.addWidget(QLabel("Endpoint"))
        self._endpoint_input = QLineEdit(s.ollama_endpoint)
        self._endpoint_input.setPlaceholderText("http://localhost:11434/v1")
        ep_row.addWidget(self._endpoint_input)

        model_row = QHBoxLayout()
        model_row.addWidget(QLabel("Model   "))
        self._model_input = QLineEdit(s.ollama_model)
        self._model_input.setPlaceholderText("llava")
        model_row.addWidget(self._model_input)

        fields_layout.addLayout(ep_row)
        fields_layout.addLayout(model_row)

        layout.addWidget(self._llm_fields)
        self._refresh_llm_fields()
        return group

    def _build_prefs_group(self, s: SettingsDTO) -> QGroupBox:
        group = QGroupBox("PREFERENCES")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)

        self._remember_check = QCheckBox("Remember last used folder")
        self._remember_check.setChecked(s.remember_folder)
        layout.addWidget(self._remember_check)

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Theme"))
        theme_row.addStretch()
        self._theme_dark = QRadioButton("Dark")
        self._theme_light = QRadioButton("Light")
        (self._theme_dark if s.theme == "dark" else self._theme_light).setChecked(True)
        theme_row.addWidget(self._theme_dark)
        theme_row.addWidget(self._theme_light)
        layout.addLayout(theme_row)

        return group

    def _build_buttons(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(10)

        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)

        save = QPushButton("Save")
        save.setObjectName("accent")
        save.setMinimumWidth(100)
        save.setMinimumHeight(34)
        save.clicked.connect(self._on_save)

        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(save)
        return row

    def _refresh_llm_fields(self) -> None:
        self._llm_fields.setVisible(self._radio_ollama.isChecked())
        self.adjustSize()

    def _selected_languages(self) -> str:
        codes = [
            self._lang_list.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self._lang_list.count())
            if self._lang_list.item(i).checkState() == Qt.CheckState.Checked
        ]
        return "+".join(codes) if codes else "eng"

    def _on_save(self) -> None:
        self.result_settings = SettingsDTO(
            output_dir=self._initial.output_dir,
            threads=self._thread_slider.value(),
            image_mode="ollama" if self._radio_ollama.isChecked() else "off",
            ollama_endpoint=self._endpoint_input.text().strip(),
            ollama_model=self._model_input.text().strip(),
            enable_plugins=self._plugins_check.isChecked(),
            remember_folder=self._remember_check.isChecked(),
            last_folder=self._initial.last_folder,
            theme="dark" if self._theme_dark.isChecked() else "light",
            ocr_enabled=self._ocr_check.isChecked(),
            ocr_language=self._selected_languages(),
            window_geometry=self._initial.window_geometry,
        )
        self.accept()
