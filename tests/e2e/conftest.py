"""Usa o software por fora: processos reais, cliente MCP real e navegador real."""

import ast
import math
import os
import re
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any, TextIO, cast

import playwright
import pytest
from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import Locator, Page, expect
from pytest_bdd import given, parsers, then, when

COMANDO = str(Path(sys.executable).parent / "mapa")
LIMITE_EM_SEGUNDOS = 30
PRAZO_DA_ATUALIZACAO = 2000
NIVEIS = {"linha": "linha", "objetivo": "objetivo", "indicador": "indicador", "métrica": "metrica"}
ITENS_SOBREPOSTOS = """
    () => {
        const itens = [...document.querySelectorAll("#arvore [data-item]")].map((item) => {
            const { x, y, width } = item.querySelector(".corpo").getBoundingClientRect();
            const raio = width / 2;
            return { chave: item.dataset.item, x: x + raio, y: y + raio, raio };
        });
        return itens.flatMap((um, posicao) =>
            itens
                .slice(posicao + 1)
                .filter((outro) => Math.hypot(um.x - outro.x, um.y - outro.y) < um.raio + outro.raio)
                .map((outro) => `${um.chave} sobre ${outro.chave}`),
        );
    }
"""

Ambiente = dict[str, str]
ConectarIA = Callable[..., AbstractContextManager[Client]]
RodarComando = Callable[..., subprocess.CompletedProcess[str]]
Resposta = dict[str, Any]

PERIODOS = (("2027-01-01", "2027-06-30"), ("2027-07-01", "2027-12-31"))
ValoresPorPeriodo = tuple[int | None, ...]
Indicadores = tuple[tuple[str, str, str, str | None, str | None, ValoresPorPeriodo], ...]

HISTORIA: dict[tuple[str, str], dict[tuple[str, str], Indicadores]] = {
    ("Carreira", "Desenvolvimento da carreira"): {
        ("Aumentar networking", "Conhecer mais pessoas de outras áreas"): (
            ("Cafés", "Cafés com pessoas de outras áreas", "contagem", None, None, (12, 12)),
            ("Eventos", "Eventos da área em que esteve presente", "contagem", None, None, (2, 2)),
        ),
        ("Comprovar qualificação", "Obter certificações reconhecidas"): (
            ("Simulados", "Simulados completos feitos", "contagem", None, None, (3, 3)),
            ("Certificações", "Certificações obtidas", "contagem", None, None, (1, 1)),
        ),
    },
    ("Pessoal", "Melhoria da qualidade de vida"): {
        ("Melhorar o condicionamento", "Ter mais força e menos peso"): (
            ("Peso", "Peso corporal", "medida", "kg", "menor", (85, 80)),
            ("Barras seguidas", "Barras feitas sem parar", "medida", "repetições", "maior", (5, 10)),
        ),
        ("Ter mais lazer", "Reservar tempo para o que faz bem"): (
            ("Livros lidos", "Livros lidos até o fim", "contagem", None, None, (6, 6)),
            ("Viagens curtas", "Viagens de até três dias", "contagem", None, None, (1, 1)),
        ),
    },
}


def usar_outro_node_se_o_do_playwright_nao_abrir() -> None:
    """O Node do Playwright exige a libatomic, que falta em imagens mínimas como a da Fabriquinha."""
    node_do_playwright = Path(playwright.__file__).parent / "driver" / "node"
    node_do_sistema = shutil.which("node")
    abriu = (
        subprocess.run([node_do_playwright, "--version"], capture_output=True, check=False).returncode == 0
    )
    if not abriu and node_do_sistema:
        os.environ.setdefault("PLAYWRIGHT_NODEJS_PATH", node_do_sistema)


usar_outro_node_se_o_do_playwright_nao_abrir()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any]) -> dict[str, Any]:
    """Sem animação, a posição dos itens já é a final logo depois de cada ação."""
    return browser_context_args | {"reduced_motion": "reduce"}


