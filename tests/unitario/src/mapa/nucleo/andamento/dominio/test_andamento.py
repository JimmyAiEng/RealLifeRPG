"""Grupos, avanço e atrasos do andamento, com o plano da história."""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from fractions import Fraction
from typing import Any

import pytest

from mapa.nucleo.andamento.dominio import andamento
from mapa.nucleo.plano.dominio import pesos
from mapa.nucleo.plano.dominio.plano import Indicador, Linha, Metrica, Objetivo, Plano
from mapa.nucleo.registro.dominio.progresso import Registro

PRIMEIRO_SEMESTRE = (date(2027, 1, 1), date(2027, 6, 30))
SEGUNDO_SEMESTRE = (date(2027, 7, 1), date(2027, 12, 31))

Envios = list[tuple[int, str, str]]

DO_PRIMEIRO_SEMESTRE: Envios = [
    (1, "2027-03-15", "9"),
    (1, "2027-06-20", "3"),
    (2, "2027-05-10", "1"),
    (3, "2027-05-20", "3"),
    (5, "2027-02-10", "89"),
    (5, "2027-06-10", "87"),
    (6, "2027-02-10", "1"),
    (6, "2027-05-15", "5"),
    (7, "2027-06-05", "3"),
    (8, "2027-04-10", "1"),
]
DE_AGOSTO: Envios = [(1, "2027-08-12", "3"), (5, "2027-08-20", "83.5")]
ATE_AGOSTO = DO_PRIMEIRO_SEMESTRE + DE_AGOSTO


def indicador(numero: int, nome: str, alvos: tuple[int, int], direcao: str | None = None) -> Indicador:
    metricas = [
        Metrica(2 * numero - 1 + semestre, *periodo, Decimal(alvos[semestre]))
        for semestre, periodo in enumerate((PRIMEIRO_SEMESTRE, SEGUNDO_SEMESTRE))
    ]
    tipo = "medida" if direcao else "contagem"
    return Indicador(numero, nome, nome, tipo, None, direcao, metricas)


def linha(numero: int, nome: str, peso: int | None, indicadores: list[Indicador]) -> Linha:
    objetivo = Objetivo(numero, nome, nome, indicadores)
    return Linha(numero, nome, nome, [objetivo], None if peso is None else Decimal(peso))


HISTORIA = pesos.dividir(
    Plano(
        1,
        2027,
        [
            linha(
                2,
                "Pessoal",
                30,
                [
                    indicador(5, "Peso", (85, 80), "menor"),
                    indicador(6, "Barras seguidas", (5, 10), "maior"),
                    indicador(7, "Livros lidos", (6, 6)),
                    indicador(8, "Viagens curtas", (1, 1)),
                ],
            ),
            linha(
                1,
                "Carreira",
                70,
                [
                    indicador(1, "Cafés", (12, 12)),
                    indicador(2, "Eventos", (2, 2)),
                    indicador(3, "Simulados", (3, 3)),
                    indicador(4, "Certificações", (1, 1)),
                    Indicador(9, "Palestras", "Palestras", "contagem", None, None),
                ],
            ),
            linha(3, "Estudos", None, [indicador(10, "Cursos", (1, 1))]),
        ],
    )
)


def registros(envios: Envios) -> Mapping[int, list[Registro]]:
    por_indicador: dict[int, list[Registro]] = {}
    for numero, (dono, data, valor) in enumerate(envios, start=1):
        por_indicador.setdefault(dono, []).append(Registro(numero, date.fromisoformat(data), Decimal(valor)))
    return por_indicador


def no_ano(hoje: str, envios: Envios) -> dict[str, Any]:
    return andamento.ano(HISTORIA, registros(envios), date.fromisoformat(hoje))


def no_periodo(inicio: str, fim: str, hoje: str, envios: Envios) -> dict[str, Any]:
    return andamento.periodo(
        HISTORIA,
        registros(envios),
        date.fromisoformat(inicio),
        date.fromisoformat(fim),
        date.fromisoformat(hoje),
    )


def atrasadas(visao: dict[str, Any]) -> list[int]:
    return [atraso["metrica"] for atraso in visao["atrasos"]]


def grupo(peso: str, conquistado: str) -> dict[str, str]:
    return {"peso": peso, "conquistado": conquistado}


def test_o_ano_separa_o_que_encerrou_do_que_esta_em_andamento_por_linha() -> None:
    visao = no_ano("2027-08-31", ATE_AGOSTO)

    assert {chave: visao[chave] for chave in ("peso", "conquistado", "encerradas", "em_andamento")} == {
        "peso": "100%",
        "conquistado": "37,18%",
        "encerradas": grupo("50%", "33,12%"),
        "em_andamento": grupo("50%", "4,06%"),
    }
    assert visao["linhas"] == [
        {
            "id": 1,
            "nome": "Carreira",
            "peso": "70%",
            "conquistado": "24,06%",
            "encerradas": grupo("35%", "21,87%"),
            "em_andamento": grupo("35%", "2,18%"),
        },
        {
            "id": 2,
            "nome": "Pessoal",
            "peso": "30%",
            "conquistado": "13,12%",
            "encerradas": grupo("15%", "11,25%"),
            "em_andamento": grupo("15%", "1,87%"),
        },
    ]


