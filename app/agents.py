"""Os 5 agentes especialistas.

Cada agente tem um modelo, tools próprias e instruções em pt-BR. A memória
(histórico + memória agêntica) só recebe os parâmetros que a versão do Agno
instalada realmente suporta — verificado por introspecção em runtime, para
não quebrar se a API mudar de nome (ver README, seção "Correções de API").
"""

from __future__ import annotations

import inspect
from datetime import datetime
from zoneinfo import ZoneInfo

from agno.agent import Agent
from agno.knowledge.knowledge import Knowledge
from agno.models.groq import Groq
from agno.models.openai import OpenAIChat
from agno.tools.duckduckgo import DuckDuckGoTools

from app.config import Settings, get_settings
from app.db import get_agno_db
from app.knowledge import build_knowledge
from app.tools.yfinance_b3 import YFinanceB3Tools
from app.tools import (
    adicionar_posicao,
    buscar_posicao,
    calcular_juros_compostos,
    calcular_variacao_percentual,
    celsius_para_fahrenheit,
    cotacao_completa,
    listar_carteira,
    listar_mensagens_enviadas,
    enviar_mensagem_offline,
    remover_posicao,
    valor_da_carteira,
)
from app.tools.calendar_tools import build_calendar_tools, calendar_status


def make_model(settings: Settings | None = None):
    """Modelo padrão: Groq (openai/gpt-oss-20b, plano gratuito).

    Alternativas via env:
    - MODEL_PROVIDER=openai → OpenAIChat (precisa de OPENAI_API_KEY, pago)
    - MODEL_PROVIDER=ollama → Ollama local (grátis, sem chave; precisa do
      Ollama instalado/rodando e do modelo baixado, ex.:
      `ollama pull llama3.1:8b`. Exige o pacote `ollama`
      (`pip install -e ".[ollama]"`).
    """
    s = settings or get_settings()
    if s.model_provider == "openai":
        return OpenAIChat(id=s.model_id)
    if s.model_provider == "ollama":
        try:
            from agno.models.ollama import Ollama
        except ImportError as exc:
            raise RuntimeError(
                "MODEL_PROVIDER=ollama exige o pacote `ollama`: "
                "rode `pip install -e \".[ollama]\"` e instale o Ollama "
                "(https://ollama.com), depois `ollama pull "
                f"{s.ollama_model_id}`."
            ) from exc
        return Ollama(id=s.ollama_model_id, host=s.ollama_host, options={"temperature": 0.2})
    if s.model_provider != "groq":
        raise ValueError(
            f"MODEL_PROVIDER inválido: {s.model_provider!r}. "
            "Use 'groq' (grátis), 'openai' ou 'ollama' (local, grátis)."
        )
    return Groq(id=s.model_id, temperature=0.2)


def _memory_kwargs(cls) -> dict:
    """Só passa kwargs de memória que a classe instalada aceita.

    Nos arquivos antigos da Clara esses kwargs apareciam sempre; na prática
    `enable_agentic_memory`, `update_memory_on_run` e `add_memories_to_context`
    dependem da versão do Agno — filtrar evita TypeError e deixa claro no
    --check quais foram aplicados.
    """
    params = inspect.signature(cls).parameters
    wanted = {
        "update_memory_on_run": True,
        "add_memories_to_context": True,
        "enable_agentic_memory": True,
    }
    return {k: v for k, v in wanted.items() if k in params}


def _base_kwargs(settings: Settings, db) -> dict:
    kwargs = {
        "model": make_model(settings),
        "db": db,
        "add_history_to_context": True,
        "num_history_runs": 3,
        # Dá a data/hora atual ao agente: evita tratar notícia antiga como recente.
        "add_datetime_to_context": True,
        "markdown": True,
    }
    kwargs.update(_memory_kwargs(Agent))
    return kwargs


