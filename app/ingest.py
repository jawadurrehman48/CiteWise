"""PDF -> list of chunks. Every chunk keeps its filename and page number (needed for citations)."""
from pathlib import Path

from pypdf import PdfReader


def load_chunks(path, size: int = 800, overlap: int = 150) -> list[dict]:
    path = Path(path)
    chunks: list[dict] = []
    empty_pages = 0

    for page_no, page in enumerate(PdfReader(str(path)).pages, start=1):
        text = " ".join((page.extract_text() or "").split())  # collapse messy whitespace/newlines
        if not text:
            empty_pages += 1  # probably a scanned page (would need OCR)
            continue

        start = 0
        while start < len(text):
            piece = text[start : start + size].strip()
            if piece:
                chunks.append({"text": piece, "source": path.name, "page": page_no})
            start += size - overlap

    if not chunks:
        raise ValueError(
            f"No text found in {path.name}. It may be a scanned PDF (needs OCR)."
        )
    if empty_pages:
        print(f"[ingest] {path.name}: skipped {empty_pages} page(s) with no extractable text")
    return chunks
