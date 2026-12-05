"""Tools customizadas em Python puro (funções com docstring = tools do Agno).

Evolução do `celsius_to_fh` dos exercícios da Clara: agora com type hints,
validação e mais duas ferramentas de cálculo financeiro. Funções puras, sem
rede e sem LLM — por isso são testáveis com pytest (tests/test_custom_tools.py).
"""


def celsius_para_fahrenheit(temp_celsius: float) -> float:
    """Converte uma temperatura em graus Celsius para Fahrenheit.

    Args:
        temp_celsius: Temperatura em graus Celsius.

    Returns:
        Temperatura convertida em graus Fahrenheit.
    """
    return (float(temp_celsius) * 9 / 5) + 32


def calcular_variacao_percentual(valor_inicial: float, valor_final: float) -> float:
    """Calcula a variação percentual entre dois valores.

    Args:
        valor_inicial: Valor de referência (não pode ser zero).
        valor_final: Valor final a comparar.

    Returns:
        Variação em %, arredondada para 2 casas. Ex.: 100 -> 110 retorna 10.0.
    """
    valor_inicial = float(valor_inicial)
    if valor_inicial == 0:
        raise ValueError("valor_inicial não pode ser zero")
    return round(((float(valor_final) - valor_inicial) / valor_inicial) * 100, 2)


def calcular_juros_compostos(
    valor_inicial: float, taxa_mensal_percentual: float, meses: int
) -> float:
    """Calcula o montante com juros compostos.

    Args:
        valor_inicial: Capital inicial.
        taxa_mensal_percentual: Taxa de juros ao mês, em % (ex.: 1.0 = 1% a.m.).
        meses: Número de meses.

    Returns:
        Montante final, arredondado para 2 casas.
    """
    if meses < 0:
        raise ValueError("meses não pode ser negativo")
    montante = float(valor_inicial) * (1 + float(taxa_mensal_percentual) / 100) ** int(meses)
    return round(montante, 2)
