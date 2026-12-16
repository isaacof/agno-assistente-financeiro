"""Interface web (Gradio) do Assistente Financeiro Multiagente.

Uso:
    pip install -e ".[web]"
    python -m app.ui            # abre em http://localhost:7860

A interface tem uma barra lateral com o status da configuração e quatro abas:

1. **Conversar** — chat com o Team, com streaming token a token e memória da
   conversa (o Gradio mostra o histórico; o Agno guarda o contexto no SQLite).
   Sem chave de LLM, a aba explica o que falta e nada quebra.
2. **Carteira** — visão da carteira SQLite: totais, tabela de posições e
   formulários para adicionar/remover. 100% local, sem chave e sem rede.
3. **Mercado** — cotações da B3 via Yahoo Finance (yfinance), em lote, com
   variação do dia. Depende de rede; não depende de LLM.
4. **Status e RAG** — o que está configurado e o botão para ingerir os
   documentos de exemplo no RAG (embeddings locais, grátis).

Nenhuma chave é pedida na interface: tudo vem de variáveis de ambiente
(.env) ou dos Secrets do Hugging Face Space. Nada é enviado para lugar
nenhum além do provedor de LLM configurado.
"""

from __future__ import annotations

import html
import json
import os
import re
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import gradio as gr

from app.config import get_settings, status_report
from app.db import get_portfolio_store
from app.knowledge import build_knowledge, ingest_docs
from app.tools.custom import (
    calcular_juros_compostos,
    calcular_variacao_percentual,
    celsius_para_fahrenheit,
)
from app.tools.yfinance_b3 import normalizar_ticker_b3

APP_TITLE = "Assistente Financeiro Multiagente"

_TEAM = None

# Mensagem de boas-vindas: só visual, não entra no contexto do Agno.
_WELCOME = {
    "role": "assistant",
    "content": (
        "Olá! Sou a equipe financeira. Posso consultar relatórios (RAG), "
        "cotações da B3, notícias com data e fonte, agenda e mensagens. "
        "O que você quer saber?"
    ),
}

# Tema e CSS ficam em constantes porque o Gradio 6 os aplica no `launch`,
# não no construtor do Blocks: a UI local e o app do Hugging Face Space
# precisam passar os mesmos valores.
THEME = gr.themes.Soft(
    primary_hue="emerald",
    secondary_hue="teal",
    neutral_hue="slate",
)

