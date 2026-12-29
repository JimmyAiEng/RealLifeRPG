"""Os passos de `06-revisao-periodica.feature`."""

import re

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from mcp.types import TextContent
from pytest_bdd import given, parsers, scenarios, then, when

from tests.e2e.conftest import ConectarIA, Resposta, enviar, linhas_da_tabela

FEATURE = "06-revisao-periodica.feature"

pytestmark = pytest.mark.usefixtures("data_do_teste")


scenarios(FEATURE)


def ultimos_registros(resposta: Resposta) -> dict[int, str | None]:
    assert resposta["status"] == "success", resposta
    return {item["id"]: item["ultimo_registro"] for item in resposta["indicadores"]}


@given(parsers.parse("a IA enviou {comando}, que foi recusado"))
def ia_enviou_e_foi_recusado(portal: BlockingPortal, ia: Client, comando: str) -> None:
    resposta = enviar(portal, ia, comando)
    assert resposta["status"] == "error", resposta


@when(parsers.parse("a nova IA envia {comando}"))
def nova_ia_envia(
    portal: BlockingPortal, conectar_ia: ConectarIA, respostas: list[Resposta], comando: str
) -> None:
    with conectar_ia() as nova_ia:
        respostas.append(enviar(portal, nova_ia, comando))


@when(parsers.parse('a IA pede o roteiro "{nome}"'), target_fixture="roteiro")
def ia_pede_o_roteiro(portal: BlockingPortal, ia: Client, nome: str) -> str:
    (mensagem,) = portal.call(ia.get_prompt, nome).messages
    assert isinstance(mensagem.content, TextContent)
    return mensagem.content.text


@then("todos os indicadores mostram o último registro nulo")
def nenhum_ultimo_registro(respostas: list[Resposta]) -> None:
    assert ultimos_registros(respostas[-1]) == dict.fromkeys(range(1, 9))


@then("a lista mostra estes últimos registros:")
def lista_mostra_ultimos_registros(respostas: list[Resposta], datatable: list[list[str]]) -> None:
    esperados = {
        int(linha["indicador"]): None if linha["último registro"] == "nulo" else linha["último registro"]
        for linha in linhas_da_tabela(datatable)
    }
    assert ultimos_registros(respostas[-1]) == esperados


@then(parsers.parse('o último registro do indicador {indicador:d} é "{data}"'))
def ultimo_registro_e(respostas: list[Resposta], indicador: int, data: str) -> None:
    assert ultimos_registros(respostas[-1])[indicador] == data


@then("o texto do roteiro é:")
def texto_do_roteiro_e(roteiro: str, docstring: str) -> None:
    assert roteiro == docstring


@then("as instruções do servidor contêm:")
def instrucoes_contem(instrucoes: str, docstring: str) -> None:
    assert docstring in instrucoes


@then(parsers.parse('o servidor oferece as ferramentas "{primeira}" e "{segunda}", citadas no roteiro'))
def ferramentas_citadas_existem(
    portal: BlockingPortal, ia: Client, roteiro: str, primeira: str, segunda: str
) -> None:
    oferecidas = {ferramenta.name for ferramenta in portal.call(ia.list_tools).tools}
    citadas = set(re.findall(r"\b\w+_\w+\b", roteiro))
    assert citadas == {primeira, segunda}
    assert citadas <= oferecidas
