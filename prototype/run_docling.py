"""Convert sample_invoice.pdf with docling and dump markdown + JSON so we can inspect
table fidelity and structure preservation vs. docflow's current markdown output."""
from pathlib import Path

from docling.document_converter import DocumentConverter

SRC = Path(__file__).parent / "sample_invoice.pdf"

converter = DocumentConverter()
result = converter.convert(str(SRC))
doc = result.document

md_out = Path(__file__).parent / "docling_output.md"
json_out = Path(__file__).parent / "docling_output.json"

md_out.write_text(doc.export_to_markdown(), encoding="utf-8")
json_out.write_text(doc.model_dump_json(indent=2), encoding="utf-8")

print("--- MARKDOWN ---")
print(doc.export_to_markdown())
print(f"\nwrote {md_out} and {json_out}")