CSS = """
:root {
  --ink: #0f172a;
  --muted: #64748b;
  --line: #e2e8f0;
  --brand: #059669;
  --brand-dark: #047857;
  --bg: #f6f8fb;
}
.gradio-container { background: var(--bg) !important; }
#main-col { max-width: 1180px; margin: 0 auto; }

/* Cabeçalho */
#app-header { padding: 20px 2px 6px; }
.app-eyebrow {
  font-size: 11px; letter-spacing: .14em; text-transform: uppercase;
  color: var(--brand); font-weight: 700; margin-bottom: 4px;
}
.app-title {
  font-size: 30px; line-height: 1.15; font-weight: 800;
  letter-spacing: -0.025em; color: var(--ink); margin: 0;
}
.app-title span { color: var(--brand); }
.app-sub { color: var(--muted); font-size: 14px; margin-top: 6px; max-width: 760px; }

/* Marca na barra lateral */
.brand { display: flex; align-items: center; gap: 10px; padding: 2px 0 12px; }
.brand-mark {
  width: 36px; height: 36px; border-radius: 11px; color: #fff;
  background: linear-gradient(135deg, #059669, #0d9488);
  display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 16px; letter-spacing: -0.03em;
}
.brand-name { font-weight: 750; color: var(--ink); font-size: 15px; line-height: 1.1; }
.brand-sub { color: var(--muted); font-size: 11px; }

/* Pills de status */
.status-list { display: flex; flex-direction: column; gap: 8px; margin: 6px 0 4px; }
.status-line {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 8px 10px; border-radius: 10px; background: #fff;
  border: 1px solid var(--line); font-size: 12px;
}
.status-line .k { color: var(--muted); font-weight: 600; }
.status-line .v { color: var(--ink); font-weight: 650; display: flex; align-items: center; gap: 6px; }
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex: 0 0 8px; }
.dot.ok { background: #10b981; box-shadow: 0 0 0 3px #d1fae5; }
.dot.warn { background: #f59e0b; box-shadow: 0 0 0 3px #fef3c7; }
.side-note { color: var(--muted); font-size: 11px; line-height: 1.45; padding-top: 8px; }

/* Cards de métricas */
.metric-row {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px; margin: 8px 0 16px;
}
.metric-card {
  background: #fff; border: 1px solid var(--line); border-radius: 14px;
  padding: 14px 16px;
}
.metric-label {
  font-size: 10.5px; text-transform: uppercase; letter-spacing: .08em;
  color: var(--muted); font-weight: 700;
}
.metric-value {
  font-size: 22px; font-weight: 750; color: var(--ink);
  margin-top: 4px; font-variant-numeric: tabular-nums; letter-spacing: -0.02em;
}
.metric-sub { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
.metric-value.pos { color: #047857; }
.metric-value.neg { color: #b91c1c; }

/* Tabelas */
.table-wrap {
  border: 1px solid var(--line); border-radius: 14px;
  overflow: hidden; background: #fff;
}
.data-table {
  width: 100%; border-collapse: collapse; background: #fff;
}
.data-table th {
  text-align: left; font-size: 10.5px; text-transform: uppercase;
  letter-spacing: .07em; color: var(--muted); background: #f8fafc;
  padding: 10px 14px; border: none; border-bottom: 1px solid var(--line);
  font-weight: 700;
}
.data-table td {
  padding: 11px 14px; border: none; border-bottom: 1px solid #f1f5f9;
  font-size: 13.5px; color: var(--ink);
}
.data-table tr:last-child td { border-bottom: none; }
.data-table .num { text-align: right; font-variant-numeric: tabular-nums; }
.data-table .ticker { font-weight: 700; letter-spacing: .01em; }
.pos-text { color: #047857; font-weight: 650; }
.neg-text { color: #b91c1c; font-weight: 650; }
.table-note { color: var(--muted); font-size: 11.5px; margin-top: 8px; }

/* Estado vazio */
.empty-state {
  border: 1px dashed #cbd5e1; border-radius: 14px; padding: 26px 20px;
  text-align: center; color: var(--muted); background: #fff; font-size: 13.5px;
}
.empty-state strong { color: var(--ink); }

/* Rótulos dos campos: o tema Soft pinta o label de verde; aqui fica neutro */
#main-col .block span[data-testid="block-info"] {
  background: transparent !important;
  color: #475569 !important;
  font-weight: 600 !important;
  font-size: 12px !important;
  padding-left: 0 !important;
}

/* Chat */
.section-title { font-size: 17px; font-weight: 750; color: var(--ink); }
.section-sub { font-size: 12.5px; color: var(--muted); margin-top: 2px; }
#chatbot {
  border: 1px solid var(--line) !important; border-radius: 16px !important;
  background: #fff !important;
}
#chat-input textarea { border-radius: 12px !important; }
#send-btn { min-height: 42px; }

/* Abas */
.tab-nav button { font-weight: 600; }
footer { display: none !important; }
"""


# --------------------------------------------------------------------------
# Sessão e Team
# --------------------------------------------------------------------------

def _get_team():
    """Constrói o Team uma vez e reutiliza (construir é lento)."""
    global _TEAM
    if _TEAM is None:
        from app.team import build_team

        _TEAM = build_team()
    return _TEAM


def nova_conversa() -> str:
    """Cria um id de sessão novo: o próximo chat começa sem histórico."""
    return f"ui-{uuid.uuid4().hex[:8]}"


def ui_carregar():
    """Ao abrir a página: sessão nova + chat visual limpo.

    A sessão fica em `gr.State` (uma por aba do navegador), não numa global:
    recarregar a página começa uma conversa nova de verdade, e duas abas não
    compartilham contexto. Antes, a global fazia o modelo lembrar de uma
    conversa que o usuário não via mais.
    """
    return nova_conversa(), [dict(_WELCOME)]


def ui_nova_conversa():
    """Botão 'Nova conversa': limpa o chat visual e zera a sessão do Agno."""
    return nova_conversa(), [dict(_WELCOME)]


def _llm_status_md() -> str:
    s = get_settings()
    if s.model_provider == "ollama":
        return (
            "🖥️ **Modo Ollama (local, grátis):** o chat usa o modelo "
            f"`{s.ollama_model_id}` no servidor `{s.ollama_host}`. "
            "O Ollama precisa estar instalado e rodando (`ollama serve`) "
            "e o modelo baixado (`ollama pull "
            f"{s.ollama_model_id}`)."
        )
    if s.llm_available:
        return (
            f"✅ **Chat ativo** — modelo `{s.model_provider}:{s.model_id}`. "
            "Pergunte sobre relatórios, cotações, notícias, agenda ou peça "
            "para enviar um resumo."
        )
    return (
        "⚠️ **Chat indisponível — sem chave de LLM.** Para ativar, escolha uma "
        "opção grátis:\n\n"
        "1. **Groq (plano gratuito):** crie a chave em console.groq.com, "
        "coloque `GROQ_API_KEY=...` no `.env` (ou nos Secrets do Space) "
        "e reinicie. O plano gratuito tem limites de uso — se exceder, "
        "o Groq responde com erro de limite e basta esperar.\n"
        "2. **Ollama (local, sem chave):** instale o Ollama, rode "
        "`ollama pull llama3.1:8b` e configure `MODEL_PROVIDER=ollama`.\n\n"
        "Enquanto isso, as abas **Carteira** e **Mercado** funcionam normalmente."
    )


