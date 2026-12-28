"""Criação e consulta do plano com o banco real."""

from collections.abc import Callable
from pathlib import Path

import pytest

from mapa.nucleo.banco import preparar_banco, revisao_atual, transacao_de_leitura
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.aplicacao import consulta, montagem


def fixar_data(monkeypatch: pytest.MonkeyPatch, data: str) -> None:
    monkeypatch.setenv("MAPA_AGORA", f"{data}T12:00:00-03:00")


@pytest.fixture(autouse=True)
def banco_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    fixar_data(monkeypatch, "2026-12-29")
    preparar_banco()


def criar_plano_com_indicador() -> None:
    montagem.iniciar_plano(2027)
    montagem.definir_linha(1, "Carreira", "Desenvolvimento da carreira")
    montagem.definir_objetivo(1, "Aumentar networking", "Conhecer pessoas")
    montagem.definir_indicador(1, "Cafés", "Cafés tomados", "contagem", None, None)


def mensagem_da_recusa(comando: Callable[[], object]) -> str:
    with pytest.raises(ErroDoMapa) as recusa:
        comando()
    return f"{recusa.value.o_que_faltou} {recusa.value.como_corrigir}"


def revisao() -> int:
    with transacao_de_leitura() as conexao:
        return revisao_atual(conexao)


def test_ano_que_ja_terminou_nao_cria_plano() -> None:
    assert mensagem_da_recusa(lambda: montagem.iniciar_plano(2025)).startswith("O ano de 2025 já terminou.")
    assert mensagem_da_recusa(lambda: consulta.ver_plano(1)) == (
        "O plano 1 não existe. Crie o plano ou informe um ID existente."
    )
    assert revisao() == 0


def test_recusa_nao_muda_a_revisao() -> None:
    criar_plano_com_indicador()
    antes = revisao()
    mensagem_da_recusa(lambda: montagem.definir_linha(1, " carreira ", "Outra"))
    assert revisao() == antes


@pytest.mark.parametrize(
    ("comando", "mensagem"),
    [
        (
            lambda: montagem.definir_linha(1, " CARREIRA ", "Outra"),
            "O plano 1 já tem a linha Carreira, com o ID 1. Use outro nome ou corrija a linha 1.",
        ),
        (
            lambda: montagem.definir_objetivo(1, "aumentar NETWORKING", "Outro"),
            "A linha 1 já tem o objetivo Aumentar networking, com o ID 1. "
            "Use outro nome ou corrija o objetivo 1.",
        ),
        (
            lambda: montagem.definir_indicador(1, "CAFÉS", "Outro", "contagem", None, None),
            "O objetivo 1 já tem o indicador Cafés, com o ID 1. Use outro nome ou corrija o indicador 1.",
        ),
        (
            lambda: montagem.definir_indicador(1, "Aulas", "Aulas", "contagem", "horas", None),
            "Uma contagem não tem unidade. Remova o campo unidade ou use o tipo medida.",
        ),
        (
            lambda: montagem.definir_indicador(1, "Aulas", "Aulas", "contagem", None, "maior"),
            "Uma contagem não tem direção. Remova o campo direcao ou use o tipo medida.",
        ),
        (
            lambda: montagem.definir_indicador(1, "Peso", "Peso", "medida", None, "menor"),
            "Falta a unidade. Informe o campo unidade.",
        ),
    ],
)
def test_item_recusado(comando: Callable[[], object], mensagem: str) -> None:
    criar_plano_com_indicador()
    assert mensagem_da_recusa(comando) == mensagem


def test_mesmo_nome_em_lugares_diferentes_e_aceito() -> None:
    criar_plano_com_indicador()
    montagem.definir_linha(1, "Pessoal", "Vida")
    assert montagem.definir_objetivo(2, "Aumentar networking", "Conhecer pessoas") == 2


def test_periodos_sobrepostos_aparecem_juntos() -> None:
    criar_plano_com_indicador()
    montagem.definir_metrica(1, "2027-01-01", "2027-06-30", 12)
    montagem.definir_metrica(1, "2027-01-01", "2027-12-31", 22)
    metricas = consulta.ver_plano(1)["linhas"][0]["objetivos"][0]["indicadores"][0]["metricas"]
    assert [metrica["id"] for metrica in metricas] == [1, 2]


def test_indicador_sem_metrica_aparece_no_que_falta() -> None:
    criar_plano_com_indicador()
    assert consulta.ver_plano(1)["falta"] == [
        "O indicador 1, Cafés, não tem métrica. Defina uma métrica ou remova o indicador.",
        "Definir os pesos das linhas.",
    ]


def test_virada_do_ano_encerra_o_plano_e_libera_outro(monkeypatch: pytest.MonkeyPatch) -> None:
    montagem.iniciar_plano(2027)
    fixar_data(monkeypatch, "2027-12-31")
    assert consulta.ver_plano(1)["estado"] == "em montagem"
    fixar_data(monkeypatch, "2028-01-01")
    assert consulta.ver_plano(1)["estado"] == "encerrado"
    assert montagem.iniciar_plano(2028) == 2