@pytest.fixture
def pasta(tmp_path: Path) -> Path:
    """A pasta de dados do teste, ainda vazia."""
    pasta = tmp_path / "dados"
    pasta.mkdir()
    return pasta


@pytest.fixture
def ambiente(pasta: Path) -> Ambiente:
    """As variáveis que cada processo do teste recebe."""
    herdadas = {nome: valor for nome, valor in os.environ.items() if not nome.startswith("MAPA_")}
    return herdadas | {"MAPA_DADOS": str(pasta)}


@pytest.fixture
def portal() -> Iterator[BlockingPortal]:
    """Roda o cliente MCP, que é assíncrono, a partir de passos síncronos."""
    with start_blocking_portal() as portal:
        yield portal


@pytest.fixture
def conectar_ia(portal: BlockingPortal, ambiente: Ambiente) -> ConectarIA:
    """Abre uma conexão MCP com um processo próprio."""

    def conectar(hoje: str | None = None, log: TextIO = sys.stderr) -> AbstractContextManager[Client]:
        data_fixa = {"MAPA_AGORA": f"{hoje}T12:00:00-03:00"} if hoje else {}
        servidor = StdioServerParameters(command=COMANDO, args=["mcp"], env=ambiente | data_fixa)
        transporte = stdio_client(servidor, errlog=log)
        return portal.wrap_async_context_manager(Client(transporte, read_timeout_seconds=LIMITE_EM_SEGUNDOS))

    return conectar


