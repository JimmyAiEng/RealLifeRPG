"""Os passos de `08-explorar-arvore.feature`."""

import math
import re
import signal
import subprocess
from calendar import monthrange
from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from playwright.sync_api import Locator, Page, expect
from pytest_bdd import given, parsers, scenarios, then, when

from tests.e2e.conftest import (
    LIMITE_EM_SEGUNDOS,
    NIVEIS,
    PRAZO_DA_ATUALIZACAO,
    Ambiente,
    ConectarIA,
    Resposta,
    abrir,
    chamar,
    criar,
    definir_pesos_da_historia,
    indicador_de_nome,
    linhas_da_tabela,
    montar_historia,
    no_da_arvore,
    painel,
)

FEATURE = "08-explorar-arvore.feature"
NOMES_VISIVEIS = """
    () => [...document.querySelectorAll(".nomes text")]
        .filter((nome) => getComputedStyle(nome).visibility !== "hidden")
        .map((nome) => {
            const { x, y, width, height } = nome.getBBox();
            const cantos = [[x, y], [x + width, y], [x + width, y + height], [x, y + height]];
            return cantos.map(([a, b]) => {
                const canto = new DOMPoint(a, b).matrixTransform(nome.getScreenCTM());
                return [canto.x, canto.y];
            });
        })
"""

Cantos = list[tuple[float, float]]

TECLAS = {"Direita": "ArrowRight", "Esquerda": "ArrowLeft", "Cima": "ArrowUp", "Baixo": "ArrowDown"}
BIMESTRES = (
    ("2027-01-01", "2027-02-28"),
    ("2027-03-01", "2027-04-30"),
    ("2027-05-01", "2027-06-30"),
    ("2027-07-01", "2027-08-31"),
    ("2027-09-01", "2027-10-31"),
    ("2027-11-01", "2027-12-31"),
)
MENSAIS = tuple((f"2027-{mes:02}-01", f"2027-{mes:02}-{monthrange(2027, mes)[1]}") for mes in range(1, 13))
ANUAL = (("2027-01-01", "2027-12-31"),)
PLANO_DESIGUAL = (
    ("Saúde", 34, "Cuidar do corpo", 3, MENSAIS),
    ("Família", 33, "Conviver mais", 1, ANUAL),
    ("Lazer", 33, "Descansar", 1, ANUAL),
)
ITENS_SOBREPOSTOS = """
    () => {
        const itens = [...document.querySelectorAll("#arvore [data-item]")].map((item) => {
            const { x, y, width } = item.querySelector(".corpo").getBoundingClientRect();
            const raio = width / 2;
            const nivel = item.getAttribute("aria-level");
            return { chave: item.dataset.item, nivel, x: x + raio, y: y + raio, raio };
        });
        return itens.flatMap((um, posicao) =>
            itens
                .slice(posicao + 1)
                .filter((outro) => um.nivel === outro.nivel)
                .filter((outro) => Math.hypot(um.x - outro.x, um.y - outro.y) < um.raio + outro.raio)
                .map((outro) => `${um.chave} sobre ${outro.chave}`),
        );
    }
"""
CAIXAS_DOS_ITENS = """
    () => [...document.querySelectorAll("#arvore .corpo")]
        .map((corpo) => corpo.getBoundingClientRect().toJSON())
"""

pytestmark = pytest.mark.usefixtures("data_do_teste")
scenarios(FEATURE)


def nos_do_nivel(page: Page, nivel: str) -> Locator:
    return page.locator(f'[data-item^="{nivel}-"]')


def titulo_do_plano(page: Page) -> Locator:
    return page.locator("#titulo-do-plano")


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


@given("um banco vazio", target_fixture="ia")
def banco_vazio_com_ia(ambiente: Ambiente, tmp_path: Path, conectar_ia: ConectarIA) -> Iterator[Client]:
    ambiente["MAPA_DADOS"] = str(tmp_path / "vazio")
    with conectar_ia() as ia:
        yield ia


