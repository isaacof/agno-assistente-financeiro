"""CLI do Assistente Financeiro Multiagente.

Uso:
    python -m app.main --check        # valida config, agentes e tools (sem chamar o LLM)
    python -m app.main --ingest       # ingere os documentos de exemplo no RAG
    python -m app.main --demo         # demonstração offline (sem LLM, sem chaves)
    python -m app.main --pergunta "Qual a cotação da PETR4?"   # pergunta ao Team (precisa de chave)
    python -m app.main --interativo  # conversa com o Team

Sem GROQ_API_KEY/OPENAI_API_KEY, --pergunta e --interativo recusam-se a
chamar o modelo e explicam o que falta — nada é chamado às escondidas.
"""

from __future__ import annotations

import argparse
import sys
import uuid

from app.agents import build_agents
from app.config import get_settings, status_report
from app.knowledge import build_knowledge, ingest_docs
from app.team import build_team
from app.tools.calendar_tools import calendar_status


def cmd_check() -> int:
    s = get_settings()
    print("== Assistente Financeiro Multiagente — verificação (sem LLM) ==\n")
    for k, v in status_report(s).items():
        print(f"- {k}: {v}")
    print(f"- Google Calendar: {calendar_status(s)['detalhe']}")
    print("\nConstruindo agentes e Team (sem chamar o modelo)...")
    try:
        agents = build_agents(s)
        team = build_team(s)
    except Exception as exc:  # noqa: BLE001 - mostrar o erro real no --check
        print(f"ERRO ao construir agentes/Team: {exc}")
        return 1
    membros = [a for a in agents if not a.startswith("_")]
    print(f"Agentes: {', '.join(membros)}")
    print(f"Team: {team.name} com {len(team.members)} membros")
    for nome in membros:
        agent = agents[nome]
        tools = getattr(agent, "tools", []) or []
        nomes_tools = [getattr(t, "name", None) or getattr(t, "__name__", str(type(t).__name__)) for t in tools]
        print(f"  - {nome}: tools={nomes_tools}")
    if s.llm_available:
        print('\nOK: estrutura válida e modelo configurado. Teste com --pergunta "sua pergunta".')
    else:
        print("\nOK: estrutura válida. Para perguntas ao vivo, configure a chave do modelo (ver README).")
    return 0


def cmd_ingest() -> int:
    s = get_settings()
    # Embeddings locais (padrão) não precisam de chave; só o modo OpenAI exige.
    if not s.rag_available:
        print("ERRO: EMBEDDINGS_PROVIDER=openai exige OPENAI_API_KEY.")
        print("Sem chave, use o padrão EMBEDDINGS_PROVIDER=local (grátis).")
        return 1
    try:
        knowledge = build_knowledge(s)
    except Exception as exc:  # noqa: BLE001 - mostrar o erro real
        print(f"ERRO ao preparar o RAG: {exc}")
        return 1
    arquivos = ingest_docs(knowledge, s)
    if not arquivos:
        print("Nenhum documento em data/docs/.")
        return 1
    print(f"Ingeridos (idempotente, skip_if_exists): {', '.join(arquivos)}")
    return 0


def cmd_demo() -> int:
    from scripts.demo import run_demo

    return run_demo()


def cmd_pergunta(pergunta: str) -> int:
    s = get_settings()
    if not s.llm_available:
        print("ERRO: nenhuma chave de modelo configurada.")
        print("Defina GROQ_API_KEY (MODEL_PROVIDER=groq, plano gratuito) ou")
        print("use MODEL_PROVIDER=ollama (local, grátis, sem chave).")
        return 1
    team = build_team(s)
    team.print_response(pergunta, stream=True)
    return 0


def cmd_interativo() -> int:
    s = get_settings()
    if not s.llm_available:
        print("ERRO: nenhuma chave de modelo configurada (ver --pergunta).")
        return 1
    team = build_team(s)
    print("Assistente Financeiro — digite 'sair' para encerrar.\n")
    try:
        team.cli_app(
            stream=True,
            session_id=f"cli-{uuid.uuid4().hex[:8]}",
            # O padrão do Agno é ["exit", "quit", "bye"]; inclui "sair",
            # que é o comando anunciado ao usuário em português.
            exit_on=["sair", "exit", "quit", "bye"],
        )
    except (EOFError, KeyboardInterrupt):
        print("\nEncerrado.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assistente Financeiro Multiagente com Agno")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="valida config/agentes/tools sem chamar o LLM")
    group.add_argument("--ingest", action="store_true", help="ingere os documentos de exemplo no RAG")
    group.add_argument("--demo", action="store_true", help="demonstração offline (sem LLM)")
    group.add_argument("--pergunta", metavar="TEXTO", help="uma pergunta ao Team")
    group.add_argument("--interativo", action="store_true", help="conversa com o Team")
    args = parser.parse_args(argv)

    if args.check:
        return cmd_check()
    if args.ingest:
        return cmd_ingest()
    if args.demo:
        return cmd_demo()
    if args.pergunta:
        return cmd_pergunta(args.pergunta)
    if args.interativo:
        return cmd_interativo()
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