@pytest.fixture
def rodar(ambiente: Ambiente) -> RodarComando:
    """Roda o comando até o fim."""

    def rodar(
        *argumentos: str, entrada: str | None = None, variaveis: Mapping[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [COMANDO, *argumentos],
            env=ambiente | dict(variaveis or {}),
            input=entrada,
            capture_output=True,
            text=True,
            timeout=LIMITE_EM_SEGUNDOS,
            check=False,
        )

    return rodar


@pytest.fixture
def processo_da_interface(ambiente: Ambiente) -> Iterator[subprocess.Popen[str]]:
    """Abre `mapa web` numa porta livre e o encerra como a pessoa faria, com Ctrl+C."""
    with subprocess.Popen(
        [COMANDO, "web", "--porta", "0"], env=ambiente, stdout=subprocess.PIPE, text=True
    ) as processo:
        yield processo
        processo.send_signal(signal.SIGINT)
        assert processo.wait(LIMITE_EM_SEGUNDOS) == 130


@pytest.fixture
def endereco_da_interface(processo_da_interface: subprocess.Popen[str]) -> str:
    assert processo_da_interface.stdout is not None
    return processo_da_interface.stdout.readline().strip().removeprefix("Interface em ")


def chamar(portal: BlockingPortal, ia: Client, ferramenta: str, /, **campos: object) -> Resposta:
    resultado = portal.call(ia.call_tool, ferramenta, campos)
    assert not resultado.is_error, resultado.content
    assert resultado.structured_content is not None
    return cast("Resposta", resultado.structured_content)


def ler_comando(comando: str) -> tuple[str, dict[str, Any]]:
    """Lê `ferramenta(campo=valor)` como a tabela do cenário escreve."""
    expandido = re.sub(r"<(\d+) letras>", lambda achado: repr("a" * int(achado[1])), comando)
    chamada = ast.parse(expandido, mode="eval").body
    assert isinstance(chamada, ast.Call)
    assert isinstance(chamada.func, ast.Name)
    return chamada.func.id, {str(campo.arg): ast.literal_eval(campo.value) for campo in chamada.keywords}


def enviar(portal: BlockingPortal, ia: Client, comando: str) -> Resposta:
    ferramenta, campos = ler_comando(comando)
    return chamar(portal, ia, ferramenta, **campos)


def criar(portal: BlockingPortal, ia: Client, ferramenta: str, /, **campos: object) -> int:
    resposta = chamar(portal, ia, ferramenta, **campos)
    assert resposta["status"] == "success", resposta
    return int(resposta["id"])


def ver_plano(portal: BlockingPortal, ia: Client, plano: int = 1) -> Resposta:
    return chamar(portal, ia, "ver_plano", plano=plano)


def com_intermediarios(objetivos: list[Resposta]) -> list[Resposta]:
    return [
        item for objetivo in objetivos for item in (objetivo, *com_intermediarios(objetivo["intermediarios"]))
    ]


def itens(plano: Resposta) -> dict[str, list[Resposta]]:
    """Os itens de cada nível do plano, em listas."""
    linhas = plano["linhas"]
    objetivos = [objetivo for linha in linhas for objetivo in com_intermediarios(linha["objetivos"])]
    indicadores = [indicador for objetivo in objetivos for indicador in objetivo["indicadores"]]
    metricas = [metrica for indicador in indicadores for metrica in indicador["metricas"]]
    return {"linhas": linhas, "objetivos": objetivos, "indicadores": indicadores, "metricas": metricas}


def peso_na_tabela(peso: float | None) -> str:
    return "nulo" if peso is None else f"{peso:g}".replace(".", ",")


def montar_historia(
    portal: BlockingPortal, ia: Client, variacoes: Mapping[str, ValoresPorPeriodo] | None = None
) -> None:
    """Monta o plano da história.

    Uma variação troca os valores de um indicador por período; `None` deixa o período sem métrica.
    """
    plano = criar(portal, ia, "iniciar_plano", ano=2027)
    for (nome_da_linha, descricao_da_linha), objetivos in HISTORIA.items():
        linha = criar(
            portal, ia, "definir_linha", plano=plano, nome=nome_da_linha, descricao=descricao_da_linha
        )
        for (nome_do_objetivo, descricao_do_objetivo), indicadores in objetivos.items():
            objetivo = criar(
                portal,
                ia,
                "definir_objetivo",
                linha=linha,
                nome=nome_do_objetivo,
                descricao=descricao_do_objetivo,
            )
            for nome, descricao, tipo, unidade, direcao, valores in indicadores:
                indicador = criar(
                    portal,
                    ia,
                    "definir_indicador",
                    objetivo=objetivo,
                    nome=nome,
                    descricao=descricao,
                    tipo=tipo,
                    unidade=unidade,
                    direcao=direcao,
                )
                for (inicio, fim), valor in zip(PERIODOS, (variacoes or {}).get(nome, valores), strict=True):
                    if valor is not None:
                        criar(
                            portal,
                            ia,
                            "definir_metrica",
                            indicador=indicador,
                            inicio=inicio,
                            fim=fim,
                            valor=valor,
                        )


def definir_pesos_da_historia(portal: BlockingPortal, ia: Client) -> None:
    criar(portal, ia, "definir_pesos", plano=1, pesos={1: 70, 2: 30})


def concluir_historia(portal: BlockingPortal, ia: Client) -> None:
    definir_pesos_da_historia(portal, ia)
    criar(portal, ia, "concluir_plano", plano=1)


def linhas_da_tabela(datatable: list[list[str]]) -> list[dict[str, str]]:
    return [dict(zip(datatable[0], linha, strict=True)) for linha in datatable[1:]]


def numero(celula: str) -> Any:
    return None if celula == "nulo" else ast.literal_eval(celula)


def registrar_linha(portal: BlockingPortal, ia: Client, linha: dict[str, str]) -> Resposta:
    return chamar(
        portal,
        ia,
        "registrar_valor",
        indicador=int(linha["indicador"]),
        data=linha["data"],
        valor=numero(linha["valor"]),
        texto=linha["texto"],
    )


@pytest.fixture
def data_do_teste(ambiente: Ambiente) -> None:
    ambiente["MAPA_AGORA"] = "2026-12-29T12:00:00-03:00"


@pytest.fixture
def ia(conectar_ia: ConectarIA) -> Iterator[Client]:
    with conectar_ia() as ia:
        yield ia


@pytest.fixture
def respostas() -> list[Resposta]:
    return []


@given("o plano da história em montagem, com pesos 70 e 30")
def historia_com_pesos(portal: BlockingPortal, ia: Client) -> None:
    montar_historia(portal, ia)
    definir_pesos_da_historia(portal, ia)


@given("o plano da história concluído", target_fixture="plano_anterior")
def historia_concluida(portal: BlockingPortal, ia: Client) -> Resposta:
    montar_historia(portal, ia)
    concluir_historia(portal, ia)
    return ver_plano(portal, ia)


@given(parsers.parse('a data "{data}"'), target_fixture="ia")
@when(parsers.parse('a data passa a ser "{data}"'), target_fixture="ia")
def ia_em_outra_data(conectar_ia: ConectarIA, ambiente: Ambiente, data: str) -> Iterator[Client]:
    ambiente["MAPA_AGORA"] = f"{data}T12:00:00-03:00"
    with conectar_ia() as ia:
        yield ia


@given("uma nova IA conectada", target_fixture="nova_ia")
def nova_ia_conectada(conectar_ia: ConectarIA) -> Iterator[Client]:
    with conectar_ia() as nova_ia:
        yield nova_ia


@given("estes registros:")
def estes_registros(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], datatable: list[list[str]]
) -> None:
    for linha in linhas_da_tabela(datatable):
        respostas.append(registrar_linha(portal, ia, linha))
        assert respostas[-1]["status"] == "success", respostas[-1]


