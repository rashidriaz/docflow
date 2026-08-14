from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class WelcomeDialog(QDialog):
    """First-run dialog: prompts the user to pick a default output folder."""

    output_dir_chosen = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Welcome to DocFlow")
        self.setFixedSize(420, 260)
        self.setWindowFlags(
            Qt.WindowType.Dialog | Qt.WindowType.WindowTitleHint
        )
        self._chosen: str = ""
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 28)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        icon = QLabel("📄")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size: 36px; background: transparent;")

        title = QLabel("Welcome to DocFlow")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        desc = QLabel(
            "Convert PDFs and Office documents to Markdown — "
            "entirely offline.\n\n"
            "First, choose a default folder for converted files."
        )
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet("font-size: 13px; line-height: 1.5; background: transparent;")

        self._choose_btn = QPushButton("Set Output Folder")
        self._choose_btn.setObjectName("accent")
        self._choose_btn.clicked.connect(self._on_choose)

        layout.addWidget(icon)
        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addStretch()
        layout.addWidget(self._choose_btn)

    def _on_choose(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose Default Output Folder")
        if path:
            self._chosen = path
            self.output_dir_chosen.emit(path)
            self.accept()

    @property
    def chosen_path(self) -> str:
        return self._chosen
