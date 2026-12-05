"""Testes de configuração — sem LLM, sem rede, sem segredos."""

from app.config import Settings


def test_defaults():
    s = Settings()
    assert s.model_provider == "groq"
    assert s.model_id == "openai/gpt-oss-20b"
    assert s.timezone == "America/Sao_Paulo"
    assert s.google_calendar_id == "primary"


def test_sem_chaves_por_padrao(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    s = Settings()
    assert s.llm_available is False
    assert s.rag_available is False


def test_status_report_nao_expoe_segredos():
    s = Settings(groq_api_key="chave-secreta-de-teste")
    report = __import__("app.config", fromlist=["status_report"]).status_report(s)
    assert "chave-secreta-de-teste" not in str(report)