@when("uma IA se conecta", target_fixture="instrucoes")
def uma_ia_se_conecta(ia: Client) -> str | None:
    return ia.instructions


@then("as instruções do servidor pedem listar_indicadores antes de registrar")
def instrucoes_pedem_listar(instrucoes: str) -> None:
    assert "Antes de registrar_valor, chame listar_indicadores" in instrucoes


@when(parsers.parse("a IA envia {comando}"))
def ia_envia(portal: BlockingPortal, ia: Client, respostas: list[Resposta], comando: str) -> None:
    respostas.append(enviar(portal, ia, comando))


@then(parsers.parse('o estado é "{estado}"'))
def estado_e(respostas: list[Resposta], estado: str) -> None:
    assert respostas[-1]["estado"] == estado, respostas[-1]


@then(parsers.parse('a resposta tem status "{status}"'))
def resposta_tem_status(respostas: list[Resposta], status: str) -> None:
    assert respostas[-1]["status"] == status, respostas[-1]


@then(parsers.parse('a mensagem é "{mensagem}"'))
def mensagem_e(respostas: list[Resposta], mensagem: str) -> None:
    sem_a_lista = {campo: valor for campo, valor in respostas[-1].items() if campo != "falta"}
    assert sem_a_lista == {"status": "error", "mensagem": mensagem}


@then(parsers.parse("o ver_plano mostra a métrica {metrica:d} com valor {valor:d}"))
def mostra_o_valor_da_metrica(portal: BlockingPortal, ia: Client, metrica: int, valor: int) -> None:
    metricas = itens(ver_plano(portal, ia))["metricas"]
    assert [item["valor"] for item in metricas if item["id"] == metrica] == [valor]


@then(parsers.parse('o que falta é "{falta}"'))
def o_que_falta_e(respostas: list[Resposta], falta: str) -> None:
    assert " ".join(respostas[-1]["falta"]) == falta


def metrica_esperada(linha: dict[str, str]) -> Resposta:
    return {
        "id": int(linha["métrica"]),
        "antes": numero(linha["antes"]),
        "depois": numero(linha["depois"]),
        "alvo": numero(linha["alvo"]),
        "progresso": linha["progresso"],
    }