@pytest.mark.parametrize(
    ("hoje", "encerradas", "em_andamento", "atrasos"),
    [
        ("2026-12-28", grupo("0%", "0%"), grupo("0%", "0%"), []),
        ("2027-01-01", grupo("0%", "0%"), grupo("50%", "0%"), []),
        ("2027-06-30", grupo("0%", "0%"), grupo("50%", "33,12%"), []),
        ("2027-07-01", grupo("50%", "33,12%"), grupo("50%", "0%"), [7, 3, 9, 13]),
    ],
)
def test_a_metrica_encerra_no_dia_seguinte_ao_fim_dela(
    hoje: str, encerradas: dict[str, str], em_andamento: dict[str, str], atrasos: list[int]
) -> None:
    visao = no_ano(hoje, DO_PRIMEIRO_SEMESTRE)

    assert visao["encerradas"] == encerradas
    assert visao["em_andamento"] == em_andamento
    assert atrasadas(visao) == atrasos


def test_o_atraso_diz_o_que_faltou_do_maior_para_o_menor() -> None:
    visao = no_ano("2027-07-10", DO_PRIMEIRO_SEMESTRE)

    inicio, fim = PRIMEIRO_SEMESTRE
    colunas = ("metrica", "indicador", "nome", "inicio", "fim", "atual", "alvo", "progresso", "faltou")
    esperados = [
        (7, 4, "Certificações", inicio, fim, Decimal(0), Decimal(1), "0%", "8,75%"),
        (3, 2, "Eventos", inicio, fim, Decimal(1), Decimal(2), "50%", "4,37%"),
        (9, 5, "Peso", inicio, fim, Decimal(87), Decimal(85), "50%", "1,87%"),
        (13, 7, "Livros lidos", inicio, fim, Decimal(3), Decimal(6), "50%", "1,87%"),
    ]
    assert visao["atrasos"] == [dict(zip(colunas, esperado, strict=True)) for esperado in esperados]


def test_sem_registros_o_semestre_inteiro_atrasa_e_a_medida_fica_sem_valor() -> None:
    visao = no_ano("2027-07-01", [])

    assert sorted(atrasadas(visao)) == [1, 3, 5, 7, 9, 11, 13, 15]
    assert [atraso["atual"] for atraso in visao["atrasos"] if atraso["metrica"] == 9] == [None]


@pytest.mark.parametrize(
    ("hoje", "envio", "encerradas", "em_andamento", "atrasos"),
    [
        ("2027-07-10", (4, "2027-06-15", "1"), "41,87%", "0%", [3, 9, 13]),
        ("2027-07-10", (2, "2027-07-08", "1"), "33,12%", "4,37%", [7, 3, 9, 13]),
        ("2027-07-10", (4, "2027-06-30", "0"), "33,12%", "0%", [7, 3, 9, 13]),
        ("2027-08-31", (5, "2027-06-25", "85"), "35%", "3,31%", [7, 3, 13]),
    ],
)
def test_so_um_fato_dentro_do_periodo_corrige_o_atraso(
    hoje: str, envio: tuple[int, str, str], encerradas: str, em_andamento: str, atrasos: list[int]
) -> None:
    envios = ATE_AGOSTO if hoje == "2027-08-31" else DO_PRIMEIRO_SEMESTRE

    visao = no_ano(hoje, [*envios, envio])

    assert visao["encerradas"]["conquistado"] == encerradas
    assert visao["em_andamento"]["conquistado"] == em_andamento
    assert atrasadas(visao) == atrasos


def test_o_ano_passado_tem_todas_as_metricas_encerradas() -> None:
    visao = no_ano("2028-01-05", ATE_AGOSTO)

    assert visao["encerradas"] == grupo("100%", "37,18%")
    assert visao["em_andamento"] == grupo("0%", "0%")
    assert atrasadas(visao) == [7, 4, 6, 8, 2, 3, 12, 14, 16, 9, 13, 10]