def _append(historico: list | None, papel: str, texto: str) -> list:
    novo = [dict(m) for m in (historico or [])]
    novo.append({"role": papel, "content": texto})
    return novo


def _replace_last(historico: list, texto: str) -> list:
    novo = [dict(m) for m in historico]
    novo[-1] = {"role": "assistant", "content": texto}
    return novo


def _erro_para_usuario(conteudo: str) -> str:
    """Traduz o erro do Team (evento `TeamRunError`) em mensagem acionável.

    O Agno entrega o erro como JSON do provedor. Mostrar o JSON cru não
    ajuda, e engolir o evento fazia a UI dizer "a equipe não retornou
    conteúdo" quando o problema real era cota esgotada. Aqui a mensagem do
    provedor é extraída e, no caso de limite de uso, vem com o que fazer.
    Os números citados são os que a própria Groq devolveu — nada é estimado.
    """
    texto = (conteudo or "").strip()
    mensagem = texto
    try:
        dados = json.loads(texto)
    except (ValueError, TypeError):
        dados = None
    if isinstance(dados, dict):
        erro = dados.get("error")
        if isinstance(erro, dict) and erro.get("message"):
            mensagem = str(erro["message"])
    if not mensagem:
        mensagem = "o provedor não retornou detalhes"

    baixo = mensagem.lower()
    if "rate_limit" in baixo or "rate limit" in baixo or "429" in baixo:
        modelo = re.search(r"model `([^`]+)`", mensagem)
        espera = re.search(r"try again in ([0-9a-z ]+?)\.", mensagem, re.I)
        partes = ["**A cota do plano gratuito da Groq acabou.**", ""]
        if modelo:
            partes.append(f"Modelo: `{modelo.group(1)}`.")
        if espera:
            partes.append(
                "A própria Groq informa que o limite reinicia em "
                f"~{espera.group(1).strip()}."
            )
        partes += [
            "",
            "Enquanto isso, você pode:",
            "- trocar `MODEL_ID` no `.env` por outro modelo da Groq "
            "(o limite é por modelo; `openai/gpt-oss-120b` tem cota própria) "
            "e reiniciar a UI;",
            "- ou usar `MODEL_PROVIDER=ollama` (local, sem limite).",
            "",
            "As abas **Carteira** e **Mercado** continuam funcionando.",
        ]
        return "\n".join(partes)

    # Backticks dentro do code span quebrariam o Markdown do Gradio.
    detalhe = mensagem[:600].replace("`", "'")
    return (
        "**Não consegui responder agora.**\n\n"
        f"`{detalhe}`\n\n"
        "Se o provedor for o Ollama, confira se ele está rodando "
        "(`ollama serve`) e se o modelo foi baixado. Se for a Groq, "
        "confira a chave e o limite do plano gratuito."
    )


