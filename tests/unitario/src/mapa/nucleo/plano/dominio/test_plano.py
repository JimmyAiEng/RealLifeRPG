"""Estado do plano, métricas encerradas e o que falta para concluir."""

from datetime import date
from decimal import Decimal

import pytest

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.plano import (
    Indicador,
    Linha,
    Metrica,
    Objetivo,
    Plano,
    estado,
    exigir_aberto,
    exigir_montagem,
    exigir_nenhum_valendo,
    faltas_por_item,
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


def test_plano_em_montagem_aceita_mudanca_ate_31_de_dezembro() -> None:
    exigir_montagem(1, 2027, date(2027, 12, 31), concluido=False)


@pytest.mark.parametrize("concluido", [False, True])
def test_plano_encerrado_recusa_mudanca_em_1_de_janeiro(concluido: bool) -> None:
    hoje = date(2028, 1, 1)

    with pytest.raises(ErroDoMapa, match="de 2027, foi encerrado no fim do ano"):
        exigir_montagem(1, 2027, hoje, concluido)


def test_plano_valendo_impede_concluir_outro_ate_31_de_dezembro() -> None:
    planos = [(1, 2027, True), (2, 2028, False)]
    hoje = date(2027, 12, 31)

    with pytest.raises(ErroDoMapa, match="Conclua o plano 2 a partir de 01/01/2028"):
        exigir_nenhum_valendo(2, planos, hoje)


def test_plano_de_ano_anterior_ao_que_vale_nao_pode_mais_ser_concluido() -> None:
    planos = [(1, 2028, True), (2, 2027, False)]
    hoje = date(2026, 12, 29)

    with pytest.raises(ErroDoMapa, match="não pode mais ser concluído"):
        exigir_nenhum_valendo(2, planos, hoje)


def test_plano_encerrado_nao_impede_concluir_outro() -> None:
    exigir_nenhum_valendo(2, [(1, 2027, True), (2, 2028, False)], date(2028, 1, 1))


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


@pytest.mark.parametrize("pesos", [[Decimal(100), None], [Decimal(70)]])
def test_linha_nova_sem_peso_ou_linha_removida_deixam_os_pesos_por_definir(
    pesos: list[Decimal | None],
) -> None:
    completo = plano_com([Metrica(1, date(2027, 1, 1), date(2027, 6, 30), Decimal(1))])
    objetivos = completo.linhas[0].objetivos
    linhas = [
        Linha(numero, f"Linha {numero}", "Linha", objetivos, peso)
        for numero, peso in enumerate(pesos, start=1)
    ]

    assert o_que_falta(Plano(1, 2027, linhas)) == ["Definir os pesos das linhas."]


@pytest.mark.parametrize("hoje", [date(2026, 12, 29), date(2027, 12, 31)])
def test_plano_nao_encerrado_aceita_mudanca(hoje: date) -> None:
    exigir_aberto(1, 2027, hoje)


def test_plano_encerrado_nao_esta_aberto() -> None:
    with pytest.raises(ErroDoMapa, match="de 2027, foi encerrado no fim do ano"):
        exigir_aberto(1, 2027, date(2028, 1, 1))


def test_o_que_falta_diz_de_que_item_e_cada_mensagem() -> None:
    sem_metrica = Indicador(7, "Palestras", "Palestras", "contagem", None, None)
    objetivos = [Objetivo(5, "Networking", "Networking", [sem_metrica]), Objetivo(6, "Voz", "Voz")]
    plano = Plano(3, 2027, [Linha(4, "Carreira", "Carreira", objetivos), Linha(8, "Lazer", "Lazer")])

    faltas = faltas_por_item(plano)

    assert [(item, identificador) for item, identificador, _ in faltas] == [
        ("linha", 8),
        ("objetivo", 6),
        ("indicador", 7),
        ("plano", 3),
    ]
    assert [mensagem for *_, mensagem in faltas] == o_que_falta(plano)


def test_plano_sem_linha_falta_no_proprio_plano() -> None:
    assert [(item, identificador) for item, identificador, _ in faltas_por_item(Plano(3, 2027, []))] == [
        ("plano", 3),
        ("plano", 3),
    ]