def build_agents(settings: Settings | None = None, knowledge: Knowledge | None = None) -> dict[str, Agent]:
    """Constrói os 5 especialistas e devolve um dict por nome."""
    s = settings or get_settings()
    db = get_agno_db(s)
    knowledge = knowledge or build_knowledge(s)
    agora = datetime.now(ZoneInfo(s.timezone))
    base = _base_kwargs(s, db)

    calendar_tools = build_calendar_tools(s)
    cal = calendar_status(s)
    if calendar_tools:
        agenda_extra = "Você tem acesso ao Google Calendar do usuário."
    else:
        agenda_extra = (
            "ATENÇÃO: o Google Calendar NÃO está conectado "
            f"({cal['detalhe']}). Não invente eventos nem diga que agendou algo. "
            "Explique o que falta para conectar e ofereça anotar o pedido."
        )

    slack_tools: list = []
    if s.slack_available:
        from agno.tools.slack import SlackTools

        slack_tools = [SlackTools(token=s.slack_token)]

    tavily_tools: list = []
    if s.tavily_api_key:
        from agno.tools.tavily import TavilyTools

        tavily_tools = [TavilyTools(api_key=s.tavily_api_key)]

    analista_relatorios = Agent(
        name="analista_relatorios",
        role="Analista de relatórios de empresas listadas na B3.",
        instructions=[
            "Você é um analista de relatórios de empresas listadas na B3.",
            "Responda SEMPRE com base nos documentos da base de conhecimento (RAG).",
            "Se a informação não estiver nos documentos, diga isso claramente — não invente números.",
            "Cite de qual documento veio a informação (Petrobras ou Vale, arquivo de exemplo).",
            "Responda em português do Brasil, de forma objetiva.",
        ],
        knowledge=knowledge,
        search_knowledge=True,
        add_knowledge_to_context=True,
        tools=[calcular_variacao_percentual],
        **base,
    )

    analista_cotacoes = Agent(
        name="analista_cotacoes",
        role="Analista de cotações de empresas listadas na B3.",
        instructions=[
            "Você é um analista de cotações de empresas listadas na B3.",
            "Use as tools de cotação para buscar preços atuais antes de responder.",
            "Para cotação com variação do dia, use cotacao_completa: uma chamada "
            "traz preço, fechamento anterior, variação em reais e em percentual. "
            "Use get_current_stock_price apenas quando precisar só do preço.",
            "Ativos da B3 usam o sufixo .SA no Yahoo Finance (PETR4.SA, VALE3.SA); "
            "a tool já normaliza o código, mas use esse formato quando souber o ticker.",
            "Para perguntas sobre a carteira do usuário (posições, valor total), use "
            "listar_carteira e valor_da_carteira antes de responder — não peça os dados "
            "ao usuário. Se a carteira estiver vazia, diga que está vazia.",
            "Mostre o resultado final em tabela quando fizer sentido.",
            "Responda em português do Brasil, de forma objetiva.",
        ],
        tools=[cotacao_completa, YFinanceB3Tools(), calcular_variacao_percentual, listar_carteira, valor_da_carteira],
        **base,
    )

    analista_noticias = Agent(
        name="analista_noticias",
        role="Pesquisador de notícias sobre empresas listadas na B3.",
        instructions=[
            "Você é um pesquisador de notícias.",
            "Use suas tools de busca para encontrar informações na web sobre empresas listadas na B3.",
            "Dê a data da notícia e a fonte. Não apresente rumor como fato.",
            "Se a busca não retornar notícias recentes, diga que não encontrou — "
            "nunca apresente uma notícia antiga como se fosse recente.",
            "Responda em português do Brasil, de forma objetiva.",
        ],
        # Com Tavily configurada, ela é a única fonte de busca: melhor qualidade
        # e evita a busca duplicada/lenta (o DuckDuckGo falhava e o agente
        # chegava a responder com notícia de 2024 como se fosse atual).
        tools=[*tavily_tools] if tavily_tools else [DuckDuckGoTools(enable_search=False, enable_news=True)],
        **base,
    )

    agendador = Agent(
        name="agendador",
        role="Assistente que organiza a agenda do usuário no Google Calendar.",
        instructions=[
            "Você é um assistente que organiza a agenda do usuário no Google Calendar.",
            f"Data e hora atuais: {agora.strftime('%A, %d/%m/%Y %H:%M')} (fuso {s.timezone}).",
            f"Use sempre o fuso {s.timezone}. Converta datas relativas ('amanhã', 'sexta que vem') "
            "para datas absolutas antes de criar eventos.",
            "Datas e horas devem ir às ferramentas no formato ISO 8601, por exemplo 2026-12-06T14:00:00.",
            "Antes de criar um evento, consulte a agenda do período com list_events "
            "para detectar conflitos. Se houver conflito, avise e sugira alternativas.",
            "Se faltar data, horário de início ou duração, pergunte. "
            "Se a duração não for informada, assuma 1 hora e diga isso.",
            "Depois de criar ou alterar um evento, confirme título, data, horário e link.",
            "Chame uma ferramenta por vez e responda em português do Brasil, de forma objetiva.",
            agenda_extra,
        ],
        tools=calendar_tools,
        **base,
    )

    mensageiro = Agent(
        name="mensageiro",
        role="Mensageiro: envia resumos e avisos ao usuário.",
        instructions=[
            "Você é o mensageiro da equipe.",
            "Use a tool de mensagem offline para enviar resumos e avisos; ela sempre funciona.",
            "Se houver Slack configurado, prefira o Slack para o destinatário indicado.",
            "Nunca diga que enviou uma mensagem sem ter chamado a tool de envio.",
            "Responda em português do Brasil, de forma objetiva.",
        ],
        tools=[enviar_mensagem_offline, listar_mensagens_enviadas, *slack_tools],
        **base,
    )

    # Ferramentas de carteira e cálculo ficam também no agente de cotações;
    # as demais são expostas aqui para referência rápida em testes manuais.
    _extras = [adicionar_posicao, buscar_posicao, remover_posicao, celsius_para_fahrenheit, calcular_juros_compostos]

    return {
        "analista_relatorios": analista_relatorios,
        "analista_cotacoes": analista_cotacoes,
        "analista_noticias": analista_noticias,
        "agendador": agendador,
        "mensageiro": mensageiro,
        "_extras_tools": _extras,  # não é um agente; lista de tools auxiliares
    }
