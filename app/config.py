"""Configuração central, só por variáveis de ambiente.

Nenhum segredo fica no código: todas as chaves vêm do ambiente / .env.
Copie .env.example para .env e preencha.
"""

from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"


class Settings(BaseSettings):
    """Todas as configurações do projeto, lidas do ambiente."""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    # Modelo — padrão Groq (o que a Clara já usa nos exercícios)
    model_provider: str = "groq"  # "groq" ou "openai"
    model_id: str = "openai/gpt-oss-20b"
    groq_api_key: str = ""
    openai_api_key: str = ""

    # RAG — embeddings OpenAI
    # (usa o mesmo OPENAI_API_KEY acima)

    # Notícias (opcional)
    tavily_api_key: str = ""

    # Mensagens (opcional)
    slack_token: str = ""

    # Google Calendar (opcional)
    google_credentials_path: str = "credentials.json"
    google_token_path: str = "token.json"
    google_calendar_id: str = "primary"

    timezone: str = "America/Sao_Paulo"

    # Caminhos de dados (locais, gitignorados — exceto data/docs/)
    data_dir: Path = DATA_DIR
    db_file: Path = DATA_DIR / "agents.db"
    portfolio_db_file: Path = DATA_DIR / "portfolio.db"
    messenger_db_file: Path = DATA_DIR / "messenger.db"
    chroma_path: Path = DATA_DIR / "chromadb"
    knowledge_collection: str = "empresas_relatorios"
    docs_dir: Path = DATA_DIR / "docs"

    def ensure_data_dir(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)

    @property
    def google_credentials(self) -> Path:
        p = Path(self.google_credentials_path)
        return p if p.is_absolute() else PROJECT_ROOT / p

    @property
    def google_token(self) -> Path:
        p = Path(self.google_token_path)
        return p if p.is_absolute() else PROJECT_ROOT / p

    @property
    def calendar_available(self) -> bool:
        """True só se as credenciais do Google existirem no disco."""
        return self.google_credentials.exists()

    @property
    def slack_available(self) -> bool:
        return bool(self.slack_token)

    @property
    def llm_available(self) -> bool:
        if self.model_provider == "groq":
            return bool(self.groq_api_key)
        return bool(self.openai_api_key)

    @property
    def rag_available(self) -> bool:
        return bool(self.openai_api_key)


def get_settings() -> Settings:
    """Lê as configurações (e carrega o .env, se existir)."""
    try:
        from dotenv import load_dotenv

        load_dotenv(PROJECT_ROOT / ".env")
    except ImportError:  # pragma: no cover - dotenv é opcional
        pass
    return Settings()


def status_report(settings: Settings | None = None) -> dict[str, str]:
    """Resumo legível do que está configurado (sem expor segredos)."""
    s = settings or get_settings()
    return {
        "modelo": f"{s.model_provider}:{s.model_id}",
        "llm (Groq/OpenAI)": "configurado" if s.llm_available else "SEM CHAVE — modo offline/--check",
        "embeddings OpenAI (RAG)": "configurado" if s.rag_available else "SEM CHAVE — RAG indisponível",
        "Google Calendar": "credenciais encontradas" if s.calendar_available else "sem credentials.json — agente de agenda avisa e não quebra",
        "Slack": "token configurado" if s.slack_available else "sem token — mensageiro offline local",
        "Tavily": "configurado" if s.tavily_api_key else "sem chave — notícias via DuckDuckGo",
        "fuso horário": s.timezone,
        "banco Agno": str(s.db_file),
        "banco carteira": str(s.portfolio_db_file),
        "ChromaDB": str(s.chroma_path),
    }
