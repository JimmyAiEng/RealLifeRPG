"""Os passos de `02-registrar-valores.feature`."""

import ast
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from pytest_bdd import given, parsers, scenarios, then, when

from tests.e2e.conftest import (
    HISTORIA,
    PERIODOS,
    Ambiente,
    ConectarIA,
    Resposta,
    chamar,
    concluir_historia,
    criar,
    enviar,
    montar_historia,
    ver_plano,
)

FEATURE = "02-registrar-valores.feature"

pytestmark = pytest.mark.usefixtures("data_do_teste")


scenarios(FEATURE)


def linhas_da_tabela(datatable: list[list[str]]) -> list[dict[str, str]]:
    return [dict(zip(datatable[0], linha, strict=True)) for linha in datatable[1:]]


def numero(celula: str) -> Any:
    return None if celula == "nulo" else ast.literal_eval(celula)


def metrica_esperada(linha: dict[str, str]) -> Resposta:
    return {
        "id": int(linha["métrica"]),
        "antes": numero(linha["antes"]),
        "depois": numero(linha["depois"]),
        "alvo": numero(linha["alvo"]),
        "progresso": linha["progresso"],
    }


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


def indicador_listado(resposta: Resposta, indicador: int) -> Resposta:
    (achado,) = [item for item in resposta["indicadores"] if item["id"] == indicador]
    return dict(achado)


@given("um banco vazio")
def banco_vazio(pasta: Path) -> None:
    assert not list(pasta.iterdir())


@given(parsers.parse("um plano concluído em que a métrica 1, de Cafés, vale {valor:d}"))
def cafes_com_outro_alvo(portal: BlockingPortal, ia: Client, valor: int) -> None:
    montar_historia(portal, ia, {"Cafés": (valor, 12)})
    concluir_historia(portal, ia)


@given(
    parsers.parse(
        "um plano concluído em que Cafés também tem a métrica 17, "
        'de "{inicio}" a "{fim}", com valor {valor:d}'
    )
)
def cafes_com_metrica_do_ano(portal: BlockingPortal, ia: Client, inicio: str, fim: str, valor: int) -> None:
    montar_historia(portal, ia)
    metrica = criar(portal, ia, "definir_metrica", indicador=1, inicio=inicio, fim=fim, valor=valor)
    assert metrica == 17
    concluir_historia(portal, ia)


@given(
    parsers.parse(
        'um plano concluído com o indicador 9, "Variação do ritmo", medida em segundos, menor é melhor, '
        'e a métrica 17, de "{inicio}" a "{fim}", com valor {valor:d}'
    )
)
def variacao_do_ritmo(portal: BlockingPortal, ia: Client, inicio: str, fim: str, valor: int) -> None:
    montar_historia(portal, ia)
    indicador = criar(
        portal,
        ia,
        "definir_indicador",
        objetivo=3,
        nome="Variação do ritmo",
        descricao="Diferença para o ritmo de referência",
        tipo="medida",
        unidade="segundos",
        direcao="menor",
    )
    assert indicador == 9
    metrica = criar(portal, ia, "definir_metrica", indicador=indicador, inicio=inicio, fim=fim, valor=valor)
    assert metrica == 17
    concluir_historia(portal, ia)


@given(
    parsers.parse(
        "um plano concluído em que {nome} só tem a métrica {metrica:d}, "
        'de "{inicio}" a "{fim}", com valor {valor:d}'
    )
)
def indicador_com_um_periodo(  # noqa: PLR0913, PLR0917
    portal: BlockingPortal, ia: Client, nome: str, metrica: int, inicio: str, fim: str, valor: int
) -> None:
    valores = tuple(valor if periodo == (inicio, fim) else None for periodo in PERIODOS)
    montar_historia(portal, ia, {nome: valores})
    concluir_historia(portal, ia)
    (metricas,) = [
        indicador["metricas"]
        for linha in ver_plano(portal, ia)["linhas"]
        for objetivo in linha["objetivos"]
        for indicador in objetivo["indicadores"]
        if indicador["nome"] == nome
    ]
    assert [(item["id"], item["inicio"], item["fim"]) for item in metricas] == [(metrica, inicio, fim)]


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


