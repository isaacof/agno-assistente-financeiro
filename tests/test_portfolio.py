"""Testes da carteira SQLite — sem LLM, sem rede."""

import pytest

from app.db import PortfolioStore


@pytest.fixture()
def store(tmp_path):
    return PortfolioStore(tmp_path / "portfolio.db")


def test_adicionar_e_listar(store):
    h = store.adicionar("petr4", 100, 38.5)
    assert h["ticker"] == "PETR4"  # normalizado para maiúsculas
    assert h["quantidade"] == 100
    assert len(store.listar()) == 1


def test_buscar_por_ticker(store):
    store.adicionar("PETR4", 100, 38.5)
    store.adicionar("VALE3", 50, 62.0)
    assert len(store.buscar("petr4")) == 1
    assert store.buscar("ITUB4") == []


def test_remover(store):
    h = store.adicionar("PETR4", 100, 38.5)
    assert store.remover(h["id"]) is True
    assert store.remover(h["id"]) is False
    assert store.listar() == []


def test_valor_total(store):
    store.adicionar("PETR4", 100, 10.0)
    store.adicionar("VALE3", 10, 20.0)
    total = store.valor_total()
    assert total["total_custo"] == 1200.0
    assert total["total_atual"] == 1200.0  # sem preços atuais, usa preço médio


def test_valor_total_com_precos_atuais(store):
    store.adicionar("PETR4", 100, 10.0)
    total = store.valor_total({"PETR4": 12.0})
    assert total["total_atual"] == 1200.0
    assert total["variacao"] == 200.0


def test_quantidade_invalida_erro(store):
    with pytest.raises(ValueError):
        store.adicionar("PETR4", 0, 10.0)
