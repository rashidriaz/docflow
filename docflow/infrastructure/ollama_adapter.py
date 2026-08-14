from typing import Any


class OllamaAdapter:
    """ILLMProvider backed by a local Ollama instance — no external calls."""

    def __init__(self, endpoint: str, model: str) -> None:
        self._endpoint = endpoint
        self._model = model
        self._client: Any = None

    def is_available(self) -> bool:
        try:
            import openai  # noqa: F401
            return True
        except ImportError:
            return False

    def get_openai_compatible_client(self) -> Any | None:
        if not self.is_available():
            return None
        if self._client is None:
            import openai
            self._client = openai.OpenAI(
                base_url=self._endpoint,
                api_key="ollama",
            )
        return self._client

    def get_model_name(self) -> str:
        return self._model
