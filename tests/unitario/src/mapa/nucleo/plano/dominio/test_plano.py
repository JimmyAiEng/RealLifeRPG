"""Estado do plano, métricas encerradas e o que falta para concluir."""

from datetime import date
from decimal import Decimal

import pytest

from mapa.nucleo.plano.dominio.plano import (
    Indicador,
    Linha,
    Metrica,
    Objetivo,
    Plano,
    estado,
    metricas_encerradas,
    o_que_falta,
)


def plano_com(metricas: list[Metrica]) -> Plano:
    indicador = Indicador(1, "Cafés", "Cafés", "contagem", None, None, metricas)
    objetivo = Objetivo(1, "Networking", "Networking", [indicador])
    return Plano(1, 2027, [Linha(1, "Carreira", "Carreira", [objetivo], Decimal(100))])


@pytest.mark.parametrize(
    ("hoje", "concluido", "esperado"),
    [
        (date(2026, 12, 29), False, "em montagem"),
        (date(2026, 12, 29), True, "valendo"),
        (date(2027, 12, 31), True, "valendo"),
        (date(2028, 1, 1), True, "encerrado"),
        (date(2028, 1, 1), False, "encerrado"),
    ],
)
def test_estado(hoje: date, concluido: bool, esperado: str) -> None:
    assert estado(2027, hoje, concluido) == esperado


def test_encerradas_sao_as_que_terminaram_antes_de_hoje_em_ordem_de_id() -> None:
    plano = plano_com(
        [
            Metrica(3, date(2027, 1, 1), date(2027, 3, 31), Decimal(1)),
            Metrica(2, date(2027, 1, 1), date(2027, 6, 30), Decimal(1)),
            Metrica(1, date(2027, 1, 1), date(2027, 2, 28), Decimal(1)),
        ]
    )

    assert metricas_encerradas(plano, date(2027, 6, 30)) == [1, 3]


def test_plano_completo_nao_tem_o_que_falta() -> None:
    plano = plano_com([Metrica(1, date(2027, 1, 1), date(2027, 6, 30), Decimal(1))])

    assert o_que_falta(plano) == []
