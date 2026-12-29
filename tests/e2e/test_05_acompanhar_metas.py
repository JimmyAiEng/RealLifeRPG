"""Os passos de `05-acompanhar-metas.feature`."""

from pathlib import Path

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from pytest_bdd import given, parsers, scenarios, then

from tests.e2e.conftest import (
    Ambiente,
    ConectarIA,
    Resposta,
    chamar,
    concluir_historia,
    criar,
    linhas_da_tabela,
    montar_historia,
    numero,
)

FEATURE = "05-acompanhar-metas.feature"
MOTIVO = "Ajuste no meio do ano"
PRIMEIRO_SEMESTRE = (
    (1, "2027-03-15", 9),
    (1, "2027-06-20", 3),
    (2, "2027-05-10", 1),
    (3, "2027-05-20", 3),
    (5, "2027-02-10", 89),
    (5, "2027-06-10", 87),
    (6, "2027-02-10", 1),
    (6, "2027-05-15", 5),
    (7, "2027-06-05", 3),
    (8, "2027-04-10", 1),
)
AGOSTO = ((1, "2027-08-12", 3), (5, "2027-08-20", 83.5))

pytestmark = pytest.mark.usefixtures("data_do_teste")


scenarios(FEATURE)


def registrar(portal: BlockingPortal, ia: Client, registros: tuple[tuple[int, str, float], ...]) -> None:
    for indicador, data, valor in registros:
        criar(portal, ia, "registrar_valor", indicador=indicador, data=data, valor=valor, texto="Fiz")


def andamento(respostas: list[Resposta]) -> Resposta:
    assert [resposta["status"] for resposta in respostas] == ["success"] * len(respostas), respostas
    return respostas[-1]


@given("os registros do primeiro semestre")
def registros_do_primeiro_semestre(portal: BlockingPortal, ia: Client) -> None:
    registrar(portal, ia, PRIMEIRO_SEMESTRE)


@given("os registros de agosto")
def registros_de_agosto(portal: BlockingPortal, ia: Client) -> None:
    registrar(portal, ia, AGOSTO)


@given(parsers.parse('o indicador "{nome}" criado em Carreira, sem métrica'))
def indicador_sem_metrica(portal: BlockingPortal, ia: Client, nome: str) -> None:
    criar(
        portal,
        ia,
        "definir_indicador",
        objetivo=1,
        nome=nome,
        descricao="Palestras dadas",
        tipo="contagem",
        motivo=MOTIVO,
    )


@given(parsers.parse('a linha "{nome}" criada, completa e sem peso'))
def linha_completa_sem_peso(portal: BlockingPortal, ia: Client, nome: str) -> None:
    linha = criar(portal, ia, "definir_linha", plano=1, nome=nome, descricao="Aprender", motivo=MOTIVO)
    objetivo = criar(
        portal, ia, "definir_objetivo", linha=linha, nome="Um idioma", descricao="Falar", motivo=MOTIVO
    )
    indicador = criar(
        portal,
        ia,
        "definir_indicador",
        objetivo=objetivo,
        nome="Aulas",
        descricao="Aulas feitas",
        tipo="contagem",
        motivo=MOTIVO,
    )
    criar(
        portal,
        ia,
        "definir_metrica",
        indicador=indicador,
        inicio="2027-07-01",
        fim="2027-12-31",
        valor=40,
        motivo=MOTIVO,
    )


@then(parsers.parse('a resposta traz o plano {plano:d}, o ano {ano:d}, o estado "{estado}" e hoje "{hoje}"'))
def traz_o_cabecalho(respostas: list[Resposta], plano: int, ano: int, estado: str, hoje: str) -> None:
    resposta = andamento(respostas)
    assert (resposta["plano"], resposta["ano"]) == (plano, ano)
    assert (resposta["estado"], resposta["hoje"]) == (estado, hoje)


@then(parsers.parse('a resposta traz o início "{inicio}" e o fim "{fim}"'))
def traz_o_periodo(respostas: list[Resposta], inicio: str, fim: str) -> None:
    resposta = andamento(respostas)
    assert (resposta["inicio"], resposta["fim"]) == (inicio, fim)


@then(parsers.parse('as métricas encerradas valem "{peso}", com "{conquistado}" conquistado'))
def encerradas_valem(respostas: list[Resposta], peso: str, conquistado: str) -> None:
    assert andamento(respostas)["encerradas"] == {"peso": peso, "conquistado": conquistado}


@then(parsers.parse('as métricas em andamento valem "{peso}", com "{conquistado}" conquistado'))
def em_andamento_valem(respostas: list[Resposta], peso: str, conquistado: str) -> None:
    assert andamento(respostas)["em_andamento"] == {"peso": peso, "conquistado": conquistado}


