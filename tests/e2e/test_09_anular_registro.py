"""Os passos de `09-anular-registro.feature`."""

from pathlib import Path

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from playwright.sync_api import Page, expect
from pytest_bdd import given, parsers, scenarios, then

from tests.e2e.conftest import (
    PRAZO_DA_ATUALIZACAO,
    Ambiente,
    ConectarIA,
    Resposta,
    abrir,
    chamar,
    concluir_historia,
    indicador_de_nome,
    linhas_da_tabela,
    montar_historia,
    numero,
    painel,
)

FEATURE = "09-anular-registro.feature"
SEGREDOS_NOS_MOTIVOS = ("Privado", "Particular", "Oculto", "Sigilo", "Segredo", "Confidencial")

pytestmark = pytest.mark.usefixtures("data_do_teste")


scenarios(FEATURE)


def listar(portal: BlockingPortal, ia: Client, indicador: int) -> Resposta:
    resposta = chamar(portal, ia, "listar_registros", indicador=indicador)
    assert resposta["status"] == "success", resposta
    return resposta


def anular(portal: BlockingPortal, ia: Client, identificador: object, motivo: object) -> Resposta:
    return chamar(portal, ia, "anular_registro", id=identificador, motivo=motivo)


def ids(registros: list[Resposta]) -> list[int]:
    return [registro["id"] for registro in registros]


@given(parsers.parse("o registro {identificador:d} anulado"))
def registro_anulado(portal: BlockingPortal, ia: Client, identificador: int) -> None:
    resposta = anular(portal, ia, identificador, "Engano")
    assert resposta["status"] == "success", resposta


@given(parsers.parse('a pessoa está com o indicador "{nome}" aberto na árvore'))
def indicador_aberto(
    page: Page, request: pytest.FixtureRequest, respostas: list[Resposta], nome: str
) -> None:
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    indicador_de_nome(page, nome).click()
    expect(painel(page).locator(".registros .texto")).to_have_count(len(respostas))


@then(parsers.parse('a resposta mostra o indicador {indicador:d}, "{nome}", e estes registros, em ordem:'))
def mostra_os_registros(
    respostas: list[Resposta], indicador: int, nome: str, datatable: list[list[str]]
) -> None:
    resposta = respostas[-1]
    assert resposta["status"] == "success", resposta
    assert (resposta["indicador"], resposta["nome"]) == (indicador, nome)
    assert resposta["registros"] == [
        linha | {"id": int(linha["id"]), "valor": numero(linha["valor"])}
        for linha in linhas_da_tabela(datatable)
    ]


@then("a lista de anulados está vazia")
def sem_anulados(respostas: list[Resposta]) -> None:
    assert respostas[-1]["anulados"] == []


@then("a lista de registros e a de anulados estão vazias")
def listas_vazias(respostas: list[Resposta]) -> None:
    resposta = respostas[-1]
    assert resposta["status"] == "success", resposta
    assert (resposta["registros"], resposta["anulados"]) == ([], [])


@then(
    parsers.parse(
        "o listar_registros do indicador {indicador:d} mostra os registros "
        "{primeiro:d}, {segundo:d} e {terceiro:d}, em ordem"
    )
)
def listar_mostra_em_ordem(  # noqa: PLR0913, PLR0917
    portal: BlockingPortal, ia: Client, indicador: int, primeiro: int, segundo: int, terceiro: int
) -> None:
    assert ids(listar(portal, ia, indicador)["registros"]) == [primeiro, segundo, terceiro]


@then(parsers.parse("o listar_registros do indicador {indicador:d} mostra o registro {identificador:d}"))
def listar_mostra_o_registro(portal: BlockingPortal, ia: Client, indicador: int, identificador: int) -> None:
    assert ids(listar(portal, ia, indicador)["registros"]) == [identificador]


