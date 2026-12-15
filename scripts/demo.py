"""Demo offline: exercita tools, carteira e mensageiro SEM LLM e SEM chaves.

Uso: python scripts/demo.py   (ou: python -m app.main --demo / make demo)
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import PortfolioStore  # noqa: E402
from app.tools.custom import calcular_juros_compostos, calcular_variacao_percentual, celsius_para_fahrenheit  # noqa: E402
from app.tools.messaging import OfflineMessenger  # noqa: E402


def run_demo() -> int:
    print("== Demo offline do Assistente Financeiro (sem LLM, sem chaves) ==\n")

    print("1) Tools customizadas")
    print(f"   25°C = {celsius_para_fahrenheit(25)}°F")
    print(f"   Variação 100 -> 110 = {calcular_variacao_percentual(100, 110)}%")
    print(f"   R$ 1.000 a 1% a.m. por 12 meses = R$ {calcular_juros_compostos(1000, 1.0, 12)}")

    print("\n2) Carteira (SQLite, banco temporário da demo)")
    with tempfile.TemporaryDirectory() as tmp:
        store = PortfolioStore(Path(tmp) / "portfolio.db")
        store.adicionar("PETR4", 100, 38.50)
        store.adicionar("VALE3", 50, 62.00)
        print(f"   Posições: {store.listar()}")
        print(f"   Valor da carteira: {store.valor_total()}")
        store.fechar()  # libera o portfolio.db antes do cleanup do diretório

        print("\n3) Mensageiro offline (SQLite, banco temporário da demo)")
        messenger = OfflineMessenger(Path(tmp) / "messenger.db")
        enviado = messenger.enviar("clara", "Resumo da demo: PETR4 +100, VALE3 +50. Variação de exemplo: +10%.")
        print(f"   Enviado: {enviado}")
        print(f"   Caixa de saída: {messenger.listar()}")

    print("\n4) O que precisa de chave (não executado aqui)")
    print("   - Perguntas ao Team/LLM: GROQ_API_KEY (grátis) ou Ollama local")
    print("   - RAG (ingestão/busca): nada — embeddings locais, grátis")
    print("   - Google Calendar: credentials.json")
    print("   - Slack: SLACK_TOKEN")
    print("\nDemo offline concluída com sucesso.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_demo())