@given(
    parsers.parse(
        "um plano concluído com {linhas:d} linhas, {objetivos:d} objetivos por linha,"
        " {indicadores:d} indicadores por objetivo e {metricas:d} métricas por indicador"
    ),
    target_fixture="ia",
)
def plano_com_muitos_itens(  # noqa: PLR0913, PLR0917
    ambiente: Ambiente,
    tmp_path: Path,
    conectar_ia: ConectarIA,
    portal: BlockingPortal,
    linhas: int,
    objetivos: int,
    indicadores: int,
    metricas: int,
) -> Iterator[Client]:
    ambiente["MAPA_DADOS"] = str(tmp_path / "muitos-itens")
    with conectar_ia() as ia:
        plano = criar(portal, ia, "iniciar_plano", ano=2027)
        pesos = {}
        for numero_da_linha in range(1, linhas + 1):
            linha = criar(
                portal, ia, "definir_linha", plano=plano, nome=f"Linha {numero_da_linha}", descricao="d"
            )
            pesos[linha] = 100 // linhas
            for numero_do_objetivo in range(1, objetivos + 1):
                nome = f"Objetivo {numero_da_linha}.{numero_do_objetivo}"
                objetivo = criar(portal, ia, "definir_objetivo", linha=linha, nome=nome, descricao="d")
                for numero_do_indicador in range(1, indicadores + 1):
                    indicador = criar(
                        portal,
                        ia,
                        "definir_indicador",
                        objetivo=objetivo,
                        nome=f"Indicador {numero_da_linha}.{numero_do_objetivo}.{numero_do_indicador}",
                        descricao="d",
                        tipo="contagem",
                    )
                    for inicio, fim in BIMESTRES[:metricas]:
                        criar(
                            portal,
                            ia,
                            "definir_metrica",
                            indicador=indicador,
                            inicio=inicio,
                            fim=fim,
                            valor=1,
                        )
        criar(portal, ia, "definir_pesos", plano=plano, pesos=pesos)
        criar(portal, ia, "concluir_plano", plano=plano)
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


@when("a pessoa abre a árvore")
def abre_a_arvore(page: Page, request: pytest.FixtureRequest) -> None:
    abrir(page, request.getfixturevalue("endereco_da_interface"))


@when(parsers.parse("a pessoa abre a árvore numa janela de {largura:d} px"), target_fixture="largura")
def abre_numa_janela(page: Page, request: pytest.FixtureRequest, largura: int) -> int:
    page.set_viewport_size({"width": largura, "height": 800})
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    return largura


@when(parsers.re(r'(?:a pessoa )?clica no indicador "(?P<nome>[^"]*)"'), target_fixture="antes")
def clica_no_indicador(page: Page, nome: str) -> list[dict[str, float]]:
    antes = caixas_dos_itens(page)
    indicador_de_nome(page, nome).click()
    return antes


@when("clica no ano")
def clica_no_ano(page: Page) -> None:
    page.locator('[data-item^="plano-"]').click()


@when('fecha o painel pelo botão "Fechar"')
def fecha_pelo_botao(page: Page) -> None:
    painel(page).get_by_role("button", name="Fechar", exact=True).click()


@when("fecha o painel clicando no fundo da tela")
def fecha_pelo_fundo(page: Page) -> None:
    page.mouse.click(10, 10)


@then("a árvore ocupa a janela toda")
def arvore_na_janela_toda(page: Page) -> None:
    janela = page.viewport_size
    assert janela is not None
    assert arvore(page).bounding_box() == {"x": 0, "y": 0, **janela}


@then("o painel não aparece")
def painel_nao_aparece(page: Page) -> None:
    expect(page.locator("#painel")).to_be_hidden()


