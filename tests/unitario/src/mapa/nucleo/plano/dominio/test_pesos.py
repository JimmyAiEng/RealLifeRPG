"""Conferência e divisão dos pesos das linhas."""

from datetime import date
from decimal import Decimal
from fractions import Fraction

import pytest

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio import pesos
from mapa.nucleo.plano.dominio.plano import Indicador, Linha, Metrica, Objetivo, Plano, indicadores_dos

LINHAS = {1: "Carreira", 2: "Pessoal"}


def metrica(identificador: int) -> Metrica:
    return Metrica(identificador, date(2027, 1, 1), date(2027, 6, 30), Decimal(1))


def indicador(identificador: int, metricas: list[Metrica]) -> Indicador:
    return Indicador(identificador, "Cafés", "Cafés", "contagem", None, None, metricas)


def test_divide_por_igual_sem_arredondar() -> None:
    primeiro = Objetivo(1, "A", "A", [indicador(1, [metrica(1), metrica(2)]), indicador(2, [])])
    segundo = Objetivo(2, "B", "B", [indicador(3, [metrica(3)]), indicador(4, [metrica(4)])])
    plano = Plano(1, 2027, [Linha(1, "Carreira", "C", [primeiro, segundo], Decimal(100))])

    linha = pesos.dividir(plano).linhas[0]

    indicadores = [item for objetivo in linha.objetivos for item in objetivo.indicadores]
    assert linha.peso == Decimal(100)
    assert [item.peso for item in indicadores] == [50, None, 25, 25]
    assert [item.peso for item in indicadores[0].metricas] == [25, 25]
    assert indicadores[2].metricas[0].peso == 25


def test_intermediarios_dividem_a_parte_do_objetivo_final() -> None:
    primeira_etapa = Objetivo(3, "C", "C", [indicador(3, [metrica(3)])])
    etapa = Objetivo(2, "B", "B", [indicador(2, [metrica(2)])], [primeira_etapa])
    final = Objetivo(1, "A", "A", [indicador(1, [metrica(1)])], [etapa])
    outro_final = Objetivo(4, "D", "D", [indicador(4, [metrica(4)])])
    sem_metrica = Objetivo(5, "E", "E", [indicador(5, [])])
    linha = Linha(1, "Carreira", "C", [final, outro_final, sem_metrica], Decimal(100))

    (dividida,) = pesos.dividir(Plano(1, 2027, [linha])).linhas

    sexto = Fraction(50, 3)
    assert [item.peso for item in indicadores_dos(dividida.objetivos)] == [sexto, sexto, sexto, 50, None]


def test_objetivo_final_sem_metrica_conta_pela_etapa() -> None:
    etapa = Objetivo(2, "B", "B", [indicador(2, [metrica(2)])])
    final = Objetivo(1, "A", "A", [], [etapa])
    linha = Linha(1, "Carreira", "C", [final], Decimal(100))

    (dividida,) = pesos.dividir(Plano(1, 2027, [linha])).linhas

    assert [item.peso for item in indicadores_dos(dividida.objetivos)] == [100]


def test_linha_sem_peso_ou_sem_indicador_nao_divide() -> None:
    com_indicador = Objetivo(1, "A", "A", [indicador(1, [metrica(1)])])
    linhas = [Linha(1, "Carreira", "C", [com_indicador]), Linha(2, "Pessoal", "P", [], Decimal(50))]

    sem_peso, sem_indicador = pesos.dividir(Plano(1, 2027, linhas)).linhas

    assert sem_peso.objetivos[0].indicadores[0].peso is None
    assert sem_peso.objetivos[0].indicadores[0].metricas[0].peso is None
    assert sem_indicador.peso == Decimal(50)


def test_chaves_texto_viram_id() -> None:
    conferidos = pesos.conferir({"2": 29.5, "1": 70.5}, 1, LINHAS)

    assert conferidos == {1: Decimal("70.5"), 2: Decimal("29.5")}


@pytest.mark.parametrize(
    ("informados", "mensagem"),
    [
        (None, "Faltam os pesos. Informe o campo pesos com o peso de cada linha."),
        ([70, 30], "Os pesos precisam ser pares de linha e peso. Informe o ID de cada linha e o peso dela."),
        ({"um": 100}, "A chave um não é um ID de linha. Use o ID de cada linha como chave dos pesos."),
        ({"-1": 100}, "A chave -1 não é um ID de linha. Use o ID de cada linha como chave dos pesos."),
        ({"1": 70, "01": 30}, "A linha 1 aparece mais de uma vez nos pesos. Informe um peso por linha."),
        ({"1": 70, "2": 30, "9": 1}, "A linha 9 não é do plano 1. Informe só linhas desse plano."),
        ({"1": 100}, "Falta o peso da linha 2, Pessoal. Informe o peso de todas as linhas."),
        (
            {"1": "70", "2": 30},
            "O peso da linha 1, Carreira, precisa ser um número. Informe o peso como número.",
        ),
        (
            {"1": True, "2": 30},
            "O peso da linha 1, Carreira, precisa ser um número. Informe o peso como número.",
        ),
        (
            {"1": 70, "2": float("nan")},
            "O peso da linha 2, Pessoal, precisa ser um número. Informe o peso como número.",
        ),
        (
            {"1": 130, "2": -30},
            "O peso da linha 2, Pessoal, precisa ser maior que zero. Informe outro peso ou remova a linha.",
        ),
        ({"1": 70.25, "2": 30}, "O peso aceita até uma casa decimal. Corrija o peso da linha 1."),
        ({"1": 70, "2": 25}, "Os pesos somam 95%. Faltam 5% para chegar a 100%."),
        ({"1": 70, "2": 32.5}, "Os pesos somam 102,5%. Sobram 2,5% acima de 100%."),
    ],
)
def test_pesos_recusados(informados: object, mensagem: str) -> None:
    with pytest.raises(ErroDoMapa) as recusa:
        pesos.conferir(informados, 1, LINHAS)

    assert f"{recusa.value.o_que_faltou} {recusa.value.como_corrigir}" == mensagem
