"""Testes de configuração — sem LLM, sem rede, sem segredos."""

from app.config import Settings


def test_defaults():
    # Isola do .env real: este teste valida os padrões do código, não a
    # configuração local de quem roda os testes.
    s = Settings(_env_file=None)
    assert s.model_provider == "groq"
    assert s.model_id == "openai/gpt-oss-20b"
    assert s.timezone == "America/Sao_Paulo"
    assert s.google_calendar_id == "primary"


def test_sem_chaves_por_padrao(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    # Isola do .env real do projeto: o teste valida os padrões sem chave.
    s = Settings(_env_file=None)
    assert s.llm_available is False
    # RAG agora é grátis por padrão (embeddings locais): funciona sem chave.
    assert s.embeddings_provider == "local"
    assert s.rag_available is True


def test_rag_openai_exige_chave(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    s = Settings(embeddings_provider="openai")
    assert s.rag_available is False


def test_status_report_nao_expoe_segredos():
    s = Settings(groq_api_key="chave-secreta-de-teste")
    report = __import__("app.config", fromlist=["status_report"]).status_report(s)
    assert "chave-secreta-de-teste" not in str(report)
