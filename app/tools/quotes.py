"""Tool de cotação com variação do dia em uma única chamada.

O ``YFinanceTools`` padrão expõe apenas o preço atual. Para responder
"preço e variação" o agente precisaria de outra fonte para o fechamento
anterior — e acabava dizendo "variação não disponível". Esta tool baixa
5 dias em lote (uma requisição) e devolve preço, fechamento anterior,
variação em reais e em percentual.
"""

from __future__ import annotations

from app.tools.yfinance_b3 import normalizar_ticker_b3


def cotacao_completa(ticker: str) -> dict:
    """Busca a cotação atual e a variação do dia de um ativo.

    Args:
        ticker: Código do ativo (PETR4, VALE3, AAPL). Códigos da B3 são
            normalizados para o formato do Yahoo Finance (PETR4 -> PETR4.SA).

    Returns:
        Dicionário com preco, fechamento_anterior, variacao_reais,
        variacao_percentual, data e fonte — ou {"erro": ...} se não houver
        cotação.
    """
    simbolo = normalizar_ticker_b3(ticker)
    try:
        import yfinance as yf

        dados = yf.download(
            [simbolo],
            period="5d",
            interval="1d",
            progress=False,
            auto_adjust=False,
            threads=False,
            timeout=20,
        )
    except Exception as exc:  # noqa: BLE001 - devolver erro legível à tool
        return {"erro": f"falha ao consultar {simbolo}: {exc}"}

    if dados is None or len(dados) == 0:
        return {"erro": f"sem cotação para {ticker}"}

    fechamentos = dados["Close"]
    try:
        serie = (
            fechamentos[simbolo]
            if hasattr(fechamentos, "columns") and simbolo in fechamentos.columns
            else fechamentos.iloc[:, 0]
            if hasattr(fechamentos, "columns")
            else fechamentos
        ).dropna()
    except Exception as exc:  # noqa: BLE001
        return {"erro": f"formato inesperado para {simbolo}: {exc}"}

    if serie.empty:
        return {"erro": f"sem cotação para {ticker}"}

    preco = float(serie.iloc[-1])
    anterior = float(serie.iloc[-2]) if len(serie) > 1 else preco
    variacao = preco - anterior
    variacao_pct = (variacao / anterior * 100) if anterior else 0.0

    return {
        "ticker": (ticker or "").strip().upper().replace(".SA", ""),
        "simbolo": simbolo,
        "preco": round(preco, 2),
        "fechamento_anterior": round(anterior, 2),
        "variacao_reais": round(variacao, 2),
        "variacao_percentual": round(variacao_pct, 2),
        "data": serie.index[-1].strftime("%Y-%m-%d"),
        "fonte": "Yahoo Finance (yfinance)",
    }
