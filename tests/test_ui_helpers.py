"""Testes das funções puras da UI — sem servidor, sem rede, sem LLM."""

from app.ui import (
    _erro_para_usuario,
    _parse_tickers,
    _pills_html,
    _simbolo_yahoo,
    brl,
    pct,
    status_md,
    ui_nova_conversa,
)


def test_parse_tickers_aceita_virgula_espaco_e_ponto_e_virgula():
    assert _parse_tickers("PETR4, VALE3;itub4  bbAS3") == [
        "PETR4",
        "VALE3",
        "ITUB4",
        "BBAS3",
    ]
    assert _parse_tickers("   ") == []


def test_simbolo_yahoo_adiciona_sa_so_na_b3():
    assert _simbolo_yahoo("PETR4") == "PETR4.SA"
    assert _simbolo_yahoo("VALE3") == "VALE3.SA"
    assert _simbolo_yahoo("B3SA3") == "B3SA3.SA"
    assert _simbolo_yahoo("AAPL") == "AAPL"
    assert _simbolo_yahoo("^BVSP") == "^BVSP"
    assert _simbolo_yahoo("PETR4.SA") == "PETR4.SA"


def test_formato_brl():
    assert brl(1126.83) == "R$ 1.126,83"
    assert brl(0) == "R$ 0,00"
    assert brl(-12.5) == "-R$ 12,50"


def test_formato_percentual_com_sinal():
    assert pct(1.234) == "+1,23%"
    assert pct(-0.45) == "-0,45%"
    assert pct(0) == "0,00%"


def test_status_md_preserva_barras_do_caminho_windows():
    # Sem code span, o Markdown do Gradio come as barras de C:\Users\...
    linha = [l for l in status_md().splitlines() if "banco Agno" in l][0]
    assert linha.count("`") == 2
    assert "\\" in linha


def test_pills_nao_expoem_chaves():
    html = _pills_html()
    assert "Modelo" in html
    assert "tvly-" not in html
    assert "gsk_" not in html
    assert "sk-" not in html


def test_nova_conversa_gera_id_e_mensagem_de_boas_vindas():
    sessao, historico = ui_nova_conversa()
    assert sessao.startswith("ui-")
    assert len(historico) == 1
    assert historico[0]["role"] == "assistant"
    assert "equipe financeira" in historico[0]["content"].lower()


_ERRO_COTA = (
    '{"error":{"message":"Rate limit reached for model `openai/gpt-oss-20b` '
    'in organization `org_x` service tier `on_demand` on requests per day '
    '(RPD): Limit 100, Used 100, Requested 1. Please try again in 14m24s.",'
    '"type":"requests","code":"rate_limit_exceeded"}}'
)


def test_erro_de_cota_explica_sem_mostrar_json_cru():
    texto = _erro_para_usuario(_ERRO_COTA)
    assert "cota" in texto.lower()
    assert "openai/gpt-oss-20b" in texto
    assert "14m24s" in texto
    assert "Carteira" in texto and "Mercado" in texto
    assert '"error"' not in texto


def test_erro_generico_mostra_a_mensagem_do_provedor():
    texto = _erro_para_usuario('{"error":{"message":"invalid api key"}}')
    assert "invalid api key" in texto
    assert "Não consegui responder" in texto


def test_erro_com_texto_puro_nao_quebra():
    assert "conexão recusada" in _erro_para_usuario("conexão recusada")
    assert "não retornou detalhes" in _erro_para_usuario("")


class _Chunk:
    def __init__(self, event: str, content: str) -> None:
        self.event = event
        self.content = content


class _FakeTeam:
    def __init__(self, *chunks) -> None:
        self._chunks = chunks

    def run(self, *args, **kwargs):
        yield from self._chunks


def _ui_sem_chave(monkeypatch):
    import app.ui as ui
    from types import SimpleNamespace

    monkeypatch.setattr(ui, "get_settings", lambda: SimpleNamespace(llm_available=True))
    return ui


def test_stream_surte_erro_de_cota_em_vez_de_dizer_que_nao_retornou(monkeypatch):
    ui = _ui_sem_chave(monkeypatch)
    monkeypatch.setattr(
        ui, "_get_team", lambda: _FakeTeam(_Chunk("TeamRunError", _ERRO_COTA))
    )
    historico, _ = list(ui.responder_chat_stream("cotação", [], "sid"))[-1]
    texto = historico[-1]["content"]
    assert "cota" in texto.lower()
    assert "openai/gpt-oss-20b" in texto
    assert "não retornou conteúdo" not in texto.lower()


def test_stream_mostra_o_texto_dos_eventos_de_conteudo(monkeypatch):
    ui = _ui_sem_chave(monkeypatch)
    monkeypatch.setattr(
        ui,
        "_get_team",
        lambda: _FakeTeam(
            _Chunk("TeamRunContent", "R$ 39,04"),
            _Chunk("TeamRunCompleted", "R$ 39,04"),
        ),
    )
    historico, _ = list(ui.responder_chat_stream("cotação", [], "sid"))[-1]
    assert historico[-1]["content"] == "R$ 39,04"
