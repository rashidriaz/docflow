import dataclasses

from docflow.domain.ports.settings_port import ISettingsRepository
from docflow.features.settings.dtos import SettingsDTO

_DEFAULTS: dict = {f.name: f.default for f in dataclasses.fields(SettingsDTO)}


class LoadSettingsUseCase:
    def __init__(self, repository: ISettingsRepository) -> None:
        self._repo = repository

    def execute(self) -> SettingsDTO:
        stored = self._repo.load()
        merged = {**_DEFAULTS, **{k: v for k, v in stored.items() if k in _DEFAULTS}}
        return SettingsDTO(**merged)


class SaveSettingsUseCase:
    def __init__(self, repository: ISettingsRepository) -> None:
        self._repo = repository

    def execute(self, settings: SettingsDTO) -> None:
        self._repo.save(dataclasses.asdict(settings))
