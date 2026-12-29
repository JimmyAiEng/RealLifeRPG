"""Os passos de `08-explorar-arvore.feature`."""

import math
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from playwright.sync_api import Locator, Page, expect
from pytest_bdd import given, parsers, scenario, then, when

from tests.e2e.conftest import (
    Ambiente,
    ConectarIA,
    Resposta,
    chamar,
    criar,
    definir_pesos_da_historia,
    linhas_da_tabela,
    montar_historia,
)

FEATURE = "08-explorar-arvore.feature"
NIVEIS = {"linha": "linha", "objetivo": "objetivo", "indicador": "indicador", "métrica": "metrica"}
NOMES_VISIVEIS = """
    () => [...document.querySelectorAll(".nomes text")]
        .filter((nome) => getComputedStyle(nome).visibility !== "hidden")
        .map((nome) => nome.getBoundingClientRect().toJSON())
"""

pytestmark = pytest.mark.usefixtures("data_do_teste")


@scenario(FEATURE, "Os quatro anéis")
def test_os_quatro_aneis() -> None: ...


@scenario(FEATURE, "Progresso e atraso de cada métrica")
def test_progresso_e_atraso_de_cada_metrica() -> None: ...


@scenario(FEATURE, "Item sem métrica")
def test_item_sem_metrica() -> None: ...


@scenario(FEATURE, "Resumo com atrasos")
def test_resumo_com_atrasos() -> None: ...


@scenario(FEATURE, "Os números são os mesmos da IA")
def test_os_numeros_sao_os_mesmos_da_ia() -> None: ...


@scenario(FEATURE, "Nenhum atraso")
def test_nenhum_atraso() -> None: ...


@scenario(FEATURE, "Seguir um atraso")
def test_seguir_um_atraso() -> None: ...


@scenario(FEATURE, "Escolher um item")
def test_escolher_um_item() -> None: ...


@scenario(FEATURE, "Métrica que ainda não começou")
def test_metrica_que_ainda_nao_comecou() -> None: ...


@scenario(FEATURE, "Registros de um indicador")
def test_registros_de_um_indicador() -> None: ...


@scenario(FEATURE, "Indicador sem registros")
def test_indicador_sem_registros() -> None: ...


@scenario(FEATURE, "Voltar pelo caminho")
def test_voltar_pelo_caminho() -> None: ...


@scenario(FEATURE, "Texto com marcação")
def test_texto_com_marcacao() -> None: ...


@scenario(FEATURE, "Plano em montagem")
def test_plano_em_montagem() -> None: ...


@scenario(FEATURE, "Plano encerrado")
def test_plano_encerrado() -> None: ...


@scenario(FEATURE, "Plano encerrado sem ser concluído")
def test_plano_encerrado_sem_ser_concluido() -> None: ...


@scenario(FEATURE, "Escolher outro plano")
def test_escolher_outro_plano() -> None: ...


@scenario(FEATURE, "Um plano só")
def test_um_plano_so() -> None: ...


@scenario(FEATURE, "Nome lido por leitor de tela")
def test_nome_lido_por_leitor_de_tela() -> None: ...


@scenario(FEATURE, "Tamanhos de tela")
def test_tamanhos_de_tela() -> None: ...


def no_da_arvore(page: Page, item: str) -> Locator:
    nivel, identificador = item.split()
    return page.locator(f'[data-item="{NIVEIS[nivel]}-{identificador}"]')


def nos_do_nivel(page: Page, nivel: str) -> Locator:
    return page.locator(f'[data-item^="{nivel}-"]')


def indicador_de_nome(page: Page, nome: str) -> Locator:
    return page.get_by_role("treeitem", name=f"{nome}, indicador", exact=True)


def painel(page: Page) -> Locator:
    return page.get_by_role("complementary")


def textos_citados(trecho: str) -> list[str]:
    return re.findall(r'"([^"]*)"', trecho)


def mostra_os_textos(page: Page, textos: list[str]) -> None:
    for texto in textos:
        expect(painel(page).get_by_text(texto, exact=True)).to_be_visible()


def centro(no: Locator) -> tuple[float, float]:
    x, y = no.evaluate("no => [no.transform.baseVal[0].matrix.e, no.transform.baseVal[0].matrix.f]")
    return x, y


def banco_novo(
    ambiente: Ambiente, pasta: Path, conectar_ia: ConectarIA, portal: BlockingPortal
) -> Iterator[Client]:
    ambiente["MAPA_DADOS"] = str(pasta)
    with conectar_ia() as ia:
        montar_historia(portal, ia)
        yield ia


