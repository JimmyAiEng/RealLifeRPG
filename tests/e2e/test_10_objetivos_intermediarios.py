"""Os passos de `10-objetivos-intermediarios.feature`."""

import math

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from playwright.sync_api import Page, expect
from pytest_bdd import given, parsers, scenarios, then

from tests.e2e.conftest import (
    ITENS_SOBREPOSTOS,
    Resposta,
    abrir,
    centro,
    com_intermediarios,
    concluir_historia,
    criar,
    itens,
    linhas_da_tabela,
    montar_historia,
    no_da_arvore,
    peso_na_tabela,
    ver_plano,
)

FEATURE = "10-objetivos-intermediarios.feature"
MOTIVO = "Ajuste no meio do ano"
NIVEIS = {"indicador": "indicadores", "métrica": "metricas"}

pytestmark = pytest.mark.usefixtures("data_do_teste")


scenarios(FEATURE)


def criar_indicador_da_etapa(portal: BlockingPortal, ia: Client, objetivo: int, nome: str) -> int:
    return criar(
        portal,
        ia,
        "definir_indicador",
        objetivo=objetivo,
        nome=nome,
        descricao="Maior distância sem parar",
        tipo="medida",
        unidade="km",
        direcao="maior",
        motivo=MOTIVO,
    )


def criar_etapa(
    portal: BlockingPortal, ia: Client, leva_a: int, nome: str, indicador: str
) -> tuple[int, int]:
    etapa = criar(
        portal, ia, "definir_objetivo", leva_a=leva_a, nome=nome, descricao="Uma etapa", motivo=MOTIVO
    )
    medido = criar_indicador_da_etapa(portal, ia, etapa, indicador)
    criar(
        portal,
        ia,
        "definir_metrica",
        indicador=medido,
        inicio="2027-01-01",
        fim="2027-03-31",
        valor=5,
        motivo=MOTIVO,
    )
    return etapa, medido


def montar_com_a_etapa(portal: BlockingPortal, ia: Client) -> None:
    montar_historia(portal, ia)
    assert criar_etapa(portal, ia, 3, "Correr 5 km", "Distância corrida") == (5, 9)


@given("o plano da história em montagem, com o intermediário da história", target_fixture="plano_anterior")
def historia_com_a_etapa(portal: BlockingPortal, ia: Client) -> Resposta:
    montar_com_a_etapa(portal, ia)
    return ver_plano(portal, ia)


@given("o plano da história concluído, com o intermediário da história")
def historia_concluida_com_a_etapa(portal: BlockingPortal, ia: Client) -> None:
    montar_com_a_etapa(portal, ia)
    concluir_historia(portal, ia)


@given(parsers.parse('o objetivo {objetivo:d}, "{nome}", que leva ao objetivo {leva_a:d}, sem indicador'))
def etapa_sem_indicador(portal: BlockingPortal, ia: Client, objetivo: int, nome: str, leva_a: int) -> None:
    assert criar(portal, ia, "definir_objetivo", leva_a=leva_a, nome=nome, descricao="Etapa") == objetivo


@given(
    parsers.parse(
        'o objetivo {objetivo:d}, "{nome}", que leva ao objetivo {leva_a:d}, '
        'com o indicador {indicador:d}, "{do_indicador}", sem métrica'
    )
)
def etapa_sem_metrica(  # noqa: PLR0913, PLR0917
    portal: BlockingPortal,
    ia: Client,
    objetivo: int,
    nome: str,
    leva_a: int,
    indicador: int,
    do_indicador: str,
) -> None:
    etapa_sem_indicador(portal, ia, objetivo, nome, leva_a)
    assert criar_indicador_da_etapa(portal, ia, objetivo, do_indicador) == indicador


@given(parsers.parse('o objetivo {objetivo:d}, "{nome}", na linha {linha:d}, sem indicador'))
def final_sem_indicador(portal: BlockingPortal, ia: Client, objetivo: int, nome: str, linha: int) -> None:
    assert criar(portal, ia, "definir_objetivo", linha=linha, nome=nome, descricao="Final") == objetivo


@given(parsers.parse("um intermediário completo que leva ao objetivo {leva_a:d}"))
def etapa_completa(portal: BlockingPortal, ia: Client, leva_a: int) -> None:
    criar_etapa(portal, ia, leva_a, "Dormir cedo", "Noites")


@given(
    parsers.parse(
        "o objetivo {objetivo:d}, que leva ao objetivo {leva_a:d}, completo, com o indicador {indicador:d}"
    )
)
def etapa_da_etapa(portal: BlockingPortal, ia: Client, objetivo: int, leva_a: int, indicador: int) -> None:
    criados = criar_etapa(portal, ia, leva_a, "Caminhar 30 minutos", "Minutos seguidos")
    assert criados == (objetivo, indicador)


