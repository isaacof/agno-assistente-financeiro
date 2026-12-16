"""YFinanceTools com normalização de tickers da B3.

O Yahoo Finance não reconhece o código puro da B3: ``PETR4`` devolve 404 e o
código correto é ``PETR4.SA``. Sem esse ajuste, a tool falhava e o agente
respondia que "não tinha acesso à cotação" — mesmo com a internet funcionando.

A subclasse normaliza o símbolo antes de chamar a implementação original e
usa ``functools.wraps`` para preservar as docstrings que o Agno mostra ao
modelo como descrição das tools.
"""

from __future__ import annotations

import re
from functools import wraps

from agno.tools.yfinance import YFinanceTools


def normalizar_ticker_b3(simbolo: str) -> str:
    """Adiciona ``.SA`` a códigos da B3; deixa índices e tickers dos EUA como estão.

    Aceita letras e dígitos no código (B3SA3 é um ticker real da B3) e exige
    que termine em dígito — tickers dos EUA (AAPL, MSFT) terminam em letra.
    Exemplos: ``PETR4`` -> ``PETR4.SA``; ``B3SA3`` -> ``B3SA3.SA``;
    ``AAPL`` -> ``AAPL``; ``^BVSP`` -> ``^BVSP``.
    """
    s = (simbolo or "").strip().upper()
    if re.fullmatch(r"[A-Z0-9]{4,6}", s) and s[-1].isdigit() and not s.isdigit():
        return f"{s}.SA"
    return s


class YFinanceB3Tools(YFinanceTools):
    """Mesmas tools do Agno, mas com tickers da B3 no formato do Yahoo."""

    @wraps(YFinanceTools.get_current_stock_price)
    def get_current_stock_price(self, symbol: str) -> str:
        return super().get_current_stock_price(normalizar_ticker_b3(symbol))

    @wraps(YFinanceTools.get_company_info)
    def get_company_info(self, symbol: str) -> str:
        return super().get_company_info(normalizar_ticker_b3(symbol))

    @wraps(YFinanceTools.get_historical_stock_prices)
    def get_historical_stock_prices(
        self, symbol: str, period: str = "1mo", interval: str = "1d"
    ) -> str:
        return super().get_historical_stock_prices(
            normalizar_ticker_b3(symbol), period=period, interval=interval
        )

    @wraps(YFinanceTools.get_stock_fundamentals)
    def get_stock_fundamentals(self, symbol: str) -> str:
        return super().get_stock_fundamentals(normalizar_ticker_b3(symbol))

    @wraps(YFinanceTools.get_income_statements)
    def get_income_statements(self, symbol: str) -> str:
        return super().get_income_statements(normalizar_ticker_b3(symbol))

    @wraps(YFinanceTools.get_key_financial_ratios)
    def get_key_financial_ratios(self, symbol: str) -> str:
        return super().get_key_financial_ratios(normalizar_ticker_b3(symbol))

    @wraps(YFinanceTools.get_analyst_recommendations)
    def get_analyst_recommendations(self, symbol: str) -> str:
        return super().get_analyst_recommendations(normalizar_ticker_b3(symbol))

    @wraps(YFinanceTools.get_company_news)
    def get_company_news(self, symbol: str, num_stories: int = 3) -> str:
        return super().get_company_news(
            normalizar_ticker_b3(symbol), num_stories=num_stories
        )

    @wraps(YFinanceTools.get_technical_indicators)
    def get_technical_indicators(self, symbol: str, period: str = "3mo") -> str:
        return super().get_technical_indicators(
            normalizar_ticker_b3(symbol), period=period
        )
