"""Agenda: GoogleCalendarTools com degradação graciosa.

Evolução do arquivo agent_calendar_2_3u43.py da Clara:
- fuso corrigido para America/Sao_Paulo (o arquivo antigo usava America/Bahia);
- caminhos de credenciais vindos de variáveis de ambiente;
- se credentials.json não existir, NÃO cria a tool e NÃO quebra: o agente
  recebe a instrução de avisar que a agenda não está conectada.
"""

from __future__ import annotations

from app.config import Settings, get_settings


def build_calendar_tools(settings: Settings | None = None) -> list:
    """Retorna [GoogleCalendarTools(...)] se houver credenciais, senão [].

    A importação do GoogleCalendarTools é feita aqui dentro para que o
    projeto importe mesmo sem as dependências do Google instaladas.
    """
    s = settings or get_settings()
    if not s.calendar_available:
        return []
    from agno.tools.google.calendar import GoogleCalendarTools

    return [
        GoogleCalendarTools(
            credentials_path=str(s.google_credentials),
            token_path=str(s.google_token),
            calendar_id=s.google_calendar_id,
            allow_update=True,
        )
    ]


def calendar_status(settings: Settings | None = None) -> dict:
    """Status legível da agenda, para o --check e para o agente."""
    s = settings or get_settings()
    if s.calendar_available:
        return {"disponivel": True, "detalhe": f"credenciais em {s.google_credentials}"}
    return {
        "disponivel": False,
        "detalhe": (
            "credentials.json não encontrado. Coloque o arquivo do Google Cloud "
            "na raiz do projeto (ou ajuste GOOGLE_CREDENTIALS_PATH) e rode novamente. "
            "Sem ele, o agente de agenda explica a limitação em vez de quebrar."
        ),
    }
