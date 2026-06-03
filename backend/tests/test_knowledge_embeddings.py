from __future__ import annotations

import sys
import types

from app.knowledge.embeddings import LocalEmbeddingService


def test_local_embedding_service_uses_sentence_transformer_when_available(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class FakeSentenceTransformer:
        def __init__(self, model_name: str) -> None:
            captured['model_name'] = model_name

        def encode(self, text: str, normalize_embeddings: bool = False):
            captured['text'] = text
            captured['normalize_embeddings'] = normalize_embeddings
            return [0.25, 0.5, 0.75]

    fake_module = types.ModuleType('sentence_transformers')
    fake_module.SentenceTransformer = FakeSentenceTransformer  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'sentence_transformers', fake_module)

    service = LocalEmbeddingService(model_name='BAAI/bge-m3', vector_dim=2)

    assert service.has_native_model() is True
    assert service.embed_text('bonjour') == [0.25, 0.5]
    assert captured['model_name'] == 'BAAI/bge-m3'
    assert captured['text'] == 'bonjour'
    assert captured['normalize_embeddings'] is True


def test_local_embedding_service_hash_backend_skips_sentence_transformer(monkeypatch) -> None:
    class _BoomSentenceTransformer:
        def __init__(self, *args, **kwargs) -> None:
            raise AssertionError('sentence_transformer should not be loaded in hash mode')

    fake_module = types.ModuleType('sentence_transformers')
    fake_module.SentenceTransformer = _BoomSentenceTransformer  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'sentence_transformers', fake_module)

    service = LocalEmbeddingService(model_name='BAAI/bge-m3', vector_dim=8, backend='hash')

    assert service.has_native_model() is False
    vector = service.embed_text('bonjour')
    assert len(vector) == 8
    assert vector == service.embed_text('bonjour')


def test_local_embedding_service_exposes_logical_model_name_for_hash_backend(monkeypatch) -> None:
    class _BoomSentenceTransformer:
        def __init__(self, *args, **kwargs) -> None:
            raise AssertionError('sentence_transformer should not be loaded in hash mode')

    fake_module = types.ModuleType('sentence_transformers')
    fake_module.SentenceTransformer = _BoomSentenceTransformer  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'sentence_transformers', fake_module)

    service = LocalEmbeddingService(model_name='BAAI/bge-m3', vector_dim=8, backend='hash')

    assert service.embedding_model_name == 'BAAI/bge-m3'
    assert service.resolved_backend == 'hash'


def test_local_embedding_service_exposes_versioned_model_name_for_native_backend(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class FakeSentenceTransformer:
        def __init__(self, model_name: str) -> None:
            captured['model_name'] = model_name

        def encode(self, text: str, normalize_embeddings: bool = False):
            captured['text'] = text
            captured['normalize_embeddings'] = normalize_embeddings
            return [0.5, 0.25]

    fake_module = types.ModuleType('sentence_transformers')
    fake_module.SentenceTransformer = FakeSentenceTransformer  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'sentence_transformers', fake_module)

    service = LocalEmbeddingService(model_name='BAAI/bge-m3', vector_dim=2)

    assert service.embedding_model_name == 'BAAI/bge-m3:native'
    assert service.resolved_backend == 'native'
    assert service.has_native_model() is True
    assert service.embed_text('bonjour') == [0.5, 0.25]
    assert captured['model_name'] == 'BAAI/bge-m3'


def test_local_embedding_service_pads_native_vectors_to_target_dimension(monkeypatch) -> None:
    class FakeSentenceTransformer:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        def encode(self, text: str, normalize_embeddings: bool = False):
            return [0.6, 0.2, -0.1]

    fake_module = types.ModuleType('sentence_transformers')
    fake_module.SentenceTransformer = FakeSentenceTransformer  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'sentence_transformers', fake_module)

    service = LocalEmbeddingService(model_name='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', vector_dim=5)

    assert service.has_native_model() is True
    assert service.embed_text('bonjour') == [0.6, 0.2, -0.1, 0.0, 0.0]