def responder_chat_stream(mensagem: str, historico: list | None, sessao: str = ""):
    """Gerador do chat: mostra a resposta conforme o Team a produz.

    O Agno emite deltas em eventos `TeamRunContent`; `RunContent` é o
    conteúdo do membro (usado quando o líder apenas delega) e por isso não
    entra no acumulado, senão a resposta final sai duplicada.

    `sessao` vem do gr.State da aba; é o session_id do Agno.
    """
    mensagem = (mensagem or "").strip()
    if not mensagem:
        yield historico, gr.update()
        return

    s = get_settings()
    if not s.llm_available:
        hist = _append(historico, "user", mensagem)
        hist = _append(
            hist,
            "assistant",
            "O chat precisa de um modelo configurado — e ele ainda não está. "
            "Opções grátis: `GROQ_API_KEY` (plano gratuito da Groq) ou "
            "`MODEL_PROVIDER=ollama` (100% local). "
            "Enquanto isso, use as abas **Carteira** e **Mercado**, que não "
            "precisam de chave.",
        )
        yield hist, ""
        return

    hist = _append(historico, "user", mensagem)
    hist = _append(hist, "assistant", "⏳ Consultando a equipe…")
    # Só o primeiro yield limpa a caixa; os seguintes usam gr.update() para
    # não apagar o que o usuário comece a digitar enquanto a resposta chega.
    yield hist, ""

    try:
        team = _get_team()
        buffer = ""
        final = ""
        sid = sessao or nova_conversa()
        for chunk in team.run(mensagem, stream=True, session_id=sid):
            evento = str(getattr(chunk, "event", "") or "")
            conteudo = getattr(chunk, "content", None) or ""
            if evento == "TeamRunError":
                yield _replace_last(hist, _erro_para_usuario(conteudo)), gr.update()
                return
            if not conteudo:
                continue
            if evento == "TeamRunContent":
                buffer += conteudo
                yield _replace_last(hist, buffer), gr.update()
            elif evento == "TeamRunCompleted":
                final = conteudo
        if not buffer.strip() and final.strip():
            yield _replace_last(hist, final), gr.update()
        elif not buffer.strip():
            yield _replace_last(
                hist,
                "A equipe não retornou conteúdo. Tente reformular a pergunta.",
            ), gr.update()
    except Exception as exc:  # noqa: BLE001 - mostrar o erro na UI
        yield _replace_last(hist, _erro_para_usuario(str(exc))), gr.update()


# --------------------------------------------------------------------------
# Status
# --------------------------------------------------------------------------

def _model_label() -> str:
    """Rótulo curto para a barra lateral: 'Groq · gpt-oss-20b'."""
    s = get_settings()
    provedor = {"groq": "Groq", "openai": "OpenAI", "ollama": "Ollama"}.get(
        s.model_provider, s.model_provider
    )
    if s.model_provider == "ollama":
        modelo = s.ollama_model_id
    else:
        modelo = s.model_id.split("/")[-1]
    return f"{provedor} · {modelo}"


def _pills_html() -> str:
    """Barra lateral: um resumo curto e honesto do que está ativo."""
    s = get_settings()
    itens = [
        ("Modelo", _model_label(), s.llm_available),
        ("RAG", "local, grátis" if s.embeddings_provider == "local" else "OpenAI", s.rag_available),
        ("Notícias", "Tavily" if s.tavily_api_key else "DuckDuckGo", True),
        ("Agenda", "conectada" if s.calendar_available else "sem credenciais", s.calendar_available),
        ("Mensagens", "Slack" if s.slack_available else "offline local", True),
    ]
    linhas = []
    for rotulo, valor, ativo in itens:
        classe = "ok" if ativo else "warn"
        linhas.append(
            f'<div class="status-line"><span class="k">{html.escape(rotulo)}</span>'
            f'<span class="v"><span class="dot {classe}"></span>{html.escape(valor)}</span></div>'
        )
    return '<div class="status-list">' + "".join(linhas) + "</div>"


def status_md() -> str:
    s = get_settings()
    linhas = []
    for k, v in status_report(s).items():
        # Sem crases, o Markdown do Gradio come as barras do caminho Windows
        # (C:\Users\... virava C:Users...). Caminhos ficam em code span.
        valor = f"`{v}`" if re.match(r"^[A-Za-z]:\\", v) else v
        linhas.append(f"- **{k}**: {valor}")
    return "### Status da configuração\n\n" + "\n".join(linhas)


def ingerir_rag() -> str:
    try:
        knowledge = build_knowledge()
        arquivos = ingest_docs(knowledge)
    except Exception as exc:  # noqa: BLE001 - mostrar o erro na UI
        return f"❌ Não consegui ingerir os documentos: {exc}"
    if not arquivos:
        return "Nenhum documento encontrado em data/docs/."
    return (
        "✅ Documentos ingeridos no RAG (embeddings locais, grátis): "
        + ", ".join(arquivos)
        + ". Na primeira vez, o modelo de embeddings (~80 MB) é baixado "
        "uma única vez; depois, tudo roda offline."
    )


# --------------------------------------------------------------------------
# Ferramentas offline
# --------------------------------------------------------------------------

def ui_celsius(temp_c: float) -> str:
    try:
        return f"{temp_c} °C = {celsius_para_fahrenheit(temp_c)} °F"
    except Exception as exc:  # noqa: BLE001
        return f"Erro: {exc}"


def ui_variacao(inicial: float, final: float) -> str:
    try:
        return f"Variação de {inicial} → {final}: {calcular_variacao_percentual(inicial, final)}%"
    except Exception as exc:  # noqa: BLE001
        return f"Erro: {exc}"


