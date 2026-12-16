"""O Team coordenador: roteia cada pedido para o especialista certo.

Roteamento (instruções do líder):
- balanço, DRE, lucro, CAPEX, relatórios -> analista_relatorios (RAG)
- cotação, preço, variação, carteira -> analista_cotacoes (YFinance + SQLite)
- notícias -> analista_noticias (DuckDuckGo/Tavily)
- agendar, remarcar, ver agenda -> agendador (Google Calendar)
- enviar resumo/aviso -> mensageiro (Slack ou mensageiro offline)
"""

from __future__ import annotations

import inspect

from agno.team import Team

from app.agents import _memory_kwargs, build_agents, make_model
from app.config import Settings, get_settings
from app.db import get_agno_db
from app.knowledge import build_knowledge


def build_team(settings: Settings | None = None) -> Team:
    """Constrói o Team com os 5 especialistas como membros."""
    s = settings or get_settings()
    db = get_agno_db(s)
    knowledge = build_knowledge(s)
    agents = build_agents(s, knowledge)
    members = [
        agents["analista_relatorios"],
        agents["analista_cotacoes"],
        agents["analista_noticias"],
        agents["agendador"],
        agents["mensageiro"],
    ]

    team_kwargs: dict = {
        "name": "Equipe Financeira",
        "model": make_model(s),
        "members": members,
        "instructions": [
            "Você é o coordenador da Equipe Financeira. Entenda o pedido do usuário e delegue ao especialista certo.",
            "Para balanço, DRE, lucro líquido, CAPEX e relatórios, use o analista_relatorios (base de conhecimento).",
            "Para cotações, preços e variação de ativos, use o analista_cotacoes. "
            "Nunca responda que não conseguiu a cotação sem antes delegar a ele; "
            "se o membro falhar, informe o erro real em vez de inventar.",
            "Para posições e valor da carteira do usuário, use o analista_cotacoes "
            "(ele tem as tools de carteira) — não peça os dados ao usuário.",
            "Para notícias sobre empresas, use o analista_noticias.",
            "Para agendar, remarcar ou consultar compromissos, use o agendador.",
            "Para enviar um resumo ou aviso ao usuário, use o mensageiro.",
            "Consolide as respostas dos membros numa resposta final clara, em português do Brasil.",
            "Se um especialista disser que não tem acesso (ex.: agenda sem credenciais), repasse a explicação ao usuário sem inventar o resultado.",
        ],
        "db": db,
        "add_history_to_context": True,
        "num_history_runs": 3,
        "show_members_responses": True,
        "add_datetime_to_context": True,
        "markdown": True,
    }
    # Só passa kwargs que o Team instalado aceita (ex.: get_member_information_tool).
    params = inspect.signature(Team).parameters
    for key in ("get_member_information_tool",):
        if key in params:
            team_kwargs[key] = True
    team_kwargs.update({k: v for k, v in _memory_kwargs(Team).items() if k in params})
    # Remove chaves que o Team não aceita, para não quebrar em versões diferentes.
    team_kwargs = {k: v for k, v in team_kwargs.items() if k in params or k in ("name", "model", "members", "instructions", "db")}
    return Team(**team_kwargs)
