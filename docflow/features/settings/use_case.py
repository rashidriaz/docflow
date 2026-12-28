import dataclasses
from typing import Callable, Optional

from docflow.domain.ports.settings_port import ISettingsRepository
from docflow.features.settings.dtos import SettingsDTO

_DEFAULTS: dict = {f.name: f.default for f in dataclasses.fields(SettingsDTO)}


class LoadSettingsUseCase:
    def __init__(
        self,
        repository: ISettingsRepository,
        detect_system_theme: Optional[Callable[[], str]] = None,
    ) -> None:
        self._repo = repository
        self._detect_system_theme = detect_system_theme

    def execute(self) -> SettingsDTO:
        stored = self._repo.load()
        merged = {**_DEFAULTS, **{k: v for k, v in stored.items() if k in _DEFAULTS}}
        # Only on first run (theme never saved) does the OS theme win over the
        # hardcoded default -- once the user picks one, it's saved and this
        # branch never runs again for them.
        if "theme" not in stored and self._detect_system_theme is not None:
            merged["theme"] = self._detect_system_theme()
        return SettingsDTO(**merged)


class SaveSettingsUseCase:
    def __init__(self, repository: ISettingsRepository) -> None:
        self._repo = repository

    def execute(self, settings: SettingsDTO) -> None:
        self._repo.save(dataclasses.asdict(settings))