def brl(valor: float) -> str:
    """Formata em reais no padrão pt-BR: R$ 1.126,83 (e -R$ 12,00)."""
    valor = float(valor)
    sinal = "-" if valor < 0 else ""
    corpo = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {corpo}"


def pct(valor: float) -> str:
    """Formata percentual no padrão pt-BR, com sinal: +1,23% / -0,45%."""
    valor = float(valor)
    sinal = "+" if valor > 0 else ""
    return f"{sinal}{valor:.2f}".replace(".", ",") + "%"


def _qtd(valor: float) -> str:
    inteiro = float(valor).is_integer()
    return f"{int(valor):,}".replace(",", ".") if inteiro else f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ui_juros(valor: float, taxa: float, meses: float) -> str:
    try:
        montante = calcular_juros_compostos(valor, taxa, int(meses))
        return f"{brl(valor)} a {taxa}% a.m. por {int(meses)} meses = {brl(montante)}"
    except Exception as exc:  # noqa: BLE001
        return f"Erro: {exc}"


# --------------------------------------------------------------------------
# Carteira
# --------------------------------------------------------------------------

def _posicoes_choices() -> list[tuple[str, int]]:
    store = get_portfolio_store()
    return [
        (f"{p['ticker']} · {_qtd(p['quantidade'])} un · id {p['id']}", p["id"])
        for p in store.listar()
    ]


def _carteira_html() -> str:
    store = get_portfolio_store()
    posicoes = store.listar()
    total = store.valor_total()
    n = len(posicoes)
    ticket = total["total_custo"] / n if n else 0.0

    cards = (
        '<div class="metric-row">'
        f'<div class="metric-card"><div class="metric-label">Total investido</div>'
        f'<div class="metric-value">{brl(total["total_custo"])}</div>'
        f'<div class="metric-sub">valor de custo</div></div>'
        f'<div class="metric-card"><div class="metric-label">Posições</div>'
        f'<div class="metric-value">{n}</div>'
        f'<div class="metric-sub">ativos na carteira</div></div>'
        f'<div class="metric-card"><div class="metric-label">Ticket médio</div>'
        f'<div class="metric-value">{brl(ticket)}</div>'
        f'<div class="metric-sub">por posição</div></div>'
        "</div>"
    )

    if not posicoes:
        return cards + (
            '<div class="empty-state"><strong>Sua carteira está vazia.</strong><br>'
            "Adicione a primeira posição no formulário ao lado — por exemplo "
            "PETR4, 100 ações a R$ 38,50.</div>"
        )

    linhas = []
    for p in posicoes:
        custo = p["quantidade"] * p["preco_medio"]
        linhas.append(
            "<tr>"
            f'<td class="ticker">{html.escape(p["ticker"])}</td>'
            f'<td class="num">{_qtd(p["quantidade"])}</td>'
            f'<td class="num">{brl(p["preco_medio"])}</td>'
            f'<td class="num">{brl(custo)}</td>'
            "</tr>"
        )
    tabela = (
        '<div class="table-wrap"><table class="data-table">'
        "<thead><tr><th>Ticker</th><th class='num'>Quantidade</th>"
        "<th class='num'>Preço médio</th><th class='num'>Custo total</th></tr></thead>"
        "<tbody>" + "".join(linhas) + "</tbody></table></div>"
        '<div class="table-note">Valores de custo (quantidade × preço médio). '
        "A cotação atual fica na aba Mercado.</div>"
    )
    return cards + tabela


def ui_adicionar_posicao(ticker: str, quantidade: float, preco: float):
    try:
        store = get_portfolio_store()
        pos = store.adicionar(ticker, quantidade, preco)
    except Exception as exc:  # noqa: BLE001
        return _carteira_html(), gr.update(), f"❌ Não adicionei: {exc}"
    aviso = (
        f"✅ {pos['ticker']} adicionado: {_qtd(pos['quantidade'])} ações a "
        f"{brl(pos['preco_medio'])}."
    )
    return _carteira_html(), gr.update(choices=_posicoes_choices(), value=None), aviso


def ui_remover_posicao(holding_id):
    if holding_id is None:
        return _carteira_html(), gr.update(), "Selecione uma posição para remover."
    try:
        store = get_portfolio_store()
        removido = store.remover(int(holding_id))
    except Exception as exc:  # noqa: BLE001
        return _carteira_html(), gr.update(), f"❌ Não removi: {exc}"
    if removido:
        return _carteira_html(), gr.update(choices=_posicoes_choices(), value=None), "✅ Posição removida."
    return _carteira_html(), gr.update(choices=_posicoes_choices(), value=None), "Posição não encontrada."


