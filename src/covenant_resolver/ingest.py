from __future__ import annotations

from .schemas import Chunk, Document


def _sentence_bounds(text: str) -> list[tuple[int, int]]:
    bounds: list[tuple[int, int]] = []
    start = 0
    for index, char in enumerate(text):
        if char != ".":
            continue
        previous = text[index - 1] if index > 0 else ""
        following = text[index + 1] if index + 1 < len(text) else ""
        if previous.isdigit() and following.isdigit():
            continue
        bounds.append((start, index + 1))
        start = index + 1
        while start < len(text) and text[start] == " ":
            start += 1
    if start < len(text):
        bounds.append((start, len(text)))
    return bounds


def chunk_document(document: Document) -> list[Chunk]:
    """Split a document into sentence chunks while preserving offsets.

    Offsets survive ingest so every later citation can point at the exact
    span that supports a numeric claim. Decimal points inside ratio
    values and section numbers never split a chunk.
    """
    chunks: list[Chunk] = []
    for position, (start, end) in enumerate(_sentence_bounds(document.text)):
        text = document.text[start:end].strip()
        if not text:
            continue
        real_start = document.text.find(text, start)
        chunks.append(Chunk(
            chunk_id=f"{document.source_id}_chunk_{position}",
            source_id=document.source_id,
            borrower_id=document.borrower_id,
            source_type=document.source_type,
            text=text,
            span_start=real_start,
            span_end=real_start + len(text),
            page_number=document.page_number,
        ))
    return chunks


def chunk_documents(documents: list[Document]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for document in documents:
        chunks.extend(chunk_document(document))
    return chunks
