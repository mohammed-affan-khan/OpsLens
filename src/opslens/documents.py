"""Bounded local parsing. PDFs need a text layer; OCR is deliberately optional."""

import re
import zipfile
from io import BytesIO
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from .types import digest, make_chunk


def segments(text: str, size=1800, overlap=220):
    text = text.replace("\x00", "").strip()
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            split = text.rfind("\n", start + size // 2, end)
            if split > start:
                end = split
        yield text[start:end]
        if end == len(text):
            break
        start = max(start + 1, end - overlap)


def section_chunks(text: str, meta: dict):
    heading, buf, output = "Overview", [], []

    def flush():
        if "\n".join(buf).strip():
            for part in segments("\n".join(buf)):
                output.append(make_chunk(part, {**meta, "section": heading}, len(output)))

    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.+)", line)
        if m:
            flush()
            heading, buf = m.group(1).strip(), [line]
        else:
            buf.append(line)
    flush()
    return output


def load_document(name: str, data: bytes, version="", source_url="", limit_mb=50):
    if len(data) > limit_mb * 1024**2:
        raise ValueError("Document exceeds the upload limit.")
    name = Path(name.replace("\\", "/")).name
    suffix = Path(name).suffix.lower()
    meta = {
        "kind": "document",
        "name": name,
        "document_id": digest(source_url or name)[:20],
        "source_url": source_url,
        "version": version,
        "source_hash": digest(data),
    }
    pages = []
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise ValueError("Encrypted PDF: provide an authorized decrypted copy.")
        if len(reader.pages) > 1000:
            raise ValueError("PDF exceeds 1,000-page limit. Split it into smaller documents.")
        pages = [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
    elif suffix == ".docx":
        with zipfile.ZipFile(BytesIO(data)) as z:
            if sum(x.file_size for x in z.infolist()) > 80 * 1024**2:
                raise ValueError("DOCX expanded size limit exceeded.")
        doc = Document(BytesIO(data))
        lines = []
        for p in doc.paragraphs:
            style = p.style.name if p.style else ""
            lines.append(("## " if style.startswith("Heading") else "") + p.text)
        for table in doc.tables:
            lines.extend(" | ".join(c.text for c in row.cells) for row in table.rows)
        pages = [(0, "\n".join(lines))]
    elif suffix in {".md", ".txt"}:
        pages = [(0, data.decode("utf-8-sig"))]
    else:
        raise ValueError("Supported documents: PDF, DOCX, MD and UTF-8 TXT.")
    if sum(len(t) for _, t in pages) > 5_000_000:
        raise ValueError("Extracted text exceeds 5 MB. Split the document.")
    chunks = [c for page, text in pages for c in section_chunks(text, {**meta, "page": page})]
    if not chunks:
        raise ValueError("No text extracted. Scanned PDFs require OCR before upload.")
    return chunks
