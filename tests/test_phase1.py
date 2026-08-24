"""Phase 1 smoke test — no GUI, no markItDown required.

Run: python tests/test_phase1.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from docflow.features.settings.dtos import SettingsDTO
from docflow.features.settings.use_case import LoadSettingsUseCase, SaveSettingsUseCase
from docflow.features.file_browser.use_case import ScanFolderUseCase
from docflow.features.llm.dtos import LLMConfigDTO
from docflow.features.llm.use_case import ConfigureLLMUseCase
from docflow.features.conversion.dtos import ConversionRequestDTO
from docflow.features.conversion.use_case import ConvertDocumentsUseCase
from docflow.infrastructure.null_llm_adapter import NullLLMAdapter
from docflow.infrastructure.json_settings_adapter import JsonSettingsAdapter


# ── settings ────────────────────────────────────────────────────────────────

class _MemRepo:
    def __init__(self): self._store: dict = {}
    def load(self) -> dict: return self._store.copy()
    def save(self, data: dict) -> None: self._store.update(data)

def test_settings_round_trip():
    repo = _MemRepo()
    load = LoadSettingsUseCase(repo)
    save = SaveSettingsUseCase(repo)

    defaults = load.execute()
    assert defaults.threads == 4
    assert defaults.theme == "dark"

    defaults.threads = 8
    defaults.theme = "light"
    save.execute(defaults)

    loaded = load.execute()
    assert loaded.threads == 8
    assert loaded.theme == "light"
    print("PASS settings round-trip")


# ── file browser ─────────────────────────────────────────────────────────────

def test_scan_folder():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "report.pdf").write_bytes(b"%PDF test")
        (p / "notes.docx").write_bytes(b"docx")
        (p / "ignore.xyz").write_bytes(b"nope")

        result = ScanFolderUseCase().execute(tmp)
        assert result.total_count == 2
        names = {f.name for f in result.files}
        assert "report.pdf" in names
        assert "notes.docx" in names
        assert "ignore.xyz" not in names
    print("PASS folder scan")


# ── llm ──────────────────────────────────────────────────────────────────────

def test_llm_null():
    null = NullLLMAdapter()
    use_case = ConfigureLLMUseCase(
        null_provider=null,
        ollama_provider_factory=lambda e, m: None,
    )
    provider = use_case.execute(LLMConfigDTO(mode="off", endpoint="", model=""))
    assert not provider.is_available()
    assert provider.get_openai_compatible_client() is None
    print("PASS LLM null provider")


# ── conversion (stub converter) ───────────────────────────────────────────────

class _StubConverter:
    def convert(self, source_path: Path, output_path: Path, on_progress=None) -> Path:
        output_path.write_text(f"# {source_path.name}", encoding="utf-8")
        return output_path

def test_conversion_use_case():
    with tempfile.TemporaryDirectory() as src_dir, \
         tempfile.TemporaryDirectory() as out_dir:

        src = Path(src_dir)
        (src / "doc1.pdf").write_bytes(b"pdf")
        (src / "doc2.docx").write_bytes(b"docx")

        use_case = ConvertDocumentsUseCase(_StubConverter())
        request = ConversionRequestDTO(
            source_paths=[str(src / "doc1.pdf"), str(src / "doc2.docx")],
            output_dir=out_dir,
            threads=2,
        )

        progress_calls = []
        results = use_case.execute(
            request,
            on_progress=lambda p: progress_calls.append(p),
        )

        assert len(results) == 2
        assert all(r.success for r in results)
        assert len(progress_calls) == 2
        assert (Path(out_dir) / "doc1.pdf.md").exists()
        assert (Path(out_dir) / "doc2.docx.md").exists()
    print("PASS conversion use case (stub)")


# ── json settings adapter ─────────────────────────────────────────────────────

def test_json_settings_adapter():
    with tempfile.TemporaryDirectory() as tmp:
        import os
        os.environ["LOCALAPPDATA"] = tmp
        adapter = JsonSettingsAdapter()
        assert adapter.load() == {}
        adapter.save({"threads": 8, "theme": "light"})
        loaded = adapter.load()
        assert loaded["threads"] == 8
        assert loaded["theme"] == "light"
    print("PASS json settings adapter")


if __name__ == "__main__":
    test_settings_round_trip()
    test_scan_folder()
    test_llm_null()
    test_conversion_use_case()
    test_json_settings_adapter()
    print("\nAll Phase 1 tests passed.")
