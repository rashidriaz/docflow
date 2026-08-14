import json
import os
import tempfile
from pathlib import Path


class JsonSettingsAdapter:
    """ISettingsRepository that persists to %LOCALAPPDATA%/DocFlow/config.json."""

    def __init__(self) -> None:
        base = Path(os.environ.get("LOCALAPPDATA", "~")).expanduser()
        self._config_dir = base / "DocFlow"
        self._config_path = self._config_dir / "config.json"

    def load(self) -> dict:
        if not self._config_path.exists():
            return {}
        try:
            return json.loads(self._config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def save(self, data: dict) -> None:
        self._config_dir.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self._config_dir, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            Path(tmp).replace(self._config_path)
        except Exception:
            Path(tmp).unlink(missing_ok=True)
            raise
