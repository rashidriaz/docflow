from dataclasses import dataclass


@dataclass
class LLMConfigDTO:
    mode: str           # "off" | "ollama"
    endpoint: str
    model: str
