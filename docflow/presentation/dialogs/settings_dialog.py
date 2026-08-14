from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from docflow.features.settings.dtos import SettingsDTO


class SettingsDialog(QDialog):
    """Modal settings editor. Call exec(); read result_settings on Accepted."""

    def __init__(self, current: SettingsDTO, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setFixedWidth(480)
        self.setWindowFlags(
            Qt.WindowType.Dialog | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowCloseButtonHint
        )
        self._initial = current
        self.result_settings: SettingsDTO | None = None
        self._setup_ui(current)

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

    # ── Section builders ──────────────────────────────────────────────────────

    def _build_conversion_group(self, s: SettingsDTO) -> QGroupBox:
        group = QGroupBox("CONVERSION")
        layout = QVBoxLayout(group)
        layout.setSpacing(10)

        row = QHBoxLayout()
        row.setSpacing(12)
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
        self._thread_slider.valueChanged.connect(
            lambda v: self._thread_val.setText(str(v))
        )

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

        self._ocr_check = QCheckBox("Enable image OCR (Tesseract — bundled)")
        self._ocr_check.setChecked(s.ocr_enabled)
        layout.addWidget(self._ocr_check)

        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel("Language"))
        self._ocr_lang = QLineEdit(s.ocr_language)
        self._ocr_lang.setPlaceholderText("eng")
        self._ocr_lang.setFixedWidth(90)
        lang_row.addWidget(self._ocr_lang)
        lang_row.addStretch()
        layout.addLayout(lang_row)

        hint = QLabel("e.g. eng, fra, deu. Combine: eng+fra")
        hint.setObjectName("muted")
        hint.setStyleSheet("font-size: 11px; background: transparent;")
        layout.addWidget(hint)

        return group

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

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _refresh_llm_fields(self) -> None:
        self._llm_fields.setVisible(self._radio_ollama.isChecked())
        self.adjustSize()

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
            ocr_language=self._ocr_lang.text().strip() or "eng",
        )
        self.accept()
