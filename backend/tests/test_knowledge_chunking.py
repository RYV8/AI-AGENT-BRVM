from __future__ import annotations

from app.knowledge.chunking import chunk_text


def test_chunking_respects_size_and_overlap() -> None:
    text = " ".join(f"mot{i}" for i in range(2100))
    chunks = chunk_text(text)

    assert len(chunks) >= 2
    assert all(500 <= chunk.token_count <= 900 for chunk in chunks[:-1])
    # tail chunk can be smaller.
    assert chunks[-1].token_count > 0

    # overlap check on boundaries
    first_tail = chunks[0].chunk_text.split()[-100:]
    second_head = chunks[1].chunk_text.split()[:100]
    assert first_tail == second_head
