"""Tools da carteira: expõem o banco SQLite (app/db.py) para os agentes.

Cada função tem docstring clara — é a docstring que o Agno mostra ao modelo
como descrição da tool. Retornos são dict/list (serializáveis em JSON).
"""

from __future__ import annotations

from functools import lru_cache

from app.config import get_settings
from app.db import get_portfolio_store


@lru_cache(maxsize=1)
def _store():
    """Uma única instância para o processo.

    Antes, cada chamada de tool criava um engine SQLAlchemy novo e nunca o
    fechava: em uso longo (UI) isso acumulava conexões e mantinha o arquivo
    aberto. O cache evita a criação repetida; o processo fecha ao encerrar.
    """
    return get_portfolio_store(get_settings())


def adicionar_posicao(ticker: str, quantidade: float, preco_medio: float) -> dict:
    """Adiciona uma posição à carteira do usuário.

    Args:
        ticker: Código do ativo na B3, ex.: PETR4, VALE3.
        quantidade: Quantidade de ações (deve ser maior que zero).
        preco_medio: Preço médio de compra por ação, em R$.
    """
    return _store().adicionar(ticker, quantidade, preco_medio)


def listar_carteira() -> list[dict]:
    """Lista todas as posições da carteira do usuário."""
    return _store().listar()


def buscar_posicao(ticker: str) -> list[dict]:
    """Busca as posições de um ticker específico na carteira.

    Args:
        ticker: Código do ativo, ex.: PETR4.
    """
    return _store().buscar(ticker)


def remover_posicao(holding_id: int) -> dict:
    """Remove uma posição da carteira pelo id.

    Args:
        holding_id: Id da posição (ver listar_carteira).
    """
    removido = _store().remover(holding_id)
    return {"removido": removido, "id": int(holding_id)}


def valor_da_carteira() -> dict:
    """Retorna o valor total da carteira (a preço de custo, sem cotação ao vivo)."""
    return _store().valor_total()