@given("um banco só com o plano da história em montagem, sem pesos", target_fixture="ia")
def so_o_plano_sem_pesos(
    ambiente: Ambiente, tmp_path: Path, conectar_ia: ConectarIA, portal: BlockingPortal
) -> Iterator[Client]:
    yield from banco_novo(ambiente, tmp_path / "em-montagem", conectar_ia, portal)


@given("um banco só com o plano da história em montagem, com pesos 70 e 30", target_fixture="ia")
def so_o_plano_com_pesos(
    ambiente: Ambiente, tmp_path: Path, conectar_ia: ConectarIA, portal: BlockingPortal
) -> Iterator[Client]:
    for ia in banco_novo(ambiente, tmp_path / "com-pesos", conectar_ia, portal):
        definir_pesos_da_historia(portal, ia)
        yield ia


@given('o indicador 9, "Palestras", criado com motivo e sem nenhuma métrica')
def indicador_sem_metrica(portal: BlockingPortal, ia: Client) -> None:
    identificador = criar(
        portal,
        ia,
        "definir_indicador",
        objetivo=1,
        nome="Palestras",
        descricao="Palestras dadas",
        tipo="contagem",
        motivo="Ajuste no meio do ano",
    )
    assert identificador == 9


@given(parsers.parse('o plano {plano:d}, de {ano:d}, em montagem, com a linha "{nome}"'))
def outro_plano(portal: BlockingPortal, ia: Client, plano: int, ano: int, nome: str) -> None:
    assert criar(portal, ia, "iniciar_plano", ano=ano) == plano
    criar(portal, ia, "definir_linha", plano=plano, nome=nome, descricao="Aprender")


@given(
    parsers.parse('a IA registrou "{texto}" no indicador {indicador:d}, em "{data}", com valor {valor:d}'),
    target_fixture="texto_registrado",
)
def ia_registrou(request: pytest.FixtureRequest, texto: str, indicador: int, data: str, valor: int) -> str:
    portal, ia = request.getfixturevalue("portal"), request.getfixturevalue("ia")
    criar(portal, ia, "registrar_valor", indicador=indicador, data=data, valor=valor, texto=texto)
    return texto


def abrir(page: Page, endereco: str) -> None:
    page.goto(endereco)
    pronta = page.get_by_role("tree").or_(page.get_by_text("Nenhum plano ainda"))
    expect(pronta.filter(visible=True)).to_be_visible()


@when("a pessoa abre a árvore")
def abre_a_arvore(page: Page, request: pytest.FixtureRequest) -> None:
    abrir(page, request.getfixturevalue("endereco_da_interface"))


@when(parsers.parse("a pessoa abre a árvore numa janela de {largura:d} px"), target_fixture="largura")
def abre_numa_janela(page: Page, request: pytest.FixtureRequest, largura: int) -> int:
    page.set_viewport_size({"width": largura, "height": 800})
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    return largura


@when(parsers.parse('clica no indicador "{nome}"'))
def clica_no_indicador(page: Page, nome: str) -> None:
    indicador_de_nome(page, nome).click()


@when(parsers.re(r"clica no item (?P<item>\S+ \d+)"))
def clica_no_item(page: Page, item: str) -> None:
    no_da_arvore(page, item).click()


@when(parsers.parse('clica no atraso "{nome}"'))
def clica_no_atraso(page: Page, nome: str) -> None:
    painel(page).get_by_role("button", name=re.compile(f"^{nome} até ")).click()


@when(parsers.parse('clica em "{nome}" no caminho do painel'))
def clica_no_caminho(page: Page, nome: str) -> None:
    painel(page).get_by_role("navigation").get_by_role("button", name=nome, exact=True).click()


@when(parsers.parse('a pessoa escolhe "{opcao}"'))
def escolhe_o_plano(page: Page, opcao: str) -> None:
    page.get_by_role("combobox", name="Plano").select_option(label=opcao)


@then("os anéis, do centro para fora, mostram 2 linhas, 4 objetivos, 8 indicadores e 16 métricas")
def mostram_os_aneis(page: Page) -> None:
    ano = centro(page.locator('[data-item^="plano-"]'))
    raio_anterior = 0.0
    for nivel, quantos in (("linha", 2), ("objetivo", 4), ("indicador", 8), ("metrica", 16)):
        nos = nos_do_nivel(page, nivel)
        expect(nos).to_have_count(quantos)
        raios = [math.dist(ano, centro(no)) for no in nos.all()]
        assert min(raios) > raio_anterior
        assert max(raios) - min(raios) < 0.01
        raio_anterior = max(raios)


