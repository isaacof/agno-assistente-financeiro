"""Testes do modo grátis (R$ 0): embeddings locais, Ollama e UI offline.

- Embeddings locais: sem chave, sem nuvem, 384 dimensões.
- RAG de verdade: ingestão + busca nos docs de exemplo com o embedder local.
- Ollama: sem o pacote `ollama` instalado, o erro orienta a instalar.
- UI: as funções offline usadas pelo Gradio funcionam sem chave.
"""

import importlib.util

import pytest

from app.config import Settings
from app.knowledge import LocalEmbedder, build_embedder, build_knowledge, ingest_docs, search_knowledge


def test_embedder_local_padrao_sem_chave(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    s = Settings()
    assert s.embeddings_provider == "local"
    embedder = build_embedder(s)
    assert isinstance(embedder, LocalEmbedder)
    assert embedder.dimensions == 384


def test_embedder_local_gera_vetor_384():
    emb = LocalEmbedder().get_embedding("lucro líquido da Petrobras")
    assert len(emb) == 384
    assert all(isinstance(v, float) for v in emb)


def test_rag_local_ingere_e_busca(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    s = Settings(
        chroma_path=tmp_path / "chromadb",
        db_file=tmp_path / "agents.db",
        portfolio_db_file=tmp_path / "portfolio.db",
        messenger_db_file=tmp_path / "messenger.db",
    )
    knowledge = build_knowledge(s)
    arquivos = ingest_docs(knowledge, s)
    assert arquivos == ["petrobras-relatorio-exemplo.md", "vale-relatorio-exemplo.md"]
    resultados = search_knowledge(knowledge, "lucro líquido da Petrobras", num_documents=2)
    assert len(resultados) >= 1


def test_ollama_sem_pacote_explica_o_que_falta():
    if importlib.util.find_spec("ollama") is not None:
        pytest.skip("pacote ollama instalado — este teste cobre a ausência dele")
    from app.agents import make_model

    s = Settings(model_provider="ollama")
    with pytest.raises(RuntimeError, match="ollama"):
        make_model(s)


def test_model_provider_invalido():
    from app.agents import make_model

    with pytest.raises(ValueError, match="MODEL_PROVIDER"):
        make_model(Settings(model_provider="inexistente"))


def test_funcoes_offline_da_ui_sem_chave():
    from app.ui import ui_celsius, ui_juros, ui_variacao

    assert "77" in ui_celsius(25)
    assert "10" in ui_variacao(100, 110)
    assert "1.126,83" in ui_juros(1000, 1.0, 12)
