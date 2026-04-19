from __future__ import annotations

import re

from app.knowledge.types import ChunkRecord, ChunkingConfig


TOKEN_PATTERN = re.compile(r"\S+")


def approximate_token_count(text: str) -> int:
    return len(TOKEN_PATTERN.findall(text))


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def chunk_text(
    text: str,
    *,
    config: ChunkingConfig | None = None,
    language: str = "fr",
    page_number: int | None = None,
) -> list[ChunkRecord]:
    cfg = config or ChunkingConfig()
    normalized = _normalize_whitespace(text)
    if not normalized:
        return []

    words = normalized.split(" ")
    min_tokens = max(100, cfg.min_tokens)
    max_tokens = max(min_tokens, cfg.max_tokens)
    overlap = max(0, min(cfg.overlap_tokens, max_tokens // 2))

    chunks: list[ChunkRecord] = []
    start = 0
    index = 0

    while start < len(words):
        end = min(len(words), start + max_tokens)
        # Keep tail chunks reasonably sized when possible.
        if len(words) - start > max_tokens and end - start < min_tokens:
            end = min(len(words), start + min_tokens)

        chunk_words = words[start:end]
        chunk_text_value = " ".join(chunk_words).strip()
        if chunk_text_value:
            chunks.append(
                ChunkRecord(
                    chunk_index=index,
                    chunk_text=chunk_text_value,
                    token_count=len(chunk_words),
                    page_number=page_number,
                    language=language,
                )
            )
            index += 1

        if end >= len(words):
            break

        start = max(end - overlap, start + 1)

    return chunks