@then("o conquistado é:")
def o_conquistado_e(respostas: list[Resposta], datatable: list[list[str]]) -> None:
    resposta = andamento(respostas)
    itens = {"plano": resposta} | {linha["nome"]: linha for linha in resposta["linhas"]}
    mostrados = [
        {
            "item": nome,
            "total": item["conquistado"],
            "encerradas": item["encerradas"]["conquistado"],
            "em andamento": item["em_andamento"]["conquistado"],
        }
        for nome, item in itens.items()
    ]
    assert mostrados == linhas_da_tabela(datatable)


@then("cada linha tem metade do peso dela em encerradas e metade em andamento")
def cada_linha_tem_metade_em_cada_grupo(respostas: list[Resposta]) -> None:
    pesos = [
        (linha["peso"], linha["encerradas"]["peso"], linha["em_andamento"]["peso"])
        for linha in andamento(respostas)["linhas"]
    ]
    assert pesos == [("70%", "35%", "35%"), ("30%", "15%", "15%")]


@then(
    parsers.parse(
        'o plano tem "{conquistado}" conquistado, "{encerrado}" encerrado e "{em_andamento}" em andamento'
    )
)
def o_plano_tem(respostas: list[Resposta], conquistado: str, encerrado: str, em_andamento: str) -> None:
    resposta = andamento(respostas)
    assert resposta["conquistado"] == conquistado
    assert resposta["encerradas"] == {"peso": encerrado, "conquistado": encerrado}
    assert resposta["em_andamento"] == {"peso": em_andamento, "conquistado": em_andamento}


@then(parsers.parse('o avanço é "{plano}" no plano, "{carreira}" em Carreira e "{pessoal}" em Pessoal'))
def o_avanco_e(respostas: list[Resposta], plano: str, carreira: str, pessoal: str) -> None:
    resposta = andamento(respostas)
    assert resposta["avanco"] == plano
    assert [(linha["nome"], linha["avanco"]) for linha in resposta["linhas"]] == [
        ("Carreira", carreira),
        ("Pessoal", pessoal),
    ]


@then(parsers.re(r'as métricas em atraso são "(?P<atrasos>.*)"'))
def metricas_em_atraso(respostas: list[Resposta], atrasos: str) -> None:
    assert ", ".join(str(atraso["metrica"]) for atraso in andamento(respostas)["atrasos"]) == atrasos


@then("não há atrasos")
def nao_ha_atrasos(respostas: list[Resposta]) -> None:
    assert andamento(respostas)["atrasos"] == []


@then("os atrasos são, em ordem:")
def os_atrasos_sao(respostas: list[Resposta], datatable: list[list[str]]) -> None:
    esperados = [
        {
            "metrica": int(linha["métrica"]),
            "indicador": int(linha["indicador"]),
            "nome": linha["nome"],
            "inicio": linha["inicio"],
            "fim": linha["fim"],
            "atual": numero(linha["atual"]),
            "alvo": numero(linha["alvo"]),
            "progresso": linha["progresso"],
            "faltou": linha["faltou"],
        }
        for linha in linhas_da_tabela(datatable)
    ]
    assert andamento(respostas)["atrasos"] == esperados


@then(parsers.parse('a métrica {metrica:d} aparece com atual nulo e progresso "{progresso}"'))
def aparece_sem_atual(respostas: list[Resposta], metrica: int, progresso: str) -> None:
    (atraso,) = [item for item in andamento(respostas)["atrasos"] if item["metrica"] == metrica]
    assert (atraso["atual"], atraso["progresso"]) == (None, progresso)


@then(parsers.parse('a resposta mostra só as linhas "{primeira}" e "{segunda}"'))
def mostra_so_as_linhas(respostas: list[Resposta], primeira: str, segunda: str) -> None:
    assert [linha["nome"] for linha in andamento(respostas)["linhas"]] == [primeira, segunda]


def test_logs_nao_mostram_nomes_nem_valores_do_andamento(
    portal: BlockingPortal, conectar_ia: ConectarIA, ambiente: Ambiente, tmp_path: Path
) -> None:
    ambiente["MAPA_LOG"] = "DEBUG"
    with conectar_ia() as ia:
        montar_historia(portal, ia)
        concluir_historia(portal, ia)
    arquivo_de_log = tmp_path / "log.txt"
    with arquivo_de_log.open("w", encoding="utf-8") as log, conectar_ia(hoje="2027-07-10", log=log) as ia:
        criar(portal, ia, "registrar_valor", indicador=5, data="2027-06-10", valor=918273, texto="Segredo")
        respostas = [
            chamar(portal, ia, "ver_andamento"),
            chamar(portal, ia, "ver_andamento", inicio="2027-06-01", fim="2027-06-30"),
        ]
    assert [resposta["status"] for resposta in respostas] == ["success", "success"]
    registrado = arquivo_de_log.read_text(encoding="utf-8")
    assert "Servidor MCP pronto" in registrado
    for dado in ("Carreira", "Certificações", "Livros lidos", "Segredo", "918273"):
        assert dado not in registrado
