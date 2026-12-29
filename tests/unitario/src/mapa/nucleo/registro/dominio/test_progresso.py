"""Valor atual, ponto de partida e progresso de uma métrica."""

from datetime import date
from decimal import Decimal
from fractions import Fraction

import pytest

from mapa.nucleo.plano.dominio.plano import Metrica
from mapa.nucleo.registro.dominio import progresso
from mapa.nucleo.registro.dominio.progresso import Progresso, Registro

PRIMEIRO_SEMESTRE = (date(2027, 1, 1), date(2027, 6, 30))
SEGUNDO_SEMESTRE = (date(2027, 7, 1), date(2027, 12, 31))


def metrica(alvo: str, periodo: tuple[date, date] = PRIMEIRO_SEMESTRE) -> Metrica:
    return Metrica(9, *periodo, Decimal(alvo))


def registros(*envios: tuple[str, str]) -> list[Registro]:
    return [
        Registro(numero, date.fromisoformat(data), Decimal(valor))
        for numero, (data, valor) in enumerate(envios, start=1)
    ]


@pytest.mark.parametrize(
    ("envios", "atual", "fracao"),
    [
        ([], "0", Fraction(0)),
        ([("2027-02-09", "1")], "1", Fraction(1, 12)),
        ([("2027-01-01", "2"), ("2027-06-30", "4")], "6", Fraction(1, 2)),
        ([("2026-12-31", "3"), ("2027-07-01", "3")], "0", Fraction(0)),
        ([("2027-02-09", "20")], "20", Fraction(1)),
    ],
)
def test_contagem_soma_os_registros_do_periodo(
    envios: list[tuple[str, str]], atual: str, fracao: Fraction
) -> None:
    calculado = progresso.calcular(registros(*envios), metrica("12"), "contagem", None)
    assert calculado == Progresso(Decimal(atual), fracao)


@pytest.mark.parametrize(
    ("envios", "direcao", "alvo", "atual", "fracao"),
    [
        ([("2027-02-10", "89"), ("2027-04-20", "87")], "menor", "85", "87", Fraction(1, 2)),
        ([("2027-02-10", "1"), ("2027-04-20", "3")], "maior", "5", "3", Fraction(1, 2)),
        ([("2027-06-10", "86"), ("2027-06-01", "85.5")], "menor", "85", "86", Fraction(0)),
        (
            [("2027-02-10", "89"), ("2027-04-20", "86"), ("2027-04-20", "87")],
            "menor",
            "85",
            "87",
            Fraction(1, 2),
        ),
        ([("2027-02-10", "89"), ("2027-04-20", "91")], "menor", "85", "91", Fraction(0)),
        ([("2027-02-10", "84")], "menor", "85", "84", Fraction(1)),
        ([("2027-02-10", "85")], "menor", "85", "85", Fraction(1)),
        ([("2027-02-10", "5")], "maior", "5", "5", Fraction(1)),
        ([("2027-02-10", "84"), ("2027-04-20", "86")], "menor", "85", "86", Fraction(0)),
        ([("2027-02-10", "6"), ("2027-04-20", "4")], "maior", "5", "4", Fraction(0)),
        (
            [("2027-02-10", "89"), ("2027-04-20", "87"), ("2027-01-05", "93")],
            "menor",
            "85",
            "87",
            Fraction(3, 4),
        ),
        ([("2027-02-10", "0"), ("2027-04-20", "-2.5")], "menor", "-10", "-2.5", Fraction(1, 4)),
        ([("2026-12-28", "89"), ("2027-01-10", "86")], "menor", "85", "86", Fraction(3, 4)),
        ([("2026-12-28", "84"), ("2027-01-10", "86")], "menor", "85", "86", Fraction(0)),
    ],
)
def test_medida_rende_pelo_caminho_desde_o_inicio(
    envios: list[tuple[str, str]], direcao: str, alvo: str, atual: str, fracao: Fraction
) -> None:
    calculado = progresso.calcular(registros(*envios), metrica(alvo), "medida", direcao)
    assert calculado == Progresso(Decimal(atual), fracao)


def test_medida_parte_do_ultimo_valor_anterior_ao_periodo() -> None:
    envios = registros(("2027-02-10", "89"), ("2027-06-10", "86"), ("2027-08-15", "83"))
    calculado = progresso.calcular(envios, metrica("80", SEGUNDO_SEMESTRE), "medida", "menor")
    assert calculado == Progresso(Decimal(83), Fraction(1, 2))


def test_medida_sem_registro_no_periodo_nao_tem_atual_mesmo_ja_no_alvo() -> None:
    envios = registros(("2027-06-10", "79"), ("2028-01-02", "79"))
    calculado = progresso.calcular(envios, metrica("80", SEGUNDO_SEMESTRE), "medida", "menor")
    assert calculado == Progresso(None, Fraction(0))


@pytest.mark.parametrize(
    ("fracao", "texto"),
    [
        (Fraction(0), "0%"),
        (Fraction(1, 20), "5%"),
        (Fraction(1, 2), "50%"),
        (Fraction(1, 12), "8,33%"),
        (Fraction(1, 6), "16,66%"),
        (Fraction(1, 8), "12,5%"),
        (Fraction(1, 2000), "0,05%"),
        (Fraction(99999, 100000), "99,99%"),
        (Fraction(1), "100%"),
        (Fraction(-9375, 1_000_000), "-0,93%"),
        (Fraction(-1, 40), "-2,5%"),
        (Fraction(-1, 100), "-1%"),
        (Fraction(-1, 2000), "-0,05%"),
        (Fraction(-1, 1_000_000), "0%"),
    ],
)
def test_texto_do_progresso_trunca_em_duas_casas(fracao: Fraction, texto: str) -> None:
    assert progresso.texto_do_progresso(fracao) == texto
