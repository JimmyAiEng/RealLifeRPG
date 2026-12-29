"""Os passos de `04-subir-nivel.feature`."""

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from pytest_bdd import given, parsers, scenarios, then

from mapa.mcp.roteiros import PROVA_DE_DOMINIO
from tests.e2e.conftest import Resposta, chamar, criar, montar_historia

FEATURE = "04-subir-nivel.feature"

pytestmark = pytest.mark.usefixtures("data_do_teste")


scenarios(FEATURE)


def montar_plano_com_a_linha_estudos(portal: BlockingPortal, ia: Client) -> None:
    montar_historia(portal, ia)
    linha = criar(portal, ia, "definir_linha", plano=1, nome="Estudos", descricao="Estudo continuado")
    objetivo = criar(
        portal,
        ia,
        "definir_objetivo",
        linha=linha,
        nome="Entender redes de computadores",
        descricao="Saber como os computadores se comunicam",
    )
    indicador = criar(
        portal,
        ia,
        "definir_indicador",
        objetivo=objetivo,
        nome="Domínio de redes",
        descricao="Maior valor alcançado na prova de redes",
        tipo="medida",
        unidade="nível",
        direcao="maior",
    )
    metricas = [
        criar(portal, ia, "definir_metrica", indicador=indicador, inicio=inicio, fim=fim, valor=valor)
        for inicio, fim, valor in (("2027-01-01", "2027-06-30", 2), ("2027-07-01", "2027-12-31", 3))
    ]
    assert (linha, objetivo, indicador, metricas) == (3, 5, 9, [17, 18])
    criar(portal, ia, "definir_pesos", plano=1, pesos={1: 50, 2: 30, 3: 20})


@given("o plano com a linha Estudos em montagem")
def linha_estudos_em_montagem(portal: BlockingPortal, ia: Client) -> None:
    montar_plano_com_a_linha_estudos(portal, ia)


@given("o plano com a linha Estudos concluído")
def linha_estudos_concluida(portal: BlockingPortal, ia: Client) -> None:
    montar_plano_com_a_linha_estudos(portal, ia)
    criar(portal, ia, "concluir_plano", plano=1)


@pytest.fixture
def roteiro(respostas: list[Resposta]) -> str:
    return str(respostas[-1]["roteiro"])


@then("o roteiro da resposta é:")
def roteiro_da_resposta_e(roteiro: str, docstring: str) -> None:
    assert roteiro == docstring


@then(parsers.parse('a resposta tem status "{status}" e o mesmo roteiro'))
def status_e_mesmo_roteiro(respostas: list[Resposta], status: str) -> None:
    assert respostas[-1] == {"status": status, "roteiro": PROVA_DE_DOMINIO}


@then(
    parsers.parse(
        "o listar_indicadores mostra o indicador {indicador:d} com atual nulo e último registro nulo"
    )
)
def indicador_sem_registro(portal: BlockingPortal, ia: Client, indicador: int) -> None:
    indicadores = chamar(portal, ia, "listar_indicadores")["indicadores"]
    (achado,) = [item for item in indicadores if item["id"] == indicador]
    assert [metrica["atual"] for metrica in achado["metricas"]] == [None]
    assert achado["ultimo_registro"] is None


@then(parsers.parse('o servidor oferece a ferramenta "{nome}"'))
def servidor_oferece_a_ferramenta(portal: BlockingPortal, ia: Client, nome: str) -> None:
    assert nome in {ferramenta.name for ferramenta in portal.call(ia.list_tools).tools}
