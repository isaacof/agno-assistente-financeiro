"""Testes das tools customizadas — sem LLM, sem rede."""

import pytest

from app.tools.custom import (
    calcular_juros_compostos,
    calcular_variacao_percentual,
    celsius_para_fahrenheit,
)


def test_celsius_para_fahrenheit():
    assert celsius_para_fahrenheit(0) == 32.0
    assert celsius_para_fahrenheit(100) == 212.0
    assert celsius_para_fahrenheit(25) == 77.0
    assert celsius_para_fahrenheit(-40) == -40.0


def test_calcular_variacao_percentual():
    assert calcular_variacao_percentual(100, 110) == 10.0
    assert calcular_variacao_percentual(100, 90) == -10.0
    assert calcular_variacao_percentual(50, 75) == 50.0


def test_variacao_zero_inicial_erro():
    with pytest.raises(ValueError):
        calcular_variacao_percentual(0, 10)


def test_juros_compostos():
    assert calcular_juros_compostos(1000, 0, 12) == 1000.0
    assert calcular_juros_compostos(1000, 10, 1) == 1100.0
    assert calcular_juros_compostos(1000, 1.0, 12) == pytest.approx(1126.83, abs=0.01)


def test_juros_meses_negativos_erro():
    with pytest.raises(ValueError):
        calcular_juros_compostos(1000, 1.0, -1)
