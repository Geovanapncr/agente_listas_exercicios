from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".pptx", ".docx", ".txt", ".md"}


@dataclass
class Chunk:
    id: str          # identificador curto usado nos prompts, ex.: "C12"
    text: str
    source: str      # nome do arquivo
    location: str    # "página 3", "slide 5", "trecho 2"...

    @property
    def citation(self) -> str:
        return f"{self.source}, {self.location}"


# ---------------------------------------------------------------- leitores
def _read_pdf(path: Path) -> list[tuple[str, str]]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    return [(f"página {i}", page.extract_text() or "") for i, page in enumerate(reader.pages, 1)]


def _read_pptx(path: Path) -> list[tuple[str, str]]:
    from pptx import Presentation

    units = []
    for i, slide in enumerate(Presentation(str(path)).slides, 1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text_frame.text.strip():
                texts.append(shape.text_frame.text)
            if getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    texts.append(" | ".join(cell.text for cell in row.cells))
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                texts.append(f"[notas do professor] {notes}")
        units.append((f"slide {i}", "\n".join(texts)))
    return units


def _read_docx(path: Path) -> list[tuple[str, str]]:
    from docx import Document

    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return [("documento", "\n".join(parts))]


def _read_text(path: Path) -> list[tuple[str, str]]:
    return [("documento", path.read_text(encoding="utf-8", errors="ignore"))]


def _read_markdown(path: Path) -> list[tuple[str, str]]:
    """Divide o Markdown pelos títulos (#, ##), usando o título como localização."""
    units, title, buffer = [], "início", []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if re.match(r"^#{1,3} ", line):
            if "".join(buffer).strip():
                units.append((f"seção \"{title}\"", "\n".join(buffer)))
            title, buffer = line.lstrip("#").strip(), [line]
        else:
            buffer.append(line)
    if "".join(buffer).strip():
        units.append((f"seção \"{title}\"", "\n".join(buffer)))
    return units


READERS = {
    ".pdf": _read_pdf,
    ".pptx": _read_pptx,
    ".docx": _read_docx,
    ".txt": _read_text,
    ".md": _read_markdown,
}


# ---------------------------------------------------------------- chunking
def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Divide o texto em pedaços de até `size` caracteres, cortando de preferência
    em quebras de linha ou espaços, com `overlap` caracteres de sobreposição."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = text.rfind("\n", start + size // 2, end)
            if cut == -1:
                cut = text.rfind(" ", start + size // 2, end)
            if cut != -1:
                end = cut
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def load_documents(paths: list[str | Path], chunk_size: int = 1200, chunk_overlap: int = 200) -> list[Chunk]:
    chunks: list[Chunk] = []
    for raw_path in paths:
        path = Path(raw_path)
        ext = path.suffix.lower()
        if ext not in READERS:
            raise ValueError(f"Formato não suportado: {path.name} (use {', '.join(sorted(SUPPORTED_EXTENSIONS))})")

        for location, text in READERS[ext](path):
            pieces = split_text(text, chunk_size, chunk_overlap)
            for k, piece in enumerate(pieces, 1):
                loc = location if len(pieces) == 1 else f"{location} (parte {k})"
                chunks.append(Chunk(id=f"C{len(chunks) + 1}", text=piece, source=path.name, location=loc))
    return chunks