def ui_atualizar_carteira():
    return _carteira_html(), gr.update(choices=_posicoes_choices(), value=None)


def ui_listar_carteira() -> str:
    """Versão em texto da carteira (mantida para uso em scripts/testes)."""
    try:
        store = get_portfolio_store()
        posicoes = store.listar()
        if not posicoes:
            return "Carteira vazia. Adicione uma posição na aba Carteira."
        linhas = [
            f"• {p['ticker']}: {_qtd(p['quantidade'])} @ {brl(p['preco_medio'])} "
            f"= {brl(p['quantidade'] * p['preco_medio'])}"
            for p in posicoes
        ]
        total = store.valor_total()
        linhas.append(f"\n**Total (custo): {brl(total['total_custo'])}**")
        return "\n".join(linhas)
    except Exception as exc:  # noqa: BLE001
        return f"Erro: {exc}"


# --------------------------------------------------------------------------
# Mercado (yfinance, em lote)
# --------------------------------------------------------------------------

def _parse_tickers(texto: str) -> list[str]:
    partes = re.split(r"[\s,;]+", (texto or "").upper())
    return [p for p in partes if p]


def _simbolo_yahoo(ticker: str) -> str:
    """B3 usa sufixo .SA (PETR4 → PETR4.SA); índices e EUA ficam como estão."""
    return normalizar_ticker_b3(ticker)


def _mercado_html(vazio_msg: str = "") -> str:
    if vazio_msg:
        return f'<div class="empty-state">{html.escape(vazio_msg)}</div>'
    return (
        '<div class="empty-state">Informe os tickers (ex.: PETR4, VALE3, ITUB4) '
        "e clique em <strong>Buscar cotações</strong>. Os dados vêm do Yahoo "
        "Finance e podem ter atraso.</div>"
    )


def ui_cotacoes(tickers_texto: str) -> str:
    tickers = _parse_tickers(tickers_texto)
    if not tickers:
        return _mercado_html("Digite pelo menos um ticker.")
    if len(tickers) > 12:
        return _mercado_html("Máximo de 12 tickers por consulta.")

    simbolos = [_simbolo_yahoo(t) for t in tickers]
    try:
        import pandas as pd
        import yfinance as yf

        dados = yf.download(
            simbolos,
            period="5d",
            interval="1d",
            progress=False,
            auto_adjust=False,
            threads=True,
            timeout=20,
        )
    except Exception as exc:  # noqa: BLE001
        return _mercado_html(f"Não consegui buscar as cotações agora: {exc}")

    if dados is None or len(dados) == 0:
        return _mercado_html(
            "O Yahoo Finance não retornou dados. Confira os tickers e tente de novo."
        )

    fechamentos = dados["Close"]
    if isinstance(fechamentos, pd.Series):
        fechamentos = fechamentos.to_frame(name=simbolos[0])

    linhas = []
    sem_dados = []
    for ticker, simbolo in zip(tickers, simbolos):
        if simbolo not in fechamentos.columns:
            sem_dados.append(ticker)
            continue
        serie = fechamentos[simbolo].dropna()
        if serie.empty:
            sem_dados.append(ticker)
            continue
        ultimo = float(serie.iloc[-1])
        anterior = float(serie.iloc[-2]) if len(serie) > 1 else ultimo
        variacao = ((ultimo - anterior) / anterior * 100) if anterior else 0.0
        classe = "pos-text" if variacao >= 0 else "neg-text"
        data = serie.index[-1].strftime("%d/%m/%Y")
        linhas.append(
            "<tr>"
            f'<td class="ticker">{html.escape(ticker)}</td>'
            f'<td class="num">{brl(ultimo)}</td>'
            f'<td class="num {classe}">{pct(variacao)}</td>'
            f'<td class="num">{data}</td>'
            "</tr>"
        )

    if not linhas:
        return _mercado_html(
            "Nenhum dos tickers retornou cotação. Confira os códigos (ex.: PETR4, VALE3)."
        )

    s = get_settings()
    agora = datetime.now(ZoneInfo(s.timezone)).strftime("%d/%m/%Y %H:%M")
    nota = f'<div class="table-note">Atualizado em {agora} · Fonte: Yahoo Finance (yfinance). Pode haver atraso.</div>'
    if sem_dados:
        nota += (
            '<div class="table-note">Sem cotação para: '
            + html.escape(", ".join(sem_dados))
            + ".</div>"
        )
    tabela = (
        '<div class="table-wrap"><table class="data-table">'
        "<thead><tr><th>Ticker</th><th class='num'>Último</th>"
        "<th class='num'>Variação</th><th class='num'>Data</th></tr></thead>"
        "<tbody>" + "".join(linhas) + "</tbody></table></div>" + nota
    )
    return tabela


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------

