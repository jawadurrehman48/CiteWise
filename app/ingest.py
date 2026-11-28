"""PDF -> list of chunks. Every chunk keeps its filename and page number (needed for citations)."""
from pathlib import Path

import pdfplumber
from pypdf import PdfReader


def _chunk_text(text: str, size: int, overlap: int) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        piece = text[start : start + size].strip()
        if piece:
            chunks.append(piece)
        start += size - overlap
    return chunks


def _chunk_table_rows(rows: list[str], size: int) -> list[str]:
    if not rows:
        return []

    header = rows[0]
    chunks = []
    current = [header]

    for row in rows[1:]:
        candidate = "\n".join([*current, row])
        if len(candidate) > size and len(current) > 1:
            chunks.append("\n".join(current))
            current = [header]
            candidate = "\n".join([header, row])

        if len(candidate) > size and current == [header]:
            chunks.append(candidate)
            current = [header]
        else:
            current.append(row)

    if len(current) > 1 or not chunks:
        chunks.append("\n".join(current))
    return chunks


def _table_text(table) -> list[str]:
    rows = []
    for row in table.extract():
        cells = [
            " ".join(cell.split())
            for cell in row
            if cell is not None
        ]
        if any(cells):
            rows.append(" | ".join(cells))
    return rows


def _overlaps_table(char: dict, bbox: tuple[float, float, float, float]) -> bool:
    x0, top, x1, bottom = bbox
    return not (
        char["x1"] <= x0
        or char["x0"] >= x1
        or char["bottom"] <= top
        or char["top"] >= bottom
    )


def _extract_pdfplumber_page(page, size: int, overlap: int) -> list[str]:
    page = page.dedupe_chars(tolerance=1)
    tables = page.find_tables()
    table_chunks = []

    for table in tables:
        table_chunks.extend(_chunk_table_rows(_table_text(table), size))

    table_bboxes = [table.bbox for table in tables]
    text_page = page.filter(
        lambda obj: obj.get("object_type") != "char"
        or not any(_overlaps_table(obj, bbox) for bbox in table_bboxes)
    )
    text = " ".join((text_page.extract_text() or "").split())
    return _chunk_text(text, size, overlap) + table_chunks


def _extract_pypdf_page(page, size: int, overlap: int) -> list[str]:
    text = " ".join((page.extract_text() or "").split())
    return _chunk_text(text, size, overlap)


def _append_page_chunks(
    chunks: list[dict], page_chunks: list[str], source: str, page_no: int
) -> None:
    for text in page_chunks:
        chunks.append({"text": text, "source": source, "page": page_no})


def load_chunks(path, size: int = 800, overlap: int = 150) -> list[dict]:
    path = Path(path)
    reader = PdfReader(str(path))
    chunks: list[dict] = []
    empty_pages = 0

    def add_fallback_page(page_no: int, page, error: Exception) -> None:
        nonlocal empty_pages
        print(
            f"[ingest] WARNING: pdfplumber failed on page {page_no} of "
            f"{path.name}; falling back to pypdf ({error})"
        )
        page_chunks = _extract_pypdf_page(page, size, overlap)
        if page_chunks:
            _append_page_chunks(chunks, page_chunks, path.name, page_no)
        else:
            empty_pages += 1

    pdf = None
    try:
        pdf = pdfplumber.open(str(path))
        pdf_pages = pdf.pages
    except Exception as error:
        if pdf is not None:
            pdf.close()
        for page_no, page in enumerate(reader.pages, start=1):
            add_fallback_page(page_no, page, error)
    else:
        with pdf:
            for page_no, fallback_page in enumerate(reader.pages, start=1):
                try:
                    if page_no > len(pdf_pages):
                        raise ValueError("pdfplumber did not find this page")
                    page_chunks = _extract_pdfplumber_page(
                        pdf_pages[page_no - 1], size, overlap
                    )
                except Exception as error:
                    add_fallback_page(page_no, fallback_page, error)
                    continue

                if page_chunks:
                    _append_page_chunks(chunks, page_chunks, path.name, page_no)
                else:
                    empty_pages += 1

    if not chunks:
        raise ValueError(
            f"No text found in {path.name}. It may be a scanned PDF (needs OCR)."
        )
    if empty_pages:
        print(f"[ingest] {path.name}: skipped {empty_pages} page(s) with no extractable text")
    return chunks
