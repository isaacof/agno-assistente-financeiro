"""Interface web (Gradio) do Assistente Financeiro Multiagente.

Uso:
    pip install -e ".[web]"
    python -m app.ui            # abre em http://localhost:7860

A interface tem 3 abas:
1. **Conversar com a Equipe** — chat com o Team (precisa de LLM: Groq
   gratuito com GROQ_API_KEY, ou Ollama local). Sem chave, a aba explica
   o que falta — e as outras abas continuam funcionando.
2. **Ferramentas offline** — cálculos e carteira, 100% sem chave e sem
   rede: conversão de temperatura, variação %, juros compostos e a
   carteira SQLite do projeto.
3. **Status e RAG** — o que está configurado e o botão para ingerir os
   documentos de exemplo no RAG (embeddings locais, grátis).

Nenhuma chave é pedida na interface: tudo vem de variáveis de ambiente
(.env) ou dos Secrets do Hugging Face Space. Nada é enviado para lugar
nenhum além do provedor de LLM configurado.
"""

from __future__ import annotations

import os
import uuid

import gradio as gr

from app.config import get_settings, status_report
from app.db import get_portfolio_store
from app.knowledge import build_knowledge, ingest_docs
from app.tools.custom import (
    calcular_juros_compostos,
    calcular_variacao_percentual,
    celsius_para_fahrenheit,
)

_TEAM = None
# Sessão do chat: fixa durante a execução da UI, para o Team lembrar o
# histórico da conversa (o Gradio mantém o histórico visual; o Agno mantém
# o contexto no banco). Reiniciar a UI começa uma conversa nova.
_UI_SESSION_ID = f"ui-{uuid.uuid4().hex[:8]}"


def _get_team():
    """Constrói o Team uma vez e reutiliza (construir é lento)."""
    global _TEAM
    if _TEAM is None:
        from app.team import build_team

        _TEAM = build_team()
    return _TEAM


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
        "Enquanto isso, a aba **Ferramentas offline** funciona normalmente."
    )


def responder_chat(mensagem: str, historico: list) -> str:
    """Responde no chat. Sem LLM configurado, explica em vez de quebrar."""
    s = get_settings()
    if not s.llm_available:
        return (
            "O chat precisa de um modelo configurado — e ele ainda não está. "
            "Opções grátis: GROQ_API_KEY (plano gratuito da Groq) ou "
            "MODEL_PROVIDER=ollama (100% local). "
            "Enquanto isso, use a aba Ferramentas offline, que não precisa de chave."
        )
    try:
        team = _get_team()
        saida = team.run(mensagem, session_id=_UI_SESSION_ID)
        conteudo = getattr(saida, "content", None) or str(saida)
        return conteudo
    except Exception as exc:  # noqa: BLE001 - mostrar o erro na UI
        return (
            "Não consegui responder agora. "
            f"Erro: {exc}\n\n"
            "Se o provedor for o Ollama, confira se ele está rodando "
            "(`ollama serve`) e se o modelo foi baixado. Se for a Groq, "
            "confira a chave e o limite do plano gratuito."
        )


def status_md() -> str:
    s = get_settings()
    linhas = [f"- **{k}**: {v}" for k, v in status_report(s).items()]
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


# --- Ferramentas offline (sem chave, sem rede) ---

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
    """Formata em reais no padrão pt-BR: R$ 1.126,83."""
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ui_juros(valor: float, taxa: float, meses: float) -> str:
    try:
        montante = calcular_juros_compostos(valor, taxa, int(meses))
        return f"{brl(valor)} a {taxa}% a.m. por {int(meses)} meses = {brl(montante)}"
    except Exception as exc:  # noqa: BLE001
        return f"Erro: {exc}"


def ui_adicionar_posicao(ticker: str, quantidade: float, preco: float) -> str:
    try:
        store = get_portfolio_store()
        pos = store.adicionar(ticker, quantidade, preco)
        total = store.valor_total()
        return (
            f"✅ Adicionado: {pos['ticker']} — {pos['quantidade']} @ "
            f"{brl(pos['preco_medio'])}\n"
            f"Valor total da carteira (custo): {brl(total['total_custo'])}"
        )
    except Exception as exc:  # noqa: BLE001
        return f"Erro: {exc}"