@given("um banco vazio")
def banco_vazio(pasta: Path) -> None:
    assert not list(pasta.iterdir())


@when("a IA registra, em ordem:")
def ia_registra_em_ordem(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], datatable: list[list[str]]
) -> None:
    respostas.extend(registrar_linha(portal, ia, linha) for linha in linhas_da_tabela(datatable))


@then("as respostas são:")
def as_respostas_sao(respostas: list[Resposta], datatable: list[list[str]]) -> None:
    assert respostas == [
        {"status": "success", "id": int(linha["id"]), "metricas": [metrica_esperada(linha)]}
        for linha in linhas_da_tabela(datatable)
    ]


@then(parsers.parse('a métrica {metrica:d} passa de {antes} para {depois}, com progresso "{progresso}"'))
def metrica_passa(respostas: list[Resposta], metrica: int, antes: str, depois: str, progresso: str) -> None:
    assert respostas[-1]["status"] == "success", respostas[-1]
    (mostrada,) = respostas[-1]["metricas"]
    assert (mostrada["id"], mostrada["antes"], mostrada["depois"], mostrada["progresso"]) == (
        metrica,
        numero(antes),
        numero(depois),
        progresso,
    )


@when(parsers.parse("as duas IAs enviam {comando} ao mesmo tempo"))
def as_duas_ias_enviam(
    portal: BlockingPortal, ia: Client, nova_ia: Client, respostas: list[Resposta], comando: str
) -> None:
    with ThreadPoolExecutor(2) as executor:
        respostas.extend(executor.map(lambda conexao: enviar(portal, conexao, comando), [ia, nova_ia]))


@then('uma resposta tem status "success" e a outra tem status "error"')
def um_sucesso_e_um_erro(respostas: list[Resposta]) -> None:
    assert sorted(resposta["status"] for resposta in respostas[-2:]) == ["error", "success"]


@then(parsers.parse('a resposta tem status "success", ID {identificador:d} e nenhuma métrica'))
def aceito_sem_metrica(respostas: list[Resposta], identificador: int) -> None:
    assert respostas[-1] == {"status": "success", "id": identificador, "metricas": []}


@given(parsers.parse("o indicador {indicador:d}, Viagens curtas, removido com motivo"))
def indicador_removido(portal: BlockingPortal, ia: Client, indicador: int) -> None:
    resposta = chamar(
        portal, ia, "remover_item", tipo="indicador", id=indicador, motivo="Ajuste no meio do ano"
    )
    assert resposta["status"] == "success", resposta


def abrir(page: Page, endereco: str) -> None:
    page.goto(endereco)
    pronta = page.get_by_role("tree").or_(page.get_by_text("Nenhum plano ainda"))
    expect(pronta.filter(visible=True)).to_be_visible()


def no_da_arvore(page: Page, item: str) -> Locator:
    nivel, identificador = item.split()
    return page.locator(f'[data-item="{NIVEIS[nivel]}-{identificador}"]')


def indicador_de_nome(page: Page, nome: str) -> Locator:
    return page.get_by_role("treeitem", name=f"{nome}, indicador", exact=True)


def painel(page: Page) -> Locator:
    return page.get_by_role("complementary")


@then(parsers.parse('a métrica {metrica:d} mostra progresso "{progresso}"'))
def metrica_mostra_progresso(page: Page, metrica: int, progresso: str) -> None:
    expect(no_da_arvore(page, f"métrica {metrica}").locator(".numero")).to_have_text(progresso)


@then("as instruções do servidor contêm:")
def instrucoes_contem(instrucoes: str, docstring: str) -> None:
    assert docstring in instrucoes


@then(parsers.parse('o servidor oferece as ferramentas "{primeira}" e "{segunda}", citadas no roteiro'))
def ferramentas_citadas_existem(
    portal: BlockingPortal, ia: Client, roteiro: str, primeira: str, segunda: str
) -> None:
    oferecidas = {ferramenta.name for ferramenta in portal.call(ia.list_tools).tools}
    citadas = set(re.findall(r"\b\w+_\w+\b", roteiro)) - {"ultimo_registro"}
    assert citadas == {primeira, segunda}
    assert citadas <= oferecidas