@then(
    parsers.parse(
        'a lista de anulados mostra o registro {identificador:d}, com data "{data}", valor {valor:d}, '
        'texto "{texto}", anulado em "{anulado_em}" e motivo "{motivo}"'
    )
)
def anulados_mostram(  # noqa: PLR0913, PLR0917
    portal: BlockingPortal,
    ia: Client,
    identificador: int,
    data: str,
    valor: int,
    texto: str,
    anulado_em: str,
    motivo: str,
) -> None:
    assert listar(portal, ia, 1)["anulados"] == [
        {"id": identificador, "data": data, "valor": valor, "texto": texto}
        | {"anulado_em": anulado_em, "motivo": motivo}
    ]


@then(parsers.parse("o registro {identificador:d} continua contando"))
def registro_continua_contando(portal: BlockingPortal, ia: Client, identificador: int) -> None:
    resposta = listar(portal, ia, 1)
    assert (ids(resposta["registros"]), resposta["anulados"]) == ([identificador], [])


@then(parsers.parse("o último registro do indicador {indicador:d} no listar_indicadores é nulo"))
def sem_ultimo_registro(portal: BlockingPortal, ia: Client, indicador: int) -> None:
    indicadores = chamar(portal, ia, "listar_indicadores")["indicadores"]
    assert [item["ultimo_registro"] for item in indicadores if item["id"] == indicador] == [None]


@then(parsers.parse('a resposta tem status "success" e ID {identificador:d}'))
def aceito_com_id(respostas: list[Resposta], identificador: int) -> None:
    resposta = respostas[-1]
    assert (resposta["status"], resposta["id"]) == ("success", identificador), resposta


@then(
    parsers.parse(
        'o ver_andamento mostra "{conquistado}" conquistado, '
        'e {nome} está nos atrasos com progresso "{progresso}"'
    )
)
def volta_aos_atrasos(
    portal: BlockingPortal, ia: Client, conquistado: str, nome: str, progresso: str
) -> None:
    andamento = chamar(portal, ia, "ver_andamento")
    assert andamento["status"] == "success", andamento
    grupos = (andamento["encerradas"], andamento["em_andamento"])
    assert [grupo["conquistado"] for grupo in grupos] == [conquistado, conquistado]
    assert [atraso["progresso"] for atraso in andamento["atrasos"] if atraso["nome"] == nome] == [progresso]


@then(parsers.parse('em até 2 segundos o painel mostra só o registro "{texto}"'))
def painel_mostra_so_o_registro(page: Page, texto: str) -> None:
    mostrados = painel(page).locator(".registros .texto")
    expect(mostrados).to_have_text([texto], timeout=PRAZO_DA_ATUALIZACAO)


def test_logs_nao_mostram_motivos_textos_nem_valores(
    portal: BlockingPortal, conectar_ia: ConectarIA, ambiente: Ambiente, tmp_path: Path
) -> None:
    ambiente["MAPA_LOG"] = "DEBUG"
    arquivo_de_log = tmp_path / "log.txt"
    with arquivo_de_log.open("w", encoding="utf-8") as log, conectar_ia(hoje="2027-02-10", log=log) as ia:
        montar_historia(portal, ia)
        concluir_historia(portal, ia)
        chamar(portal, ia, "registrar_valor", indicador=1, data="2027-02-09", valor=918273, texto="Reservado")
        envios: list[tuple[object, object]] = [
            (1, "Privado " * 200),
            (1, ["Particular"]),
            ("um", "Oculto"),
            (99, "Sigilo"),
            (1, "Segredo"),
            (1, "Confidencial"),
        ]
        situacoes = [anular(portal, ia, identificador, motivo)["status"] for identificador, motivo in envios]
        listar(portal, ia, 1)
    assert situacoes == ["error", "error", "error", "error", "success", "error"]
    registrado = arquivo_de_log.read_text(encoding="utf-8")
    assert "Servidor MCP pronto" in registrado
    for dado in ("Reservado", "918273", *SEGREDOS_NOS_MOTIVOS):
        assert dado not in registrado