@then(parsers.parse('"{nome}" e as métricas dele ficam maiores e visíveis fora do painel'))
def ramo_aproximado(page: Page, nome: str, antes: list[dict[str, float]]) -> None:
    indicador = indicador_de_nome(page, nome)
    chave = indicador.get_attribute("data-item")
    metricas = page.locator(f'[data-acima="{chave}"]')
    chaves = [chave, *(ligacao.get_attribute("data-liga") for ligacao in metricas.all())]
    assert len(chaves) == 3
    itens_maiores(page, antes)
    lateral = painel(page).bounding_box()
    assert lateral is not None
    for item in chaves:
        caixa = page.locator(f'[data-item="{item}"] .corpo').bounding_box()
        assert caixa is not None
        assert caixa["x"] >= 0
        assert caixa["y"] >= 0
        assert caixa["x"] + caixa["width"] <= lateral["x"] or caixa["y"] + caixa["height"] <= lateral["y"]


@then("a árvore volta a aparecer inteira, sem item escolhido")
def arvore_inteira_sem_escolha(page: Page) -> None:
    itens_cabem(page)
    expect(page.locator('[aria-selected="true"]')).to_have_count(0)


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
            "linha => { const inicio = linha.getPointAtLength(0);"
            " const fim = linha.getPointAtLength(linha.getTotalLength());"
            " return [linha.dataset.liga, linha.dataset.acima, inicio.x, inicio.y, fim.x, fim.y]; }"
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
    expect(titulo_do_plano(page)).to_have_text(f"Plano de {ano}")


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


@then(parsers.re(r"o painel fica (?P<lugar>embaixo|à direita)$"))
def lugar_do_painel(page: Page, lugar: str, largura: int) -> None:
    caixa, janela = painel(page).bounding_box(), page.viewport_size
    assert caixa is not None
    assert janela is not None
    assert caixa["x"] + caixa["width"] == largura
    assert caixa["y"] + caixa["height"] == janela["height"]
    assert (caixa["x"] == 0) == (lugar == "embaixo")
    assert (caixa["y"] == 0) == (lugar == "à direita")


def separados(um: Cantos, outro: Cantos) -> bool:
    """Dois retângulos inclinados não se tocam se algum lado de um deles serve de fronteira."""
    for retangulo in (um, outro):
        for (x1, y1), (x2, y2) in pairwise(retangulo[:3]):
            projecao_de_um, projecao_do_outro = (
                [x * (x2 - x1) + y * (y2 - y1) for x, y in cantos] for cantos in (um, outro)
            )
            if max(projecao_de_um) <= min(projecao_do_outro) or max(projecao_do_outro) <= min(projecao_de_um):
                return True
    return False


@then("nenhum nome visível se sobrepõe a outro")
def nomes_sem_sobreposicao(page: Page) -> None:
    nomes = page.evaluate(NOMES_VISIVEIS)
    assert nomes
    for posicao, nome in enumerate(nomes):
        for outro in nomes[posicao + 1 :]:
            assert separados(nome, outro)


def arvore(page: Page) -> Locator:
    return page.get_by_role("tree")


def caixas_dos_itens(page: Page) -> list[dict[str, float]]:
    caixas: list[dict[str, float]] = page.evaluate(CAIXAS_DOS_ITENS)
    return caixas


def arrastar(page: Page) -> None:
    area = arvore(page).bounding_box()
    assert area is not None
    page.mouse.move(area["x"] + 10, area["y"] + 10)
    page.mouse.down()
    page.mouse.move(area["x"] + 110, area["y"] + 70, steps=5)
    page.mouse.up()


def item_em_foco(page: Page) -> Locator:
    return page.locator("[data-item]:focus")


def chegar_a_arvore_com_tab(page: Page) -> None:
    for _ in range(10):
        page.keyboard.press("Tab")
        if item_em_foco(page).count():
            return
    pytest.fail("o Tab não chegou à árvore")


@when(parsers.re(r'(?:a pessoa )?usa o botão "(?P<nome>[^"]*)"'), target_fixture="antes")
def usa_o_botao(page: Page, nome: str) -> list[dict[str, float]]:
    antes = caixas_dos_itens(page)
    page.get_by_role("button", name=nome, exact=True).click()
    return antes


@when("a pessoa arrasta a árvore", target_fixture="antes")
def arrasta_a_arvore(page: Page) -> list[dict[str, float]]:
    antes = caixas_dos_itens(page)
    arrastar(page)
    return antes