@when("a IA registra, em ordem:")
def ia_registra_em_ordem(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], datatable: list[list[str]]
) -> None:
    respostas.extend(registrar_linha(portal, ia, linha) for linha in linhas_da_tabela(datatable))


@when(parsers.parse("as duas IAs enviam {comando} ao mesmo tempo"))
def as_duas_ias_enviam(
    portal: BlockingPortal, ia: Client, nova_ia: Client, respostas: list[Resposta], comando: str
) -> None:
    with ThreadPoolExecutor(2) as executor:
        respostas.extend(executor.map(lambda conexao: enviar(portal, conexao, comando), [ia, nova_ia]))


@then("as instruções do servidor pedem listar_indicadores antes de registrar")
def instrucoes_pedem_listar(instrucoes: str) -> None:
    assert "Antes de registrar_valor, chame listar_indicadores" in instrucoes


@then(
    parsers.parse(
        'a resposta traz o plano {plano:d}, o ano {ano:d}, hoje "{hoje}" '
        "e os indicadores {primeiro:d} a {ultimo:d}"
    )
)
def traz_o_plano(  # noqa: PLR0913, PLR0917
    respostas: list[Resposta], plano: int, ano: int, hoje: str, primeiro: int, ultimo: int
) -> None:
    resposta = respostas[-1]
    assert resposta["status"] == "success", resposta
    assert (resposta["plano"], resposta["ano"], resposta["hoje"]) == (plano, ano, hoje)
    assert [item["id"] for item in resposta["indicadores"]] == list(range(primeiro, ultimo + 1))


@then("cada indicador traz nome, descrição, linha, objetivo e tipo")
def indicadores_descritos(respostas: list[Resposta]) -> None:
    campos = ("nome", "descricao", "linha", "objetivo", "tipo")
    esperados = [
        (nome, descricao, linha, objetivo, tipo)
        for (linha, _), objetivos in HISTORIA.items()
        for (objetivo, _), indicadores in objetivos.items()
        for nome, descricao, tipo, *_ in indicadores
    ]
    mostrados = [tuple(item[campo] for campo in campos) for item in respostas[-1]["indicadores"]]
    assert mostrados == esperados


@then("estes indicadores mostram:")
def indicadores_mostram(respostas: list[Resposta], datatable: list[list[str]]) -> None:
    for linha in linhas_da_tabela(datatable):
        indicador = indicador_listado(respostas[-1], int(linha["indicador"]))
        assert indicador.get("unidade", "") == linha["unidade"]
        assert indicador.get("direcao", "") == linha["direcao"]
        assert indicador["metricas"] == [
            {
                "id": int(linha["métrica"]),
                "inicio": linha["inicio"],
                "fim": linha["fim"],
                "atual": numero(linha["atual"]),
                "alvo": numero(linha["alvo"]),
                "progresso": linha["progresso"],
            }
        ]


@then(parsers.parse('cada indicador mostra só a métrica de "{inicio}" a "{fim}"'))
def so_a_metrica_do_periodo(respostas: list[Resposta], inicio: str, fim: str) -> None:
    periodos = [
        [(metrica["inicio"], metrica["fim"]) for metrica in indicador["metricas"]]
        for indicador in respostas[-1]["indicadores"]
    ]
    assert periodos == [[(inicio, fim)]] * 8


@then(
    parsers.parse(
        'o indicador {indicador:d} mostra a métrica {metrica:d} com atual {atual} e progresso "{progresso}"'
    )
)
def indicador_mostra_a_metrica(
    respostas: list[Resposta], indicador: int, metrica: int, atual: str, progresso: str
) -> None:
    (mostrada,) = indicador_listado(respostas[-1], indicador)["metricas"]
    assert (mostrada["id"], mostrada["atual"], mostrada["progresso"]) == (metrica, numero(atual), progresso)