_HEADER_HTML = """
<div id="app-header">
  <div class="app-eyebrow">Agno + Groq · RAG local</div>
  <h1 class="app-title">Assistente <span>Financeiro</span></h1>
  <div class="app-sub">Cinco especialistas para relatórios, cotações, notícias,
  agenda e mensagens. Grátis por padrão: Groq no plano gratuito ou Ollama local,
  embeddings no seu computador e ferramentas offline.</div>
</div>
"""

_BRAND_HTML = """
<div class="brand">
  <div class="brand-mark">AF</div>
  <div>
    <div class="brand-name">Financeiro</div>
    <div class="brand-sub">equipe multiagente</div>
  </div>
</div>
"""

_SIDE_NOTE = """
<div class="side-note">Suas chaves ficam no <code>.env</code> e nunca aparecem
aqui. Só as perguntas do chat saem do computador — para o provedor de LLM
configurado.</div>
"""

_EXEMPLOS = [
    "Qual foi o lucro líquido da Petrobras no relatório de exemplo?",
    "Qual a cotação da PETR4 hoje?",
    "Busque notícias recentes sobre a Vale e diga data e fonte.",
    "Qual o valor da minha carteira?",
    "Agende uma reunião amanhã às 14h",
]


def build_ui() -> gr.Blocks:
    """Monta a interface. Não lança o servidor (ver `launch`)."""
    with gr.Blocks(title=APP_TITLE, fill_width=True) as demo:
        with gr.Sidebar(label="Painel", width=290):
            gr.HTML(_BRAND_HTML)
            status_box = gr.HTML(_pills_html(), elem_id="sidebar-status")
            btn_nova_sidebar = gr.Button("＋ Nova conversa", size="sm")
            btn_status = gr.Button("Atualizar status", size="sm", variant="secondary")
            gr.HTML(_SIDE_NOTE)

        with gr.Column(elem_id="main-col"):
            sessao = gr.State("")
            gr.HTML(_HEADER_HTML)

            with gr.Tabs():
                # ---------------- Chat ----------------
                with gr.Tab("💬 Conversar"):
                    with gr.Row():
                        with gr.Column(scale=4):
                            gr.HTML(
                                '<div class="section-title">Equipe Financeira</div>'
                                '<div class="section-sub">Relatórios (RAG), cotações, '
                                "notícias, agenda e mensagens. A conversa tem memória "
                                "até você clicar em Nova conversa.</div>"
                            )
                        with gr.Column(scale=1, min_width=150):
                            btn_nova_chat = gr.Button("＋ Nova conversa", size="sm")

                    chatbot = gr.Chatbot(
                        value=[dict(_WELCOME)],
                        height=470,
                        show_label=False,
                        elem_id="chatbot",
                    )
                    with gr.Row():
                        msg = gr.Textbox(
                            placeholder="Pergunte sobre relatórios, cotações, notícias…",
                            show_label=False,
                            container=False,
                            lines=1,
                            max_lines=5,
                            autofocus=True,
                            scale=8,
                            elem_id="chat-input",
                        )
                        send = gr.Button(
                            "Enviar", variant="primary", scale=1, min_width=96,
                            elem_id="send-btn",
                        )
                    gr.Examples(
                        examples=_EXEMPLOS,
                        inputs=msg,
                        label="Sugestões",
                        examples_per_page=5,
                    )
                    gr.Markdown(_llm_status_md())

                # ---------------- Carteira ----------------
                with gr.Tab("🧺 Carteira"):
                    with gr.Row():
                        with gr.Column(scale=3):
                            carteira_box = gr.HTML(_carteira_html())
                        with gr.Column(scale=2, min_width=290):
                            gr.Markdown("### Adicionar posição")
                            c_ticker = gr.Textbox(label="Ticker", value="PETR4", placeholder="PETR4")
                            c_qtd = gr.Number(label="Quantidade", value=100, precision=0)
                            c_preco = gr.Number(label="Preço médio (R$)", value=38.50)
                            btn_carteira = gr.Button("Adicionar à carteira", variant="primary")
                            gr.Markdown("### Remover posição")
                            c_remover = gr.Dropdown(
                                label="Posição",
                                choices=_posicoes_choices(),
                                value=None,
                            )
                            btn_remover = gr.Button("Remover selecionada", variant="stop")
                            aviso_carteira = gr.Markdown("")
                            btn_atualizar = gr.Button("↻ Atualizar", size="sm")
                    btn_carteira.click(
                        ui_adicionar_posicao,
                        inputs=[c_ticker, c_qtd, c_preco],
                        outputs=[carteira_box, c_remover, aviso_carteira],
                    )
                    btn_remover.click(
                        ui_remover_posicao,
                        inputs=[c_remover],
                        outputs=[carteira_box, c_remover, aviso_carteira],
                    )
                    btn_atualizar.click(
                        ui_atualizar_carteira,
                        inputs=[],
                        outputs=[carteira_box, c_remover],
                    )

                # ---------------- Mercado ----------------
                with gr.Tab("📈 Mercado"):
                    gr.Markdown(
                        "### Cotações da B3\n"
                        "Consulta em lote no Yahoo Finance (yfinance). "
                        "Aceita códigos da B3 (`PETR4`, `VALE3`) e também "
                        "tickers dos EUA (`AAPL`)."
                    )
                    with gr.Row():
                        m_tickers = gr.Textbox(
                            label="Tickers",
                            value="PETR4, VALE3, ITUB4, BBAS3",
                            placeholder="PETR4, VALE3, ITUB4",
                            scale=6,
                        )
                        btn_cotacoes = gr.Button(
                            "Buscar cotações", variant="primary", scale=1, min_width=150
                        )
                    mercado_box = gr.HTML(_mercado_html())
                    btn_cotacoes.click(ui_cotacoes, inputs=m_tickers, outputs=mercado_box)

                # ---------------- Status e RAG ----------------
                with gr.Tab("⚙️ Status e RAG"):
                    gr.HTML(_pills_html())
                    status_text = gr.Markdown(status_md())
                    gr.Markdown(
                        "### 📚 RAG (documentos de exemplo)\n"
                        "Ingere os relatórios de exemplo de `data/docs/` com embeddings "
                        "locais (grátis). Na primeira vez, o modelo (~80 MB) é baixado "
                        "uma única vez."
                    )
                    btn_ingest = gr.Button("Ingerir documentos de exemplo", variant="primary")
                    out_ingest = gr.Textbox(label="Resultado", lines=3)
                    btn_ingest.click(ingerir_rag, inputs=[], outputs=out_ingest)

        # Eventos que dependem de componentes das duas áreas
        send.click(
            responder_chat_stream,
            inputs=[msg, chatbot, sessao],
            outputs=[chatbot, msg],
            concurrency_limit=1,
        )
        msg.submit(
            responder_chat_stream,
            inputs=[msg, chatbot, sessao],
            outputs=[chatbot, msg],
            concurrency_limit=1,
        )
        btn_nova_chat.click(
            ui_nova_conversa, inputs=[], outputs=[sessao, chatbot], queue=False
        )
        btn_nova_sidebar.click(
            ui_nova_conversa, inputs=[], outputs=[sessao, chatbot], queue=False
        )
        demo.load(ui_carregar, inputs=[], outputs=[sessao, chatbot])
        btn_status.click(
            lambda: (_pills_html(), status_md()),
            inputs=[],
            outputs=[status_box, status_text],
            queue=False,
        )

    return demo


