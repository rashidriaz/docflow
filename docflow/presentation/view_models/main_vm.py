from dataclasses import dataclass, field

from docflow.features.settings.dtos import SettingsDTO
from docflow.presentation.view_models.file_vm import FileViewModel


@dataclass
class MainViewModel:
    settings: SettingsDTO = field(default_factory=SettingsDTO)
    folder_path: str = ""
    files: list[FileViewModel] = field(default_factory=list)
    is_converting: bool = False
    completed: int = 0
    total: int = 0
    filter_text: str = ""

    @property
    def selected_files(self) -> list[FileViewModel]:
        return [f for f in self.visible_files if f.selected]

    @property
    def visible_files(self) -> list[FileViewModel]:
        if not self.filter_text:
            return self.files
        q = self.filter_text.lower()
        return [f for f in self.files if q in f.name.lower()]

    @property
    def progress_pct(self) -> int:
        return 0 if self.total == 0 else int(self.completed / self.total * 100)

    @property
    def has_output_dir(self) -> bool:
        return bool(self.settings.output_dir)