@then(parsers.parse("o listar_indicadores mostra a métrica {metrica:d} com atual {atual:d}"))
def listar_mostra_o_atual(portal: BlockingPortal, ia: Client, metrica: int, atual: int) -> None:
    indicadores = chamar(portal, ia, "listar_indicadores")["indicadores"]
    atuais = [
        item["atual"] for indicador in indicadores for item in indicador["metricas"] if item["id"] == metrica
    ]
    assert atuais == [atual]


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


@then("a resposta mostra estas métricas:")
def mostra_estas_metricas(respostas: list[Resposta], datatable: list[list[str]]) -> None:
    assert respostas[-1]["status"] == "success", respostas[-1]
    assert respostas[-1]["metricas"] == [metrica_esperada(linha) for linha in linhas_da_tabela(datatable)]


@then(parsers.parse('a resposta tem status "success", ID {identificador:d} e nenhuma métrica'))
def aceito_sem_metrica(respostas: list[Resposta], identificador: int) -> None:
    assert respostas[-1] == {"status": "success", "id": identificador, "metricas": []}


@then(parsers.parse('a resposta tem status "success" e ID {identificador:d}, sem aviso'))
def aceito_sem_aviso(respostas: list[Resposta], identificador: int) -> None:
    resposta = respostas[-1]
    assert set(resposta) == {"status", "id", "metricas"}, resposta
    assert (resposta["status"], resposta["id"]) == ("success", identificador)


@then('uma resposta tem status "success" e a outra tem status "error"')
def um_sucesso_e_um_erro(respostas: list[Resposta]) -> None:
    assert sorted(resposta["status"] for resposta in respostas) == ["error", "success"]


@then("nada foi gravado")
def nada_foi_gravado(portal: BlockingPortal, conectar_ia: ConectarIA, respostas: list[Resposta]) -> None:
    aceitos = sum(resposta["status"] == "success" and "id" in resposta for resposta in respostas)
    with conectar_ia(hoje="2027-12-31") as ia:
        if ver_plano(portal, ia)["estado"] == "em montagem":
            criar(portal, ia, "concluir_plano", plano=1)
        proximo = criar(
            portal, ia, "registrar_valor", indicador=1, data="2027-12-31", valor=1, texto="Conferência"
        )
    assert proximo == aceitos + 1


def test_logs_nao_mostram_textos_nem_valores_dos_registros(
    portal: BlockingPortal, conectar_ia: ConectarIA, ambiente: Ambiente, tmp_path: Path
) -> None:
    ambiente["MAPA_LOG"] = "DEBUG"
    arquivo_de_log = tmp_path / "log.txt"
    with arquivo_de_log.open("w", encoding="utf-8") as log, conectar_ia(hoje="2027-02-10", log=log) as ia:
        montar_historia(portal, ia)
        concluir_historia(portal, ia)
        envios = [
            (1, "2027-02-09", 918273, "Segredo"),
            (1, "2027-02-09", 918273, "Segredo"),
            (5, "2027-02-09", 736455, "Sigilo"),
            (5, "2027-02-11", 564738, "Oculto"),
            (1, "2027-02-09", 4.65738, "Reservado"),
        ]
        situacoes = [
            chamar(portal, ia, "registrar_valor", indicador=indicador, data=data, valor=valor, texto=texto)[
                "status"
            ]
            for indicador, data, valor, texto in envios
        ]
        chamar(portal, ia, "listar_indicadores")
    assert situacoes == ["success", "error", "success", "error", "error"]
    registrado = arquivo_de_log.read_text(encoding="utf-8")
    assert "Servidor MCP pronto" in registrado
    for dado in ("Segredo", "Sigilo", "Oculto", "Reservado", "918273", "736455", "564738", "4.65738"):
        assert dado not in registrado