@pytest.mark.parametrize(
    ("datas", "avancos", "encerradas", "atrasos"),
    [
        (("2027-08-01", "2027-08-31", "2027-08-31"), ["4,06%", "2,18%", "1,87%"], grupo("0%", "0%"), []),
        (
            ("2027-04-01", "2027-06-30", "2027-08-31"),
            ["26,56%", "15,31%", "11,25%"],
            grupo("50%", "33,12%"),
            [7, 3, 9, 13],
        ),
        (
            ("2027-06-15", "2027-07-15", "2027-08-31"),
            ["2,18%", "2,18%", "0%"],
            grupo("50%", "33,12%"),
            [7, 3, 9, 13],
        ),
        (
            ("2027-06-30", "2027-06-30", "2027-07-01"),
            ["0%", "0%", "0%"],
            grupo("50%", "33,12%"),
            [7, 3, 9, 13],
        ),
        (("2027-06-01", "2027-06-30", "2027-06-30"), ["5,93%", "2,18%", "3,75%"], grupo("0%", "0%"), []),
        (("2027-08-01", "2027-08-31", "2028-01-05"), ["4,06%", "2,18%", "1,87%"], grupo("0%", "0%"), []),
    ],
)
def test_o_periodo_mostra_o_avanco_e_o_que_terminou_nele(
    datas: tuple[str, str, str], avancos: list[str], encerradas: dict[str, str], atrasos: list[int]
) -> None:
    visao = no_periodo(*datas, ATE_AGOSTO)

    assert [visao["avanco"], *(cada["avanco"] for cada in visao["linhas"])] == avancos
    assert visao["encerradas"] == encerradas
    assert atrasadas(visao) == atrasos


def test_o_periodo_em_curso_conta_so_ate_hoje() -> None:
    envios = [*DO_PRIMEIRO_SEMESTRE, (1, "2027-08-12", "3"), (1, "2027-08-20", "3")]

    visao = no_periodo("2027-08-01", "2027-08-31", "2027-08-15", envios)

    assert visao["avanco"] == "2,18%"
    assert visao["linhas"] == [
        {"id": 1, "nome": "Carreira", "peso": "70%", "avanco": "2,18%", "encerradas": grupo("0%", "0%")},
        {"id": 2, "nome": "Pessoal", "peso": "30%", "avanco": "0%", "encerradas": grupo("0%", "0%")},
    ]


def test_uma_medida_que_piora_da_avanco_negativo() -> None:
    visao = no_periodo("2027-09-01", "2027-09-30", "2027-09-30", [*ATE_AGOSTO, (5, "2027-09-15", "85.25")])

    assert [visao["avanco"], *(cada["avanco"] for cada in visao["linhas"])] == ["-0,93%", "0%", "-0,93%"]


@pytest.mark.parametrize(
    ("hoje", "progresso", "esperada"),
    [
        ("2026-12-31", Fraction(1), "ainda não começou"),
        ("2027-01-01", Fraction(0), "em andamento"),
        ("2027-03-01", Fraction(1), "alcançada"),
        ("2027-06-30", Fraction(1, 2), "em andamento"),
        ("2027-07-01", Fraction(1, 2), "atrasada"),
        ("2027-07-01", Fraction(1), "alcançada"),
    ],
)
def test_situacao_da_metrica(hoje: str, progresso: Fraction, esperada: str) -> None:
    metrica = Metrica(1, *PRIMEIRO_SEMESTRE, Decimal(1))

    assert andamento.situacao(metrica, progresso, date.fromisoformat(hoje)) == esperada


def test_o_item_soma_o_peso_e_o_conquistado_das_metricas_abaixo() -> None:
    pessoal, carreira, _ = HISTORIA.linhas
    hoje = date(2027, 7, 10)
    enviados = registros(DO_PRIMEIRO_SEMESTRE)
    da_linha = [cada for objetivo in carreira.objetivos for cada in objetivo.indicadores]
    peso_corporal = pessoal.objetivos[0].indicadores[0]

    assert andamento.dos_indicadores(da_linha, enviados, hoje) == grupo("70%", "21,87%")
    assert andamento.dos_indicadores([peso_corporal], enviados, hoje) == grupo("7,5%", "1,87%")
    assert andamento.da_metrica(peso_corporal, peso_corporal.metricas[0], enviados, hoje) == {
        "atual": Decimal(87),
        "progresso": "50%",
        "situacao": "atrasada",
        "peso": "3,75%",
        "conquistado": "1,87%",
    }


def test_item_sem_peso_nao_tem_peso_nem_conquistado() -> None:
    estudos = HISTORIA.linhas[2].objetivos[0].indicadores
    hoje = date(2027, 7, 10)

    assert andamento.dos_indicadores(estudos, {}, hoje) == {"peso": None, "conquistado": None}
    assert andamento.da_metrica(estudos[0], estudos[0].metricas[0], {}, hoje)["conquistado"] is None


def test_sem_andamento_so_o_peso_aparece() -> None:
    cafes = HISTORIA.linhas[1].objetivos[0].indicadores[0]
    hoje = date(2027, 7, 10)

    assert andamento.dos_indicadores([cafes], None, hoje) == {"peso": "17,5%", "conquistado": None}
    assert andamento.da_metrica(cafes, cafes.metricas[0], None, hoje) == {
        "atual": None,
        "progresso": None,
        "situacao": None,
        "peso": "8,75%",
        "conquistado": None,
    }