def launch() -> None:
    """Sobe a UI.

    Por padrão escuta só em localhost (127.0.0.1) — ninguém na rede
    alcança a UI. Para abrir no celular na mesma rede Wi-Fi, defina
    GRADIO_SERVER_NAME=0.0.0.0 *e* GRADIO_USER/GRADIO_PASSWORD no .env;
    sem senha, subir em 0.0.0.0 é recusado. Porta via env PORT (o HF
    Spaces define 7860; o Space usa huggingface_app.py, não esta função).
    """
    demo = build_ui()
    server_name = os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1")
    auth_user = os.environ.get("GRADIO_USER")
    auth_pass = os.environ.get("GRADIO_PASSWORD")
    auth = (auth_user, auth_pass) if auth_user and auth_pass else None
    if server_name == "0.0.0.0" and auth is None:
        raise RuntimeError(
            "A UI está configurada para escutar em 0.0.0.0 sem senha. "
            "Defina GRADIO_USER e GRADIO_PASSWORD no .env, ou remova "
            "GRADIO_SERVER_NAME para voltar ao padrão (127.0.0.1)."
        )
    demo.launch(
        server_name=server_name,
        server_port=int(os.environ.get("PORT", "7860")),
        share=False,
        auth=auth,
        theme=THEME,
        css=CSS,
    )


if __name__ == "__main__":
    launch()