@then("os itens ficam maiores")
def itens_maiores(page: Page, antes: list[dict[str, float]]) -> None:
    for caixa, anterior in zip(caixas_dos_itens(page), antes, strict=True):
        assert caixa["width"] > anterior["width"]


@then("os itens mudam de lugar na tela")
def itens_mudam_de_lugar(page: Page, antes: list[dict[str, float]]) -> None:
    for caixa, anterior in zip(caixas_dos_itens(page), antes, strict=True):
        assert caixa["x"] > anterior["x"]
        assert caixa["y"] > anterior["y"]


@then("todos os itens voltam a caber na área da árvore")
def itens_cabem(page: Page) -> None:
    area = arvore(page).bounding_box()
    assert area is not None
    for caixa in caixas_dos_itens(page):
        assert caixa["left"] >= area["x"]
        assert caixa["top"] >= area["y"]
        assert caixa["right"] <= area["x"] + area["width"]
        assert caixa["bottom"] <= area["y"] + area["height"]


@when("aproxima e arrasta a árvore", target_fixture="vista")
def aproxima_e_arrasta(page: Page) -> str:
    inicial = arvore(page).get_attribute("viewBox")
    page.get_by_role("button", name="Aproximar", exact=True).click()
    arrastar(page)
    vista = arvore(page).get_attribute("viewBox")
    assert vista is not None
    assert vista != inicial
    return vista


@then(parsers.parse('em até 2 segundos o primeiro registro do painel é "{texto}"'))
def primeiro_registro(page: Page, texto: str) -> None:
    primeiro = painel(page).locator(".registros .texto").first
    expect(primeiro).to_have_text(texto, timeout=PRAZO_DA_ATUALIZACAO)


@then(parsers.parse('"{nome}" continua escolhido, com a árvore na mesma posição e aproximação'))
def continua_escolhido(page: Page, nome: str, vista: str) -> None:
    expect(indicador_de_nome(page, nome)).to_have_attribute("aria-selected", "true")
    expect(painel(page).get_by_role("heading", level=2)).to_have_text(nome)
    expect(arvore(page)).to_have_attribute("viewBox", vista)


@then(parsers.parse('em até 2 segundos o painel mostra o resumo do ano e o aviso "{aviso}"'))
def resumo_e_aviso(page: Page, aviso: str) -> None:
    expect(painel(page).get_by_text(aviso, exact=True)).to_be_visible(timeout=PRAZO_DA_ATUALIZACAO)
    expect(painel(page).get_by_role("heading", level=2)).to_have_text("Plano de 2027")


@then(parsers.re(r'(?:em até 2 segundos )?a tela mostra (?P<textos>"[^"]*"(?: e "[^"]*")*)$'))
def tela_mostra(page: Page, textos: str) -> None:
    for texto in textos_citados(textos):
        mostrado = page.get_by_text(texto, exact=True).filter(visible=True)
        expect(mostrado).to_be_visible(timeout=PRAZO_DA_ATUALIZACAO)


@when("mapa web é encerrado")
def mapa_web_encerrado(processo_da_interface: subprocess.Popen[str]) -> None:
    processo_da_interface.send_signal(signal.SIGINT)
    processo_da_interface.wait(LIMITE_EM_SEGUNDOS)


@then("a árvore continua visível")
def arvore_continua_visivel(page: Page) -> None:
    expect(arvore(page)).to_be_visible()
    expect(nos_do_nivel(page, "metrica")).to_have_count(16)


@when("chega à árvore com Tab")
def chega_com_tab(page: Page) -> None:
    chegar_a_arvore_com_tab(page)
    expect(item_em_foco(page)).to_have_attribute("data-item", "plano-1")


@then("as teclas levam a estes itens:")
def teclas_levam(page: Page, datatable: list[list[str]]) -> None:
    for linha in linhas_da_tabela(datatable):
        page.keyboard.press(TECLAS[linha["tecla"]])
        nivel, identificador = linha["item em foco"].split()
        expect(item_em_foco(page)).to_have_attribute("data-item", f"{NIVEIS[nivel]}-{identificador}")