@given("o plano da história em montagem, sem pesos", target_fixture="plano_anterior")
def historia_sem_pesos(portal: BlockingPortal, ia: Client) -> Resposta:
    montar_historia(portal, ia)
    return ver_plano(portal, ia)


@then("o plano continua como estava")
def plano_como_estava(portal: BlockingPortal, ia: Client, plano_anterior: Resposta) -> None:
    assert ver_plano(portal, ia) == plano_anterior


@then(parsers.parse('a resposta tem status "success" e ID {identificador:d}'))
def aceito_com_id(respostas: list[Resposta], identificador: int) -> None:
    assert respostas[-1] == {"status": "success", "id": identificador}


def nos_do_nivel(page: Page, nivel: str) -> Locator:
    return page.locator(f'[data-item^="{nivel}-"]')


def textos_citados(trecho: str) -> list[str]:
    return re.findall(r'"([^"]*)"', trecho)


def mostra_os_textos(page: Page, textos: list[str]) -> None:
    for texto in textos:
        expect(painel(page).get_by_text(texto, exact=True)).to_be_visible()


def centro(no: Locator) -> tuple[float, float]:
    x, y = no.evaluate("no => [no.transform.baseVal[0].matrix.e, no.transform.baseVal[0].matrix.f]")
    return x, y


@when("a pessoa abre a árvore")
def abre_a_arvore(page: Page, request: pytest.FixtureRequest) -> None:
    abrir(page, request.getfixturevalue("endereco_da_interface"))


@when(parsers.re(r"clica no item (?P<item>\S+ \d+)"))
def clica_no_item(page: Page, item: str) -> None:
    no_da_arvore(page, item).click()


@then(
    parsers.re(
        r"os anéis, do centro para fora, mostram (?P<linhas>\d+) linhas, (?P<objetivos>\d+) objetivos,"
        r"(?: (?P<intermediarios>\d+) intermediário,)? (?P<indicadores>\d+) indicadores"
        r" e (?P<metricas>\d+) métricas"
    )
)
def mostram_os_aneis(  # noqa: PLR0913, PLR0917
    page: Page, linhas: str, objetivos: str, intermediarios: str | None, indicadores: str, metricas: str
) -> None:
    ano = centro(page.locator('[data-item^="plano-"]'))
    aneis = [
        (".nivel-linha", linhas),
        (".nivel-objetivo:not(.intermediario)", objetivos),
        (".intermediario", intermediarios or "0"),
        (".nivel-indicador", indicadores),
        (".nivel-metrica", metricas),
    ]
    raio_anterior = 0.0
    for seletor, quantos in aneis:
        nos = page.locator(seletor)
        expect(nos).to_have_count(int(quantos))
        raios = [math.dist(ano, centro(no)) for no in nos.all()]
        if raios:
            assert min(raios) > raio_anterior
            assert max(raios) - min(raios) < 0.01
            raio_anterior = max(raios)
    assert page.locator(".anel").count() == sum(quantos != "0" for _, quantos in aneis)


@then(parsers.re(r'o painel mostra (?P<textos>"[^"]*"(?:(?:, | e )"[^"]*")*)$'))
def painel_mostra(page: Page, textos: str) -> None:
    mostra_os_textos(page, textos_citados(textos))


@then(parsers.re(r'o painel mostra o caminho "(?P<caminho>[^"]*)" e o título "(?P<titulo>[^"]*)"'))
def caminho_e_titulo(page: Page, caminho: str, titulo: str) -> None:
    expect(painel(page).get_by_role("heading", level=2)).to_have_text(titulo)
    expect(painel(page).locator("nav")).to_have_text(caminho)
