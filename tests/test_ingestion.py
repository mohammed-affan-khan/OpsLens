import io

import pytest
from conftest import archive
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from opslens.config import ROOT
from opslens.documents import load_document, segments
from opslens.repository import analyze_python, read_repo_zip


def test_text_sections_and_hashes():
    a = load_document("manual.md", b"# Retry\nRetry three times.\n# Stop\nStop on invalid input.", "1")
    assert {x.meta["section"] for x in a} == {"Retry", "Stop"}
    assert all(x.meta["version"] == "1" for x in a)
    assert (
        a[0].id
        == load_document("manual.md", b"# Retry\nRetry three times.\n# Stop\nStop on invalid input.", "1")[
            0
        ].id
    )


def test_chunk_coverage():
    text = "0123456789 " * 600
    chunks = list(segments(text, 500, 50))
    assert len(chunks) > 10 and all(len(c) <= 500 for c in chunks)
    assert chunks[-1].endswith(text.strip()[-50:])


def test_docx_headings_and_table():
    doc = Document()
    doc.add_heading("Settings", level=1)
    doc.add_paragraph("Attempts are bounded.")
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "max_attempts=3"
    b = io.BytesIO()
    doc.save(b)
    c = load_document("a.docx", b.getvalue())
    assert c[0].meta["page"] == 0 and "max_attempts=3" in c[0].text


def test_pdf_page_provenance():
    writer = PdfWriter()
    page = writer.add_blank_page(300, 300)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 20 200 Td (Retry limit is three attempts.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    b = io.BytesIO()
    writer.write(b)
    c = load_document("a.pdf", b.getvalue())
    assert c[0].meta["page"] == 1 and "three attempts" in c[0].text


def test_empty_pdf_fails():
    w = PdfWriter()
    w.add_blank_page(100, 100)
    b = io.BytesIO()
    w.write(b)
    with pytest.raises(ValueError, match="OCR"):
        load_document("scan.pdf", b.getvalue())


def test_ast_boundaries_and_references():
    code = "import time\nclass A:\n    def work(self, n=3):\n        return helper(n)\n\ndef helper(n):\n    return n\n"
    r = analyze_python(code, "a.py")
    assert any(s["qualified_name"] == "A.work" and s["start_line"] == 3 for s in r["symbols"])
    assert r["calls"][0]["target"] == "helper"
    assert r["imports"][0]["module"] == "time"


def test_all_source_formats_and_never_execute(settings, tmp_path):
    sentinel = tmp_path / "executed"
    content = f"from pathlib import Path\nPath({str(sentinel)!r}).touch()\ndef run():\n    return 1\n"
    files = {
        "repo/a.py": content,
        **{f"repo/a{x}": "example" for x in (".sql", ".yaml", ".json", ".xml", ".sh")},
    }
    r = read_repo_zip(archive(files), "demo", settings)
    assert len(r["files"]) == 6 and not sentinel.exists()
    assert any(c.meta.get("symbol") == "run" for c in r["chunks"])


def test_public_bonobo_zip(settings):
    p = ROOT / "sample_data/bonobo-public.zip"
    r = read_repo_zip(p.read_bytes(), "bonobo", settings)
    assert len(r["files"]) > 50
    assert any(path.endswith("execution/contexts/node.py") for path in r["files"])
    functions = [s["name"] for a in r["analyses"].values() for s in a["symbols"]]
    assert "run" in functions and len(functions) > 100


def test_version_metadata_update_changes_chunks():
    # Metadata-only version changes must also be published (regression coverage).
    a = load_document("a.md", b"# Limits\nThree attempts.", "1")
    b = load_document("a.md", b"# Limits\nThree attempts.", "2")
    assert a[0].meta["version"] != b[0].meta["version"]