@then("o item em foco tem um contorno visível")
def contorno_do_foco(page: Page) -> None:
    expect(item_em_foco(page).locator(".destaque")).to_be_visible()
    expect(page.locator('[data-item][tabindex="0"]')).to_have_count(1)


@when(parsers.parse("leva o foco ao indicador {indicador:d} pelo teclado"))
def leva_o_foco(page: Page, indicador: int) -> None:
    chegar_a_arvore_com_tab(page)
    for tecla in ("ArrowRight", "ArrowDown", "ArrowRight", "ArrowRight"):
        page.keyboard.press(tecla)
    expect(item_em_foco(page)).to_have_attribute("data-item", f"indicador-{indicador}")


@when(parsers.re(r"(?:a pessoa )?aperta (?P<tecla>\w+)"))
def aperta(page: Page, tecla: str) -> None:
    page.keyboard.press({"Esc": "Escape"}.get(tecla, tecla))


@then(parsers.parse('o painel mostra os dados de "{nome}"'))
def painel_mostra_os_dados(page: Page, nome: str) -> None:
    expect(painel(page).get_by_role("heading", level=2)).to_have_text(nome)
    mostra_os_textos(page, ["Medida em kg, menor é melhor"])


@when("a pessoa aproxima a árvore até um indicador", target_fixture="indicador_aproximado")
def aproxima_ate_um_indicador(page: Page) -> str:
    indicador = page.locator('[data-item^="indicador-"]').first
    chave = indicador.get_attribute("data-item")
    assert chave is not None
    aproximar_ate(page, indicador)
    return chave


@then("o nome desse indicador fica visível")
def nome_do_indicador_visivel(page: Page, indicador_aproximado: str) -> None:
    expect(page.locator(f'[data-alvo="{indicador_aproximado}"]')).to_be_visible()
    expect(page.locator(f'[data-item="{indicador_aproximado}"]')).to_be_in_viewport()


def centro_na_tela(item: Locator) -> tuple[float, float]:
    caixa = item.locator(".corpo").bounding_box()
    assert caixa is not None
    return caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2


def aproximar_ate(page: Page, item: Locator) -> None:
    for _ in range(12):
        page.mouse.move(*centro_na_tela(item))
        page.mouse.wheel(0, -300)


def criar_plano_desigual(portal: BlockingPortal, ia: Client) -> None:
    plano = criar(portal, ia, "iniciar_plano", ano=2027)
    pesos = {}
    for nome_da_linha, peso, nome_do_objetivo, indicadores, periodos in PLANO_DESIGUAL:
        linha = criar(portal, ia, "definir_linha", plano=plano, nome=nome_da_linha, descricao="d")
        pesos[linha] = peso
        objetivo = criar(portal, ia, "definir_objetivo", linha=linha, nome=nome_do_objetivo, descricao="d")
        for numero in range(1, indicadores + 1):
            indicador = criar(
                portal,
                ia,
                "definir_indicador",
                objetivo=objetivo,
                nome=f"{nome_da_linha} {numero}",
                descricao="d",
                tipo="contagem",
            )
            for inicio, fim in periodos:
                criar(portal, ia, "definir_metrica", indicador=indicador, inicio=inicio, fim=fim, valor=1)
    criar(portal, ia, "definir_pesos", plano=plano, pesos=pesos)
    criar(portal, ia, "concluir_plano", plano=plano)


def titulo_do_plano_vira(page: Page, titulo: str) -> None:
    expect(titulo_do_plano(page)).to_have_text(titulo, timeout=PRAZO_DA_ATUALIZACAO)