@then("cada item está ligado ao item acima dele")
def cada_item_ligado(page: Page) -> None:
    ligacoes = page.locator("[data-liga]")
    expect(ligacoes).to_have_count(30)
    for ligacao in ligacoes.all():
        atributos = ligacao.evaluate(
            "linha => [linha.dataset.liga, linha.dataset.acima,"
            " linha.x1.baseVal.value, linha.y1.baseVal.value,"
            " linha.x2.baseVal.value, linha.y2.baseVal.value]"
        )
        item, acima, x1, y1, x2, y2 = atributos
        assert math.dist((x1, y1), centro(page.locator(f'[data-item="{acima}"]'))) < 0.01
        assert math.dist((x2, y2), centro(page.locator(f'[data-item="{item}"]'))) < 0.01


@then(parsers.parse('"{primeira}" e "{segunda}" têm cores diferentes'))
def cores_diferentes(page: Page, primeira: str, segunda: str) -> None:
    cores = {
        page.get_by_role("treeitem", name=f"{nome}, linha", exact=True)
        .locator(".corpo")
        .evaluate("circulo => getComputedStyle(circulo).stroke")
        for nome in (primeira, segunda)
    }
    assert len(cores) == 2


@then("a árvore mostra estas métricas:")
def mostra_as_metricas(page: Page, datatable: list[list[str]]) -> None:
    for linha in linhas_da_tabela(datatable):
        metrica = no_da_arvore(page, f"métrica {linha['métrica']}")
        expect(metrica.locator(".numero")).to_have_text(linha["progresso"])
        expect(metrica.locator(".marca")).to_have_count(int(linha["marca de atraso"] == "sim"))


@then("o item tem contorno tracejado")
def contorno_tracejado(page: Page) -> None:
    escolhido = page.locator('[aria-selected="true"] .corpo')
    assert escolhido.evaluate("circulo => getComputedStyle(circulo).strokeDasharray") != "none"


@then(parsers.re(r'o painel mostra (?P<textos>"[^"]*"(?:(?:, | e )"[^"]*")*)$'))
def painel_mostra(page: Page, textos: str) -> None:
    mostra_os_textos(page, textos_citados(textos))


@then(
    parsers.re(
        r'o painel mostra (?P<textos>.*), "(?P<encerradas>[^"]*)" em já encerrado'
        r' e "(?P<em_andamento>[^"]*)" em andamento'
    )
)
def painel_mostra_o_resumo(page: Page, textos: str, encerradas: str, em_andamento: str) -> None:
    mostra_os_textos(page, textos_citados(textos))
    expect(painel(page).get_by_text(f"Já encerrado {encerradas}", exact=True)).to_be_visible()
    expect(painel(page).get_by_text(f"Em andamento {em_andamento}", exact=True)).to_be_visible()


@then("o painel mostra estes atrasos, em ordem:")
def painel_mostra_os_atrasos(page: Page, datatable: list[list[str]]) -> None:
    esperados = [
        f"{linha['nome']} até {linha['prazo']} {linha['progresso']}" for linha in linhas_da_tabela(datatable)
    ]
    expect(painel(page).locator(".atrasos li")).to_have_text(esperados)


@then("o resumo da tela e a resposta da IA mostram os mesmos números e os mesmos atrasos")
def tela_igual_a_ia(page: Page, respostas: list[Resposta]) -> None:
    resposta = respostas[-1]
    for rotulo, grupo in (("Já encerrado", "encerradas"), ("Em andamento", "em_andamento")):
        valores = resposta[grupo]
        texto = f"{rotulo} {valores['conquistado']} de {valores['peso']}"
        expect(painel(page).get_by_text(texto, exact=True)).to_be_visible()
    assert resposta["atrasos"]
    expect(painel(page).locator(".atrasos li")).to_have_text(
        [
            f"{atraso['nome']} até {'/'.join(reversed(atraso['fim'].split('-')))} {atraso['progresso']}"
            for atraso in resposta["atrasos"]
        ]
    )


@then(parsers.parse("a métrica {metrica:d} fica destacada na árvore e visível na tela"))
def metrica_destacada(page: Page, metrica: int) -> None:
    no = no_da_arvore(page, f"métrica {metrica}")
    expect(no).to_have_attribute("aria-selected", "true")
    expect(no.locator(".destaque")).to_be_visible()
    expect(no).to_be_in_viewport(ratio=1)


@then(parsers.parse("o painel mostra os dados da métrica {metrica:d}"))
def painel_mostra_a_metrica(portal: BlockingPortal, ia: Client, page: Page, metrica: int) -> None:
    andamento = chamar(portal, ia, "ver_andamento")
    (atraso,) = [item for item in andamento["atrasos"] if item["metrica"] == metrica]
    expect(painel(page).get_by_role("navigation")).to_contain_text(atraso["nome"])
    mostra_os_textos(page, ["Atrasada", f"Progresso {atraso['progresso']}"])