def ui_listar_carteira() -> str:
    try:
        store = get_portfolio_store()
        posicoes = store.listar()
        if not posicoes:
            return (
                "Carteira vazia. Adicione uma posição acima — ex.: "
                "PETR4, 100, 38.50 e VALE3, 50, 62.00 (total R$ 6.950,00)."
            )
        linhas = [
            f"• {p['ticker']}: {p['quantidade']} @ {brl(p['preco_medio'])} "
            f"= {brl(p['quantidade'] * p['preco_medio'])}"
            for p in posicoes
        ]
        total = store.valor_total()
        linhas.append(f"\n**Total (custo): {brl(total['total_custo'])}**")
        return "\n".join(linhas)
    except Exception as exc:  # noqa: BLE001
        return f"Erro: {exc}"


def build_ui() -> gr.Blocks:
    """Monta a interface. Não lança o servidor (ver `launch`)."""
    with gr.Blocks(
        title="Assistente Financeiro Multiagente",
    ) as demo:
        gr.Markdown(
            "# 💰 Assistente Financeiro Multiagente\n"
            "Equipe de 5 agentes Agno (relatórios com RAG, cotações, notícias, "
            "agenda e mensagens). **Grátis por padrão:** Groq no plano gratuito "
            "ou Ollama local, embeddings locais e ferramentas offline."
        )

        with gr.Tab("💬 Conversar com a Equipe"):
            gr.Markdown(_llm_status_md())
            gr.ChatInterface(
                fn=responder_chat,
                title="",
                examples=[
                    "Qual foi o lucro líquido da Petrobras no relatório de exemplo?",
                    "Qual a cotação da PETR4 hoje?",
                    "Busque notícias recentes sobre a Vale",
                    "Qual o valor da minha carteira?",
                ],
            )

        with gr.Tab("🧮 Ferramentas offline"):
            gr.Markdown(
                "Tudo aqui funciona **sem chave, sem LLM e sem rede** — "
                "são as mesmas funções de `app/tools/custom.py` e da carteira SQLite."
            )
            with gr.Row():
                with gr.Column():
                    gr.Markdown("### 🌡️ Celsius → Fahrenheit")
                    temp_c = gr.Number(label="Temperatura (°C)", value=25)
                    btn_c = gr.Button("Converter")
                    out_c = gr.Textbox(label="Resultado")
                    btn_c.click(ui_celsius, inputs=temp_c, outputs=out_c)
                with gr.Column():
                    gr.Markdown("### 📈 Variação percentual")
                    v_ini = gr.Number(label="Valor inicial", value=100)
                    v_fim = gr.Number(label="Valor final", value=110)
                    btn_v = gr.Button("Calcular")
                    out_v = gr.Textbox(label="Resultado")
                    btn_v.click(ui_variacao, inputs=[v_ini, v_fim], outputs=out_v)
            with gr.Row():
                with gr.Column():
                    gr.Markdown("### 💵 Juros compostos")
                    j_valor = gr.Number(label="Valor inicial (R$)", value=1000)
                    j_taxa = gr.Number(label="Taxa (% ao mês)", value=1.0)
                    j_meses = gr.Number(label="Meses", value=12)
                    btn_j = gr.Button("Calcular")
                    out_j = gr.Textbox(label="Resultado")
                    btn_j.click(ui_juros, inputs=[j_valor, j_taxa, j_meses], outputs=out_j)
                with gr.Column():
                    gr.Markdown("### 🧺 Carteira (SQLite)")
                    c_ticker = gr.Textbox(label="Ticker", value="PETR4")
                    c_qtd = gr.Number(label="Quantidade", value=100)
                    c_preco = gr.Number(label="Preço médio (R$)", value=38.50)
                    btn_carteira = gr.Button("Adicionar posição")
                    btn_lista = gr.Button("Listar carteira")
                    out_carteira = gr.Textbox(label="Carteira", lines=5)
                    btn_carteira.click(
                        ui_adicionar_posicao,
                        inputs=[c_ticker, c_qtd, c_preco],
                        outputs=out_carteira,
                    )
                    btn_lista.click(ui_listar_carteira, inputs=[], outputs=out_carteira)

        with gr.Tab("⚙️ Status e RAG"):
            gr.Markdown(status_md())
            gr.Markdown(
                "### 📚 RAG (documentos de exemplo)\n"
                "Ingere os relatórios de exemplo de `data/docs/` com embeddings "
                "locais (grátis). Na primeira vez, o modelo (~80 MB) é baixado "
                "uma única vez."
            )
            btn_ingest = gr.Button("Ingerir documentos de exemplo")
            out_ingest = gr.Textbox(label="Resultado", lines=3)
            btn_ingest.click(ingerir_rag, inputs=[], outputs=out_ingest)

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
        theme=gr.themes.Soft(primary_hue="emerald", secondary_hue="teal"),
    )


if __name__ == "__main__":
    launch()