def test_plano_desigual_separa_os_itens_e_mostra_todos_os_nomes(
    page: Page, portal: BlockingPortal, ia: Client, request: pytest.FixtureRequest
) -> None:
    criar_plano_desigual(portal, ia)
    page.set_viewport_size({"width": 1280, "height": 800})
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    assert page.evaluate(ITENS_SOBREPOSTOS) == []
    com_nome = page.locator(".nomes text")
    expect(com_nome).to_have_count(11)
    for chave in [nome.get_attribute("data-alvo") for nome in com_nome.all()]:
        page.get_by_role("button", name="Ver tudo", exact=True).click()
        item = page.locator(f'[data-item="{chave}"]')
        aproximar_ate(page, item)
        page.mouse.click(*centro_na_tela(item))
        expect(item).to_have_attribute("aria-selected", "true")
        expect(page.locator(f'[data-alvo="{chave}"]')).to_be_visible()


def test_sem_escolha_no_seletor_a_tela_segue_o_plano_padrao(
    page: Page,
    portal: BlockingPortal,
    ambiente: Ambiente,
    conectar_ia: ConectarIA,
    request: pytest.FixtureRequest,
) -> None:
    with conectar_ia() as ia:
        criar(portal, ia, "iniciar_plano", ano=2027)
    ambiente["MAPA_AGORA"] = "2028-01-05T12:00:00-03:00"
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    titulo_do_plano_vira(page, "Plano de 2027")
    with conectar_ia(hoje="2028-01-05") as ia:
        criar(portal, ia, "iniciar_plano", ano=2028)
        titulo_do_plano_vira(page, "Plano de 2028")


def test_plano_escolhido_fica_ate_ser_removido(
    page: Page,
    portal: BlockingPortal,
    ambiente: Ambiente,
    ia: Client,
    request: pytest.FixtureRequest,
) -> None:
    montar_historia(portal, ia)
    definir_pesos_da_historia(portal, ia)
    criar(portal, ia, "concluir_plano", plano=1)
    escolhido = criar(portal, ia, "iniciar_plano", ano=2028)
    ambiente["MAPA_AGORA"] = "2027-07-10T12:00:00-03:00"
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    escolhe_o_plano(page, "2028, em montagem")
    titulo_do_plano_vira(page, "Plano de 2028")
    criar(portal, ia, "definir_linha", plano=escolhido, nome="Estudos", descricao="d")
    expect(nos_do_nivel(page, "linha")).to_have_count(1, timeout=PRAZO_DA_ATUALIZACAO)
    titulo_do_plano_vira(page, "Plano de 2028")
    chamar(portal, ia, "remover_item", tipo="plano", id=escolhido)
    titulo_do_plano_vira(page, "Plano de 2027")
    criar(portal, ia, "iniciar_plano", ano=2028)
    expect(page.get_by_role("option")).to_have_count(2, timeout=PRAZO_DA_ATUALIZACAO)
    titulo_do_plano_vira(page, "Plano de 2027")


def test_clicar_num_item_leva_a_arvore_ate_ele_com_movimento(
    page: Page, request: pytest.FixtureRequest, portal: BlockingPortal, ia: Client
) -> None:
    montar_historia(portal, ia)
    page.emulate_media(reduced_motion="no-preference")
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    corpo = no_da_arvore(page, "indicador 5").locator(".corpo")
    antes = corpo.bounding_box()
    assert antes is not None
    no_da_arvore(page, "indicador 5").click()
    page.wait_for_function(
        "([corpo, largura]) => corpo.getBoundingClientRect().width > 1.5 * largura",
        arg=[corpo.element_handle(), antes["width"]],
    )
    expect(corpo).to_be_in_viewport(ratio=1)


def test_nomes_sao_posicionados_com_as_fontes_ja_carregadas(
    page: Page, request: pytest.FixtureRequest, portal: BlockingPortal, ia: Client
) -> None:
    montar_historia(portal, ia)
    page.add_init_script(
        "new MutationObserver(() => {"
        "  if (document.querySelector('.nomes')) window.fontesNoDesenho ??="
        "    [...document.fonts].map((fonte) => fonte.status);"
        "}).observe(document, { childList: true, subtree: true })"
    )
    abrir(page, request.getfixturevalue("endereco_da_interface"))
    assert page.evaluate("window.fontesNoDesenho") == ["loaded"] * 3
    nomes_sem_sobreposicao(page)