@then(parsers.re(r'o painel mostra o caminho "(?P<caminho>[^"]*)" e o título "(?P<titulo>[^"]*)"'))
def caminho_e_titulo(page: Page, caminho: str, titulo: str) -> None:
    expect(painel(page).get_by_role("heading", level=2)).to_have_text(titulo)
    expect(painel(page).locator("nav")).to_have_text(caminho)


@then("o painel mostra estes registros, em ordem:")
def mostra_os_registros(page: Page, datatable: list[list[str]]) -> None:
    esperados = [
        f"{linha['data']} {linha['valor']} {linha['texto']}" for linha in linhas_da_tabela(datatable)
    ]
    expect(painel(page).locator(".registros li")).to_have_text(esperados)


@then(parsers.parse('o indicador "{nome}" fica destacado na árvore, e o painel mostra os dados dele'))
def indicador_destacado(page: Page, nome: str) -> None:
    expect(indicador_de_nome(page, nome)).to_have_attribute("aria-selected", "true")
    expect(page.locator('[aria-selected="true"]')).to_have_count(1)
    expect(painel(page).get_by_role("heading", level=2)).to_have_text(nome)
    mostra_os_textos(page, ["Medida em kg, menor é melhor"])


@then("o texto aparece no painel exatamente como foi enviado")
def texto_como_enviado(page: Page, texto_registrado: str) -> None:
    expect(painel(page).locator(".registros .texto").first).to_have_text(texto_registrado)
    expect(painel(page).locator("b, script")).to_have_count(0)


@then(parsers.parse('o título da página continua "{titulo}"'))
def titulo_da_pagina(page: Page, titulo: str) -> None:
    expect(page).to_have_title(titulo)


@then(parsers.parse("a árvore mostra {quantas:d} métricas"))
def arvore_mostra_metricas(page: Page, quantas: int) -> None:
    expect(nos_do_nivel(page, "metrica")).to_have_count(quantas)


@then(parsers.parse("a tela mostra o plano de {ano:d}"))
def tela_mostra_o_plano(page: Page, ano: int) -> None:
    expect(painel(page).get_by_role("heading", level=2)).to_have_text(f"Plano de {ano}")


@then(parsers.parse('o seletor oferece "{primeira}" e "{segunda}"'))
def seletor_oferece(page: Page, primeira: str, segunda: str) -> None:
    expect(page.get_by_role("combobox", name="Plano").get_by_role("option")).to_have_text([primeira, segunda])


@then(parsers.parse('a tela mostra a linha "{nome}"'))
def tela_mostra_a_linha(page: Page, nome: str) -> None:
    expect(page.get_by_role("treeitem", name=f"{nome}, linha", exact=True)).to_be_visible()


@then("o seletor de plano não aparece")
def sem_seletor(page: Page) -> None:
    expect(page.locator("#seletor")).to_be_hidden()


@then(parsers.parse('a métrica {metrica:d} se anuncia como "{anuncio}"'))
def metrica_se_anuncia(page: Page, metrica: int, anuncio: str) -> None:
    expect(page.get_by_role("tree")).to_be_visible()
    expect(no_da_arvore(page, f"métrica {metrica}")).to_have_role("treeitem")
    expect(no_da_arvore(page, f"métrica {metrica}")).to_have_accessible_name(anuncio)


@then("a página não tem rolagem lateral")
def sem_rolagem_lateral(page: Page, largura: int) -> None:
    assert page.evaluate("document.documentElement.scrollWidth") <= largura


@then(parsers.re(r"o painel fica (?P<lugar>abaixo|ao lado) da árvore"))
def lugar_do_painel(page: Page, lugar: str) -> None:
    arvore, ao_lado = page.get_by_role("tree").bounding_box(), painel(page).bounding_box()
    assert arvore is not None
    assert ao_lado is not None
    if lugar == "abaixo":
        assert ao_lado["y"] >= arvore["y"] + arvore["height"]
    else:
        assert ao_lado["x"] >= arvore["x"] + arvore["width"]


@then("nenhum nome visível se sobrepõe a outro")
def nomes_sem_sobreposicao(page: Page) -> None:
    caixas = page.evaluate(NOMES_VISIVEIS)
    assert caixas
    for posicao, caixa in enumerate(caixas):
        for outra in caixas[posicao + 1 :]:
            assert (
                caixa["right"] <= outra["left"]
                or outra["right"] <= caixa["left"]
                or caixa["bottom"] <= outra["top"]
                or outra["bottom"] <= caixa["top"]
            )