@then(parsers.parse("o ver_plano mostra o objetivo {etapa:d} nos intermediários do objetivo {destino:d}"))
def mostra_a_etapa(portal: BlockingPortal, ia: Client, etapa: int, destino: int) -> None:
    objetivos = itens(ver_plano(portal, ia))["objetivos"]
    (final,) = [objetivo for objetivo in objetivos if objetivo["id"] == destino]
    assert [objetivo["id"] for objetivo in final["intermediarios"]] == [etapa]


@then(
    parsers.parse(
        "a resposta conta {objetivos:d} objetivos, "
        "{indicadores:d} indicadores e {metricas:d} métricas removidos"
    )
)
def conta_os_removidos(respostas: list[Resposta], objetivos: int, indicadores: int, metricas: int) -> None:
    removidos = {"linhas": 0, "objetivos": objetivos, "indicadores": indicadores, "metricas": metricas}
    assert respostas[-1] == {"status": "success", "removidos": removidos}


@then("o ver_plano mostra estes pesos:")
def mostra_os_pesos(portal: BlockingPortal, ia: Client, datatable: list[list[str]]) -> None:
    niveis = itens(ver_plano(portal, ia))
    pesos = {
        f"{nivel} {item['id']}": peso_na_tabela(item["peso"])
        for nivel, plural in NIVEIS.items()
        for item in niveis[plural]
    }
    esperados = {linha["item"]: linha["peso"] for linha in linhas_da_tabela(datatable)}
    assert {item: pesos[item] for item in esperados} == esperados


@then(parsers.parse('as métricas em atraso são "{metrica:d}"'))
def metrica_em_atraso(respostas: list[Resposta], metrica: int) -> None:
    assert [atraso["metrica"] for atraso in respostas[-1]["atrasos"]] == [metrica]


@then(parsers.parse('faltou "{quanto}" na métrica {metrica:d}'))
def faltou_na_metrica(respostas: list[Resposta], quanto: str, metrica: int) -> None:
    assert [atraso["faltou"] for atraso in respostas[-1]["atrasos"] if atraso["metrica"] == metrica] == [
        quanto
    ]


@then(parsers.parse('"{etapa}" está ligado a "{destino}"'))
def etapa_ligada(portal: BlockingPortal, ia: Client, page: Page, etapa: str, destino: str) -> None:
    objetivos = [
        objetivo
        for linha in ver_plano(portal, ia)["linhas"]
        for objetivo in com_intermediarios(linha["objetivos"])
    ]
    ids = {objetivo["nome"]: objetivo["id"] for objetivo in objetivos}
    expect(page.locator(f'[data-liga="objetivo-{ids[etapa]}"]')).to_have_attribute(
        "data-acima", f"objetivo-{ids[destino]}"
    )


@then("há dois anéis de intermediários entre os objetivos e os indicadores")
def dois_aneis(page: Page) -> None:
    ano = centro(page.locator('[data-item^="plano-"]'))
    raios = [
        math.dist(ano, centro(no_da_arvore(page, item)))
        for item in ("objetivo 3", "objetivo 5", "objetivo 6", "indicador 5")
    ]
    assert raios == sorted(set(raios))
    assert math.isclose(raios[3], math.dist(ano, centro(no_da_arvore(page, "indicador 10"))), abs_tol=0.01)
    expect(page.locator(".anel")).to_have_count(6)


@pytest.mark.parametrize("largura", [1440, 720, 375])
def test_etapas_nao_se_sobrepoem_a_outros_itens(
    page: Page, portal: BlockingPortal, ia: Client, request: pytest.FixtureRequest, largura: int
) -> None:
    montar_com_a_etapa(portal, ia)
    for numero in range(1, 5):
        criar_etapa(portal, ia, 3, f"Etapa {numero}", f"Medida {numero}")
    criar_etapa(portal, ia, 5, "Caminhar 30 minutos", "Minutos seguidos")
    concluir_historia(portal, ia)
    page.set_viewport_size({"width": largura, "height": 800})
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    assert page.evaluate(ITENS_SOBREPOSTOS) == []
    assert page.evaluate("document.documentElement.scrollWidth") <= largura


def test_etapa_se_anuncia_e_e_alcancada_pelo_teclado(
    page: Page, portal: BlockingPortal, ia: Client, request: pytest.FixtureRequest
) -> None:
    montar_com_a_etapa(portal, ia)
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    etapa = no_da_arvore(page, "objetivo 5")
    expect(etapa).to_have_accessible_name("Correr 5 km, objetivo intermediário")
    no_da_arvore(page, "indicador 6").focus()
    page.keyboard.press("ArrowDown")
    expect(etapa).to_be_focused()
    page.keyboard.press("ArrowLeft")
    expect(no_da_arvore(page, "objetivo 3")).to_be_focused()
