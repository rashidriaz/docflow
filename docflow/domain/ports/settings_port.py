from typing import Protocol, runtime_checkable


@runtime_checkable
class ISettingsRepository(Protocol):
    def load(self) -> dict: ...
    def save(self, data: dict) -> None: ...
