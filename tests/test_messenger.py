"""Testes do mensageiro offline — sem LLM, sem rede."""

import pytest

from app.tools.messaging import OfflineMessenger


@pytest.fixture()
def messenger(tmp_path):
    return OfflineMessenger(tmp_path / "messenger.db")


def test_enviar_e_listar(messenger):
    msg = messenger.enviar("clara", "Olá, resumo de teste")
    assert msg["status"] == "enviado"
    assert msg["destinatario"] == "clara"
    lista = messenger.listar()
    assert len(lista) == 1
    assert lista[0]["mensagem"] == "Olá, resumo de teste"


def test_listar_respeita_limite(messenger):
    for i in range(5):
        messenger.enviar("clara", f"msg {i}")
    assert len(messenger.listar(limite=2)) == 2
    assert len(messenger.listar()) == 5


def test_enviar_sem_destinatario_erro(messenger):
    with pytest.raises(ValueError):
        messenger.enviar("", "sem destinatário")


def test_enviar_sem_mensagem_erro(messenger):
    with pytest.raises(ValueError):
        messenger.enviar("clara", "")
