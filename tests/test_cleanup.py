"""Regressão: bancos SQLite temporários precisam ser liberados.

No Windows um arquivo aberto não pode ser apagado: sem fechar as conexões,
o TemporaryDirectory falha no cleanup com PermissionError (WinError 32).
Este teste reproduz o fluxo do `--demo` e falha se um handle ficar aberto.
"""

import tempfile
from pathlib import Path

from app.db import PortfolioStore
from app.tools.messaging import OfflineMessenger


def test_bancos_temporarios_liberam_os_arquivos():
    with tempfile.TemporaryDirectory() as tmp:
        store = PortfolioStore(Path(tmp) / "portfolio.db")
        store.adicionar("PETR4", 10, 38.5)
        assert store.valor_total()["total_custo"] == 385.0
        store.fechar()

        messenger = OfflineMessenger(Path(tmp) / "messenger.db")
        messenger.enviar("teste", "mensagem de regressão")
        assert len(messenger.listar()) == 1

    # No Windows, se algum handle ficou aberto, o cleanup acima já teria
    # estourado PermissionError antes desta linha.
    assert not Path(tmp).exists()
