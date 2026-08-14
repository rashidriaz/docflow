from dataclasses import dataclass


@dataclass
class SettingsDTO:
    output_dir: str = ""
    threads: int = 4
    image_mode: str = "off"          # "off" | "ollama"
    ollama_endpoint: str = "http://localhost:11434/v1"
    ollama_model: str = "llava"
    enable_plugins: bool = False
    remember_folder: bool = True
    last_folder: str = ""
    theme: str = "dark"
    ocr_enabled: bool = True
    ocr_language: str = "eng"
    window_geometry: str = ""
