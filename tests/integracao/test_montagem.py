"""Criação e consulta do plano com o banco real."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any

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


def criar_plano_com_duas_metricas() -> None:
    criar_plano_com_indicador()
    montagem.definir_indicador(1, "Peso", "Peso corporal", "medida", "kg", "menor")
    montagem.definir_metrica(1, "2027-01-01", "2027-06-30", 12)
    montagem.definir_metrica(1, "2027-07-01", "2027-12-31", 12)


def linha_do_plano() -> dict[str, Any]:
    linha: dict[str, Any] = consulta.ver_plano(1)["linhas"][0]
    return linha


def test_correcao_muda_so_os_campos_informados() -> None:
    criar_plano_com_duas_metricas()
    montagem.corrigir_item("linha", 1, {"nome": " Trabalho "})
    montagem.corrigir_item("objetivo", 1, {"descricao": "Conhecer gente"})
    montagem.corrigir_item("indicador", 2, {"unidade": "quilos", "direcao": "maior"})
    montagem.corrigir_item("metrica", 1, {"fim": "2027-03-31"})
    linha = linha_do_plano()
    objetivo = linha["objetivos"][0]
    cafes, peso = objetivo["indicadores"]
    assert (linha["nome"], linha["descricao"]) == ("Trabalho", "Desenvolvimento da carreira")
    assert (objetivo["nome"], objetivo["descricao"]) == ("Aumentar networking", "Conhecer gente")
    assert (peso["nome"], peso["unidade"], peso["direcao"]) == ("Peso", "quilos", "maior")
    assert cafes["metricas"][0] == {
        "id": 1,
        "inicio": date(2027, 1, 1),
        "fim": date(2027, 3, 31),
        "valor": Decimal(12),
        "peso": None,
    }


@pytest.mark.parametrize(
    ("item", "campos"),
    [
        ("linha", {"nome": "CARREIRA"}),
        ("indicador", {"nome": "cafés"}),
        ("metrica", {"inicio": "2027-01-01", "fim": "2027-06-30"}),
    ],
)
def test_correcao_ignora_o_proprio_item(item: str, campos: dict[str, object]) -> None:
    criar_plano_com_duas_metricas()
    assert montagem.corrigir_item(item, 1, campos) == 1


@pytest.mark.parametrize(
    ("item", "identificador", "campos", "mensagem"),
    [
        (
            "indicador",
            2,
            {"nome": "Cafés"},
            "O objetivo 1 já tem o indicador Cafés, com o ID 1. Use outro nome ou corrija o indicador 1.",
        ),
        (
            "metrica",
            2,
            {"inicio": "2027-01-01", "fim": "2027-06-30"},
            "O indicador 1 já tem uma métrica de 01/01/2027 a 30/06/2027, com o ID 1. "
            "Corrija a métrica 1 ou use outro período.",
        ),
        (
            "metrica",
            1,
            {"inicio": "2027-08-01"},
            "O fim, 30/06/2027, é anterior ao início, 01/08/2027. Corrija as datas.",
        ),
        (
            "indicador",
            1,
            {"nome": "Aulas", "unidade": "horas"},
            "Uma contagem não tem unidade. Remova o campo unidade ou use o tipo medida.",
        ),
        (
            "linha",
            1,
            {"nome": "Trabalho", "valor": 3},
            "A linha não tem o campo valor. Informe só nome ou descricao.",
        ),
        ("metrica", 1, {}, "Falta o que corrigir. Informe inicio, fim ou valor."),
        ("linha", 9, {"nome": "Lazer"}, "A linha 9 não existe. Crie a linha ou informe um ID existente."),
        (
            "metrica",
            9,
            {"valor": 1},
            "A métrica 9 não existe. Crie a métrica ou informe um ID existente.",
        ),
        ("linha", None, {"nome": "Lazer"}, "Falta o ID da linha. Informe o campo id."),
        (
            "plano",
            1,
            {"nome": "Lazer"},
            "O tipo plano não vale aqui. Use linha, objetivo, indicador ou metrica.",
        ),
    ],
)
def test_correcao_recusada_nao_grava(
    item: str, identificador: object, campos: dict[str, object], mensagem: str
) -> None:
    criar_plano_com_duas_metricas()
    antes = consulta.ver_plano(1)
    assert mensagem_da_recusa(lambda: montagem.corrigir_item(item, identificador, campos)) == mensagem
    assert consulta.ver_plano(1) == antes


@pytest.mark.parametrize(
    ("item", "removidos"),
    [
        ("metrica", {"linhas": 0, "objetivos": 0, "indicadores": 0, "metricas": 1}),
        ("indicador", {"linhas": 0, "objetivos": 0, "indicadores": 1, "metricas": 2}),
        ("objetivo", {"linhas": 0, "objetivos": 1, "indicadores": 2, "metricas": 2}),
        ("linha", {"linhas": 1, "objetivos": 1, "indicadores": 2, "metricas": 2}),
        ("plano", {"planos": 1, "linhas": 1, "objetivos": 1, "indicadores": 2, "metricas": 2}),
    ],
)
def test_remocao_em_cascata_conta_o_que_saiu(item: str, removidos: dict[str, int]) -> None:
    criar_plano_com_duas_metricas()
    assert montagem.remover_item(item, 1) == removidos


def test_ids_removidos_nao_voltam() -> None:
    criar_plano_com_duas_metricas()
    montagem.remover_item("plano", 1)
    assert montagem.iniciar_plano(2027) == 2
    assert montagem.definir_linha(2, "Carreira", "Outra") == 2
    assert montagem.definir_objetivo(2, "Aumentar networking", "Outro") == 2
    assert montagem.definir_indicador(2, "Cafés", "Outro", "contagem", None, None) == 3
    assert montagem.definir_metrica(3, "2027-01-01", "2027-06-30", 1) == 3


def test_remover_o_que_nao_existe_e_recusado() -> None:
    antes = revisao()
    assert mensagem_da_recusa(lambda: montagem.remover_item("objetivo", 1)) == (
        "O objetivo 1 não existe. Crie o objetivo ou informe um ID existente."
    )
    assert revisao() == antes


def criar_duas_linhas_com_pesos() -> None:
    criar_plano_com_duas_metricas()
    montagem.definir_linha(1, "Pessoal", "Qualidade de vida")
    montagem.definir_pesos(1, {"1": 70, "2": 30})


def test_pesos_gravados_aparecem_divididos() -> None:
    criar_duas_linhas_com_pesos()
    visto = consulta.ver_plano(1)
    carreira, pessoal = visto["linhas"]
    cafes = carreira["objetivos"][0]["indicadores"][0]
    assert (carreira["peso"], pessoal["peso"]) == (Decimal(70), Decimal(30))
    assert cafes["peso"] == 35
    assert [metrica["peso"] for metrica in cafes["metricas"]] == [Fraction(35, 2)] * 2
    assert "Definir os pesos das linhas." not in visto["falta"]


@pytest.mark.parametrize(
    "mudar_as_linhas",
    [
        lambda: montagem.remover_item("linha", 2),
        lambda: montagem.definir_linha(1, "Estudos", "Aprender"),
    ],
)
def test_mudar_as_linhas_depois_dos_pesos_volta_a_faltar(mudar_as_linhas: Callable[[], object]) -> None:
    criar_duas_linhas_com_pesos()
    mudar_as_linhas()
    assert "Definir os pesos das linhas." in consulta.ver_plano(1)["falta"]


def test_pesos_recusados_nao_gravam(monkeypatch: pytest.MonkeyPatch) -> None:
    criar_duas_linhas_com_pesos()
    fixar_data(monkeypatch, "2028-01-01")
    montagem.iniciar_plano(2028)
    montagem.definir_linha(2, "Carreira", "Outra")
    antes = revisao()
    assert mensagem_da_recusa(lambda: montagem.definir_pesos(2, {"1": 50, "3": 50})) == (
        "A linha 1 não é do plano 2. Informe só linhas desse plano."
    )
    assert mensagem_da_recusa(lambda: montagem.definir_pesos(9, {"3": 100})) == (
        "O plano 9 não existe. Crie o plano ou informe um ID existente."
    )
    assert revisao() == antes
    assert consulta.ver_plano(2)["linhas"][0]["peso"] is None


def test_virada_do_ano_encerra_o_plano_e_libera_outro(monkeypatch: pytest.MonkeyPatch) -> None:
    montagem.iniciar_plano(2027)
    fixar_data(monkeypatch, "2027-12-31")
    assert consulta.ver_plano(1)["estado"] == "em montagem"
    fixar_data(monkeypatch, "2028-01-01")
    assert consulta.ver_plano(1)["estado"] == "encerrado"
    assert montagem.iniciar_plano(2028) == 2
