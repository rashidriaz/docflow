from typing import Callable

from docflow.domain.ports.llm_port import ILLMProvider
from docflow.features.llm.dtos import LLMConfigDTO


class ConfigureLLMUseCase:
    """Returns the right ILLMProvider based on LLMConfigDTO.

    OllamaProviderFactory: (endpoint, model) -> ILLMProvider
    Kept as a factory so the use case never imports infrastructure.
    """

    def __init__(
        self,
        null_provider: ILLMProvider,
        ollama_provider_factory: Callable[[str, str], ILLMProvider],
    ) -> None:
        self._null = null_provider
        self._ollama_factory = ollama_provider_factory

    def execute(self, config: LLMConfigDTO) -> ILLMProvider:
        if config.mode == "ollama":
            return self._ollama_factory(config.endpoint, config.model)
        return self._null
