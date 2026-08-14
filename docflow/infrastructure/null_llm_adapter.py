from typing import Any


class NullLLMAdapter:
    """ILLMProvider that disables image descriptions."""

    def is_available(self) -> bool:
        return False

    def get_openai_compatible_client(self) -> Any | None:
        return None

    def get_model_name(self) -> str:
        return ""
