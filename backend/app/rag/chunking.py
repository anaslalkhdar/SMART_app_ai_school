from __future__ import annotations

import re


def _chunk_words(text: str, chunk_size: int, overlap: int) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if chunk_size <= 0:
        return [cleaned]
    overlap = max(0, min(overlap, chunk_size - 1))
    words = cleaned.split(" ")
    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        piece = " ".join(words[start:end]).strip()
        if piece:
            chunks.append(piece)
        if end >= len(words):
            break
        start = max(0, end - overlap)
    return chunks


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    """Découpe le corpus en chunks, en préservant les sections/pages quand possible."""
    sections = re.split(r"(?=^##\s+)", text, flags=re.MULTILINE)
    sections = [s.strip() for s in sections if s.strip()]
    if len(sections) <= 1:
        return _chunk_words(text, chunk_size, overlap)

    chunks: list[str] = []
    for section in sections:
        words = section.split()
        if len(words) <= chunk_size:
            chunks.append(" ".join(words))
            continue
        # Garder le titre de section dans chaque sous-chunk
        first_line = section.splitlines()[0].strip()
        body = "\n".join(section.splitlines()[1:]).strip()
        for piece in _chunk_words(body, chunk_size, overlap):
            chunks.append(f"{first_line}\n{piece}" if first_line.startswith("#") else piece)
    return chunks
