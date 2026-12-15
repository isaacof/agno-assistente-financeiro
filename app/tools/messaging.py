"""Mensageiro: (1) offline local, sempre disponível; (2) Slack, opcional.

O mensageiro offline grava cada mensagem enviada numa tabela SQLite
(outbox) e permite listar o que foi enviado — assim o fluxo "enviar resumo"
funciona na demo sem nenhuma credencial. O Slack (SlackTools do Agno) só é
ligado quando SLACK_TOKEN existe; sem token, o agente avisa e usa o offline.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from app.config import Settings, get_settings

_SCHEMA = """
CREATE TABLE IF NOT EXISTS outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canal TEXT NOT NULL,
    destinatario TEXT NOT NULL,
    mensagem TEXT NOT NULL,
    criado_em TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'enviado'
)
"""


class OfflineMessenger:
    """Caixa de saída local (SQLite) para mensagens enviadas."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(_SCHEMA)
            conn.commit()

    def enviar(self, destinatario: str, mensagem: str, canal: str = "local") -> dict:
        if not destinatario or not mensagem:
            raise ValueError("destinatario e mensagem são obrigatórios")
        agora = datetime.now(timezone.utc).isoformat()
        with closing(sqlite3.connect(self.db_path)) as conn:
            cur = conn.execute(
                "INSERT INTO outbox (canal, destinatario, mensagem, criado_em) VALUES (?, ?, ?, ?)",
                (canal, destinatario, mensagem, agora),
            )
            conn.commit()
            msg_id = cur.lastrowid
        return {
            "id": msg_id,
            "canal": canal,
            "destinatario": destinatario,
            "mensagem": mensagem,
            "criado_em": agora,
            "status": "enviado",
        }

    def listar(self, limite: int = 10) -> list[dict]:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT id, canal, destinatario, mensagem, criado_em, status"
                " FROM outbox ORDER BY id DESC LIMIT ?",
                (int(limite),),
            ).fetchall()
        return [dict(r) for r in rows]


def get_messenger(settings: Settings | None = None) -> OfflineMessenger:
    s = settings or get_settings()
    return OfflineMessenger(s.messenger_db_file)


def enviar_mensagem_offline(destinatario: str, mensagem: str) -> dict:
    """Envia uma mensagem pelo mensageiro offline local (sempre disponível).

    A mensagem é gravada na caixa de saída local e pode ser conferida com
    listar_mensagens_enviadas. Use para resumos e avisos quando não houver Slack.

    Args:
        destinatario: Quem recebe (nome, e-mail ou canal, ex.: "clara").
        mensagem: Texto da mensagem.
    """
    return get_messenger().enviar(destinatario, mensagem)


def listar_mensagens_enviadas(limite: int = 10) -> list[dict]:
    """Lista as últimas mensagens enviadas pelo mensageiro offline.

    Args:
        limite: Quantas mensagens listar (padrão 10).
    """
    return get_messenger().listar(limite)
