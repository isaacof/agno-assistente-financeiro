"""Banco de dados: (1) Agno SqliteDb e (2) carteira própria em SQLite.

(1) O SqliteDb do Agno guarda sessões/histórico/memória dos agentes e do Team.
(2) A carteira é um banco separado, com SQLAlchemy, para mostrar "uso de
banco de dados" além do storage do Agno: uma tabela real de posições
(holdings), exposta como tools em app/tools/portfolio.py.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from agno.db.sqlite import SqliteDb

from app.config import Settings, get_settings

Base = declarative_base()


class Holding(Base):
    """Uma posição da carteira: ticker, quantidade e preço médio."""

    __tablename__ = "holdings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String, nullable=False, index=True)
    quantidade = Column(Float, nullable=False)
    preco_medio = Column(Float, nullable=False)
    criado_em = Column(DateTime, default=lambda: datetime.now(timezone.utc))


def get_agno_db(settings: Settings | None = None) -> SqliteDb:
    """SqliteDb compartilhado por agentes e Team (histórico/sessões)."""
    s = settings or get_settings()
    s.ensure_data_dir()
    return SqliteDb(db_file=str(s.db_file))


def get_portfolio_engine(db_path: str | Path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path}", future=True)
    Base.metadata.create_all(engine)
    return engine


class PortfolioStore:
    """CRUD simples da carteira, usado pelas tools e pelos testes."""

    def __init__(self, db_path: str | Path):
        self.engine = get_portfolio_engine(db_path)
        self._Session = sessionmaker(bind=self.engine, future=True)

    def fechar(self) -> None:
        """Fecha as conexões do pool.

        Necessário no Windows: um arquivo SQLite aberto não pode ser apagado,
        então diretórios temporários falham no cleanup sem este dispose.
        """
        self.engine.dispose()

    def adicionar(self, ticker: str, quantidade: float, preco_medio: float) -> dict:
        if quantidade <= 0 or preco_medio < 0:
            raise ValueError("quantidade deve ser > 0 e preco_medio >= 0")
        ticker = ticker.strip().upper()
        with self._Session() as session:
            holding = Holding(ticker=ticker, quantidade=float(quantidade), preco_medio=float(preco_medio))
            session.add(holding)
            session.commit()
            session.refresh(holding)
            return self._to_dict(holding)

    def listar(self) -> list[dict]:
        with self._Session() as session:
            rows = session.query(Holding).order_by(Holding.ticker).all()
            return [self._to_dict(r) for r in rows]

    def buscar(self, ticker: str) -> list[dict]:
        with self._Session() as session:
            rows = (
                session.query(Holding)
                .filter(Holding.ticker == ticker.strip().upper())
                .order_by(Holding.id)
                .all()
            )
            return [self._to_dict(r) for r in rows]

    def remover(self, holding_id: int) -> bool:
        with self._Session() as session:
            row = session.get(Holding, int(holding_id))
            if row is None:
                return False
            session.delete(row)
            session.commit()
            return True

    def valor_total(self, precos_atuais: dict[str, float] | None = None) -> dict:
        """Valor da carteira.

        Sem preços atuais, usa o preço médio (valor de custo).
        Com preços atuais (dict ticker -> preço), usa o preço de mercado.
        """
        precos_atuais = precos_atuais or {}
        total_custo = 0.0
        total_atual = 0.0
        for h in self.listar():
            custo = h["quantidade"] * h["preco_medio"]
            total_custo += custo
            preco = precos_atuais.get(h["ticker"], h["preco_medio"])
            total_atual += h["quantidade"] * preco
        return {
            "total_custo": round(total_custo, 2),
            "total_atual": round(total_atual, 2),
            "variacao": round(total_atual - total_custo, 2),
        }

    @staticmethod
    def _to_dict(row: Holding) -> dict:
        return {
            "id": row.id,
            "ticker": row.ticker,
            "quantidade": row.quantidade,
            "preco_medio": row.preco_medio,
            "criado_em": row.criado_em.isoformat() if row.criado_em else None,
        }


def get_portfolio_store(settings: Settings | None = None) -> PortfolioStore:
    s = settings or get_settings()
    s.ensure_data_dir()
    return PortfolioStore(s.portfolio_db_file)
