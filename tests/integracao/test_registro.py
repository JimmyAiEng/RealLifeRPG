"""Registro de valores com o banco real."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from typing import Any

import anyio
import pytest
from mcp.server import MCPServer

from mapa.mcp import ferramentas_de_registro
from mapa.nucleo.banco import preparar_banco, revisao_atual, transacao_de_leitura
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.mudanca.aplicacao import mudar
from mapa.nucleo.plano.aplicacao import conclusao, montagem
from mapa.nucleo.registro.aplicacao import consulta, registrar

CAFES = 1
PESO = 2
SEM_PLANO_VALENDO = (
    "Nenhum plano está valendo. Monte um plano com iniciar_plano e conclua a montagem antes de registrar."
)
EM_MONTAGEM = "O plano de 2027 ainda está em montagem, com o ID 1. Conclua o plano antes de registrar."
ENCERRADO = (
    "O plano 1, de 2027, foi encerrado no fim do ano e não recebe mais registros. "
    "Use ver_plano para consultá-lo."
)


def fixar_data(monkeypatch: pytest.MonkeyPatch, data: str) -> None:
    monkeypatch.setenv("MAPA_AGORA", f"{data}T12:00:00-03:00")


@pytest.fixture(autouse=True)
def banco_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    fixar_data(monkeypatch, "2026-12-29")
    preparar_banco()


def montar_plano() -> int:
    plano = montagem.iniciar_plano(2027)
    linha = mudar.definir_linha(plano, "Carreira", "Desenvolvimento da carreira")
    objetivo = mudar.definir_objetivo(linha, "Aumentar networking", "Conhecer pessoas")
    cafes = mudar.definir_indicador(objetivo, "Cafés", "Cafés tomados", "contagem", None, None)
    mudar.definir_metrica(cafes, "2027-01-01", "2027-06-30", 12)
    peso = mudar.definir_indicador(objetivo, "Peso", "Peso corporal", "medida", "kg", "menor")
    mudar.definir_metrica(peso, "2027-01-01", "2027-06-30", 85)
    mudar.definir_pesos(plano, {str(linha): 100})
    return plano


def plano_valendo(monkeypatch: pytest.MonkeyPatch, hoje: str = "2027-04-20") -> None:
    conclusao.concluir_plano(montar_plano())
    fixar_data(monkeypatch, hoje)


def gravados() -> list[tuple[Any, ...]]:
    with transacao_de_leitura() as conexao:
        return conexao.execute(
            "SELECT id, indicador, data, valor, texto, registrado_em FROM registro ORDER BY id"
        ).fetchall()


def revisao() -> int:
    with transacao_de_leitura() as conexao:
        return revisao_atual(conexao)


def mensagem(erro: ErroDoMapa) -> str:
    return f"{erro.o_que_faltou} {erro.como_corrigir}"


def test_grava_o_fato_e_mostra_o_antes_e_o_depois(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo(monkeypatch)

    contagem = registrar.registrar_valor(CAFES, "2027-02-09", 1.0, " Café ")
    medida = registrar.registrar_valor(PESO, "2027-02-10", 89, "Estou com 89 kg")

    assert contagem == {
        "id": 1,
        "metricas": [{"id": 1, "antes": 0, "depois": 1, "alvo": 12, "progresso": "8,33%"}],
    }
    assert medida == {
        "id": 2,
        "metricas": [{"id": 2, "antes": None, "depois": 89, "alvo": 85, "progresso": "0%"}],
    }
    assert gravados()[0] == (1, CAFES, "2027-02-09", "1", " Café ", "2027-04-20T12:00:00-03:00")


def test_medida_antes_do_ano_e_aceita_sem_metrica(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo(monkeypatch, "2026-12-29")

    assert registrar.registrar_valor(PESO, "2026-12-28", 89, "Peso") == {"id": 1, "metricas": []}


def test_o_mesmo_envio_nao_e_gravado_duas_vezes(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo(monkeypatch)
    registrar.registrar_valor(CAFES, "2027-02-09", 1, "Café")

    with pytest.raises(ErroDoMapa) as recusa:
        registrar.registrar_valor(CAFES, "2027-02-09", 1.0, "Café")

    assert mensagem(recusa.value) == "Esse registro já existe, com o ID 1. Se for outro fato, mude o texto."
    assert registrar.registrar_valor(CAFES, "2027-02-09", 1, "Café ")["id"] == 2


def test_envios_iguais_ao_mesmo_tempo_gravam_um_so(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo(monkeypatch)
    largada = Barrier(2)

    def enviar() -> str:
        largada.wait(timeout=5)
        return str(ferramentas_de_registro.registrar_valor(CAFES, "2027-02-09", 1, "Café")["status"])

    with ThreadPoolExecutor(max_workers=2) as executor:
        envios = [executor.submit(enviar) for _ in range(2)]

    assert sorted(envio.result() for envio in envios) == ["error", "success"]
    assert len(gravados()) == 1


@pytest.mark.parametrize(
    ("envio", "recusa_esperada"),
    [
        (
            (99, "2027-04-20", 1, "Café"),
            "O indicador 99 não existe. Use listar_indicadores para ver os IDs.",
        ),
        (
            (10**30, "2027-04-20", 1, "Café"),
            f"O indicador {10**30} não existe. Use listar_indicadores para ver os IDs.",
        ),
        (
            (CAFES, "2027-04-20", 1.5, "Café"),
            "Uma contagem precisa de um número inteiro a partir de zero. O valor informado foi 1,5.",
        ),
        (
            (CAFES, "2027-04-21", 1, "Café"),
            "A data 21/04/2027 ainda não chegou. Registre o que ocorreu até hoje, 20/04/2027.",
        ),
        (
            (CAFES, "2026-12-28", 1, "Café"),
            "O indicador 1, Cafés, não tem métrica em 28/12/2026, e o registro não contaria. "
            "Confira a data ou escolha outro indicador.",
        ),
    ],
)
def test_envio_recusado_nao_grava(
    monkeypatch: pytest.MonkeyPatch, envio: tuple[object, ...], recusa_esperada: str
) -> None:
    plano_valendo(monkeypatch)
    revisao_antes = revisao()

    with pytest.raises(ErroDoMapa) as recusa:
        registrar.registrar_valor(*envio)

    assert mensagem(recusa.value) == recusa_esperada
    assert gravados() == []
    assert revisao() == revisao_antes


def test_medida_sem_metrica_na_data_nem_depois_e_recusada(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo(monkeypatch, "2027-08-10")

    with pytest.raises(ErroDoMapa) as recusa:
        registrar.registrar_valor(PESO, "2027-08-10", 84, "Peso")

    assert mensagem(recusa.value) == (
        "O indicador 2, Peso, não tem métrica em 10/08/2027 nem depois, e o registro não contaria. "
        "Confira a data ou escolha outro indicador."
    )
    assert gravados() == []


@pytest.mark.parametrize(
    ("concluir", "hoje", "recusa_esperada"),
    [(False, "2027-04-20", EM_MONTAGEM), (True, "2028-01-02", ENCERRADO)],
)
def test_plano_que_nao_vale_nao_recebe_registro(
    monkeypatch: pytest.MonkeyPatch, concluir: bool, hoje: str, recusa_esperada: str
) -> None:
    plano = montar_plano()
    if concluir:
        conclusao.concluir_plano(plano)
    fixar_data(monkeypatch, hoje)

    with pytest.raises(ErroDoMapa) as recusa:
        registrar.registrar_valor(CAFES, "2027-04-20", 1, "Café")

    assert mensagem(recusa.value) == recusa_esperada
    assert gravados() == []


def test_consulta_mostra_o_andamento_das_metricas_de_hoje(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo(monkeypatch)
    registrar.registrar_valor(CAFES, "2027-02-09", 6, "Seis cafés")

    resposta = ferramentas_de_registro.listar_indicadores()

    periodo = {"inicio": "2027-01-01", "fim": "2027-06-30"}
    comum = {"linha": "Carreira", "objetivo": "Aumentar networking"}
    assert resposta == {
        "status": "success",
        "plano": 1,
        "ano": 2027,
        "hoje": "2027-04-20",
        "indicadores": [
            comum
            | {
                "id": CAFES,
                "nome": "Cafés",
                "descricao": "Cafés tomados",
                "tipo": "contagem",
                "ultimo_registro": "2027-02-09",
                "metricas": [periodo | {"id": 1, "atual": 6, "alvo": 12, "progresso": "50%"}],
            },
            comum
            | {
                "id": PESO,
                "nome": "Peso",
                "descricao": "Peso corporal",
                "tipo": "medida",
                "unidade": "kg",
                "direcao": "menor",
                "ultimo_registro": None,
                "metricas": [periodo | {"id": 2, "atual": None, "alvo": 85, "progresso": "0%"}],
            },
        ],
    }


@pytest.mark.parametrize(
    ("envios", "consultado_em", "esperado"),
    [
        ([], "2027-04-20", {CAFES: None, PESO: None}),
        (
            [(PESO, "2027-06-10", 89), (PESO, "2027-06-01", 90)],
            "2027-06-10",
            {CAFES: None, PESO: "2027-06-10"},
        ),
        ([(CAFES, "2027-04-19", 0)], "2027-04-20", {CAFES: "2027-04-19", PESO: None}),
        ([(CAFES, "2027-06-25", 1)], "2027-08-15", {CAFES: "2027-06-25", PESO: None}),
        ([(PESO, "2026-12-28", 89)], "2027-01-04", {CAFES: None, PESO: "2026-12-28"}),
    ],
    ids=["sem registros", "data do fato", "zero", "periodo anterior", "antes do ano"],
)
def test_consulta_mostra_a_data_do_fato_mais_recente(
    monkeypatch: pytest.MonkeyPatch,
    envios: list[tuple[int, str, int]],
    consultado_em: str,
    esperado: dict[int, str | None],
) -> None:
    plano_valendo(monkeypatch, consultado_em)
    for indicador, data, valor in envios:
        registrar.registrar_valor(indicador, data, valor, "Anotado")

    indicadores = ferramentas_de_registro.listar_indicadores()["indicadores"]

    assert {indicador["id"]: indicador["ultimo_registro"] for indicador in indicadores} == esperado


def test_consulta_de_plano_de_ano_futuro_nao_traz_metricas() -> None:
    conclusao.concluir_plano(montar_plano())

    indicadores = consulta.listar_indicadores()["indicadores"]

    assert [indicador["metricas"] for indicador in indicadores] == [[], []]


@pytest.mark.parametrize(
    ("montar", "concluir", "hoje", "recusa_esperada"),
    [
        (False, False, "2027-02-10", SEM_PLANO_VALENDO),
        (True, False, "2027-02-10", EM_MONTAGEM),
        (True, True, "2028-01-02", SEM_PLANO_VALENDO),
    ],
)
def test_consulta_sem_plano_valendo(
    monkeypatch: pytest.MonkeyPatch, montar: bool, concluir: bool, hoje: str, recusa_esperada: str
) -> None:
    if montar:
        plano = montar_plano()
        if concluir:
            conclusao.concluir_plano(plano)
    fixar_data(monkeypatch, hoje)

    assert ferramentas_de_registro.listar_indicadores() == {"status": "error", "mensagem": recusa_esperada}


def test_ferramenta_lista_o_que_falta() -> None:
    assert ferramentas_de_registro.registrar_valor(indicador=1, valor=1) == {
        "status": "error",
        "mensagem": "O registro está incompleto. Informe o que falta e envie de novo.",
        "falta": ["Informe a data.", "Informe o texto."],
    }


@pytest.mark.parametrize("texto", ['{"cafés": 2}', "[2]", "null"])
def test_texto_com_cara_de_json_e_guardado_como_veio(monkeypatch: pytest.MonkeyPatch, texto: str) -> None:
    plano_valendo(monkeypatch)
    servidor = MCPServer("teste")
    ferramentas_de_registro.registrar_ferramentas(servidor)
    envio = {"indicador": CAFES, "data": "2027-02-09", "valor": 1, "texto": texto}

    anyio.run(servidor.call_tool, "registrar_valor", envio)

    assert [registro[4] for registro in gravados()] == [texto]
