"""Testes da normalização de tickers da B3 (sem rede)."""

from agno.tools.yfinance import YFinanceTools

from app.tools.quotes import cotacao_completa
from app.tools.yfinance_b3 import YFinanceB3Tools, normalizar_ticker_b3


def test_normaliza_codigos_da_b3():
    assert normalizar_ticker_b3("petr4") == "PETR4.SA"
    assert normalizar_ticker_b3("VALE3") == "VALE3.SA"
    assert normalizar_ticker_b3("ITUB4") == "ITUB4.SA"
    assert normalizar_ticker_b3("B3SA3") == "B3SA3.SA"


def test_nao_altera_indices_e_tickers_dos_eua():
    assert normalizar_ticker_b3("AAPL") == "AAPL"
    assert normalizar_ticker_b3("^BVSP") == "^BVSP"
    assert normalizar_ticker_b3("MSFT") == "MSFT"


def test_nao_duplica_sufixo():
    assert normalizar_ticker_b3("PETR4.SA") == "PETR4.SA"
    assert normalizar_ticker_b3(" petr4.sa ") == "PETR4.SA"


def test_subclasse_preserva_docstring_que_o_agno_mostra_ao_modelo():
    assert (
        YFinanceB3Tools.get_current_stock_price.__doc__
        == YFinanceTools.get_current_stock_price.__doc__
    )
    assert YFinanceB3Tools.__mro__[1] is YFinanceTools


def test_cotacao_completa_tem_docstring_para_a_tool():
    assert cotacao_completa.__doc__
    assert "variação" in cotacao_completa.__doc__.lower()
