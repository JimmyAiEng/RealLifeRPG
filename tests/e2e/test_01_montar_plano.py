"""Os passos de `01-montar-plano.feature`."""

import ast
import re
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, cast

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from pytest_bdd import given, parsers, scenario, then, when

from tests.e2e.conftest import Ambiente, ConectarIA

FEATURE = "01-montar-plano.feature"


@scenario(FEATURE, "Montar um ramo completo")
def test_montar_um_ramo_completo() -> None:
    """CA-1 e CA-2."""


@scenario(FEATURE, "Período que se sobrepõe a outro")
def test_periodo_que_se_sobrepoe() -> None:
    """CA-8."""


@scenario(FEATURE, "Comando recusado")
def test_comando_recusado() -> None:
    """CA-3 a CA-7, CA-9 e CA-29."""


@scenario(FEATURE, "Outra IA continua a montagem")
def test_outra_ia_continua() -> None:
    """CA-15 e CA-16."""


@scenario(FEATURE, "Duas IAs montam o plano ao mesmo tempo")
def test_duas_ias_ao_mesmo_tempo() -> None:
    """CA-17."""


@scenario(FEATURE, "Corrigir o valor de uma métrica")
def test_corrigir_o_valor() -> None:
    """CA-10."""


@scenario(FEATURE, "Correção que quebra uma regra")
def test_correcao_que_quebra_uma_regra() -> None:
    """CA-11."""


@scenario(FEATURE, "Remover uma linha remove o que está abaixo dela")
def test_remover_uma_linha() -> None:
    """CA-12."""


@scenario(FEATURE, "ID de item removido")
def test_id_de_item_removido() -> None:
    """CA-13."""


@scenario(FEATURE, "Abandonar o plano")
def test_abandonar_o_plano() -> None:
    """CA-14."""


@scenario(FEATURE, "Divisão do peso")
def test_divisao_do_peso() -> None:
    """CA-18."""


@scenario(FEATURE, "Pesos recusados")
def test_pesos_recusados() -> None:
    """CA-19 e CA-20."""


@scenario(FEATURE, "Concluir antes do ano")
def test_concluir_antes_do_ano() -> None:
    """CA-21."""


@scenario(FEATURE, "Concluir com itens faltando")
def test_concluir_com_itens_faltando() -> None:
    """CA-22."""


@scenario(FEATURE, "Linha nova depois dos pesos")
def test_linha_nova_depois_dos_pesos() -> None:
    """CA-22."""


@scenario(FEATURE, "Concluir com o ano em andamento")
def test_concluir_com_o_ano_em_andamento() -> None:
    """CA-23."""


@scenario(FEATURE, "Montar depois de concluir")
def test_montar_depois_de_concluir() -> None:
    """CA-24."""


Resposta = dict[str, Any]

PERIODOS = (("2027-01-01", "2027-06-30"), ("2027-07-01", "2027-12-31"))
Indicadores = tuple[tuple[str, str, str, str | None, str | None, tuple[int, int]], ...]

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


def montar_historia(portal: BlockingPortal, ia: Client) -> None:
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
                for (inicio, fim), valor in zip(PERIODOS, valores, strict=True):
                    criar(
                        portal,
                        ia,
                        "definir_metrica",
                        indicador=indicador,
                        inicio=inicio,
                        fim=fim,
                        valor=valor,
                    )


def itens(plano: Resposta) -> dict[str, list[Resposta]]:
    """Os itens de cada nível do plano, em listas."""
    linhas = plano["linhas"]
    objetivos = [objetivo for linha in linhas for objetivo in linha["objetivos"]]
    indicadores = [indicador for objetivo in objetivos for indicador in objetivo["indicadores"]]
    metricas = [metrica for indicador in indicadores for metrica in indicador["metricas"]]
    return {"linhas": linhas, "objetivos": objetivos, "indicadores": indicadores, "metricas": metricas}


@pytest.fixture(autouse=True)
def data_do_teste(ambiente: Ambiente) -> None:
    ambiente["MAPA_AGORA"] = "2026-12-29T12:00:00-03:00"


@pytest.fixture
def ia(conectar_ia: ConectarIA) -> Iterator[Client]:
    with conectar_ia() as ia:
        yield ia


@pytest.fixture
def respostas() -> list[Resposta]:
    return []


@given(parsers.parse('um banco vazio em "{data}"'))
def banco_vazio(ambiente: Ambiente, pasta: Path, data: str) -> None:
    ambiente["MAPA_AGORA"] = f"{data}T12:00:00-03:00"
    assert not list(pasta.iterdir())


@given("o plano da história em montagem, sem pesos", target_fixture="plano_anterior")
def historia_sem_pesos(portal: BlockingPortal, ia: Client) -> Resposta:
    montar_historia(portal, ia)
    return ver_plano(portal, ia)


def definir_pesos_da_historia(portal: BlockingPortal, ia: Client) -> None:
    criar(portal, ia, "definir_pesos", plano=1, pesos={1: 70, 2: 30})


def criar_linha_de_estudos(portal: BlockingPortal, ia: Client) -> int:
    linha = criar(portal, ia, "definir_linha", plano=1, nome="Estudos", descricao="Aprender")
    objetivo = criar(
        portal, ia, "definir_objetivo", linha=linha, nome="Aprender um idioma", descricao="Falar"
    )
    return criar(
        portal,
        ia,
        "definir_indicador",
        objetivo=objetivo,
        nome="Aulas",
        descricao="Aulas feitas",
        tipo="contagem",
    )


@given("o plano da história em montagem, com pesos 70 e 30")
def historia_com_pesos(portal: BlockingPortal, ia: Client) -> None:
    montar_historia(portal, ia)
    definir_pesos_da_historia(portal, ia)


@given("o plano da história concluído", target_fixture="plano_anterior")
def historia_concluida(portal: BlockingPortal, ia: Client) -> Resposta:
    historia_com_pesos(portal, ia)
    criar(portal, ia, "concluir_plano", plano=1)
    return ver_plano(portal, ia)


@given('uma linha "Estudos" com o objetivo "Aprender um idioma" e o indicador "Aulas", sem métrica')
def linha_sem_metrica(portal: BlockingPortal, ia: Client) -> None:
    criar_linha_de_estudos(portal, ia)


@given('uma linha "Estudos" completa, sem peso')
def linha_completa_sem_peso(portal: BlockingPortal, ia: Client) -> None:
    indicador = criar_linha_de_estudos(portal, ia)
    criar(portal, ia, "definir_metrica", indicador=indicador, inicio="2027-01-01", fim="2027-12-31", valor=40)


@given(parsers.parse('a data "{data}"'), target_fixture="ia")
def ia_em_outra_data(conectar_ia: ConectarIA, data: str) -> Iterator[Client]:
    with conectar_ia(hoje=data) as ia:
        yield ia


@given("uma nova IA conectada", target_fixture="nova_ia")
def nova_ia_conectada(conectar_ia: ConectarIA) -> Iterator[Client]:
    with conectar_ia() as nova_ia:
        yield nova_ia


@when("a IA envia, em ordem:", target_fixture="esperados")
def ia_envia_em_ordem(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], datatable: list[list[str]]
) -> list[int]:
    respostas.extend(enviar(portal, ia, comando) for comando, _ in datatable[1:])
    return [int(identificador) for _, identificador in datatable[1:]]


@when(parsers.parse("a IA envia {comando}"))
def ia_envia(portal: BlockingPortal, ia: Client, respostas: list[Resposta], comando: str) -> None:
    respostas.append(enviar(portal, ia, comando))


@when(parsers.parse("a nova IA envia {comando}"))
def nova_ia_envia(portal: BlockingPortal, nova_ia: Client, respostas: list[Resposta], comando: str) -> None:
    respostas.append(enviar(portal, nova_ia, comando))


@when("cada IA cria 20 linhas com nomes diferentes ao mesmo tempo", target_fixture="nomes_criados")
def duas_ias_criam_linhas(portal: BlockingPortal, ia: Client, nova_ia: Client) -> set[str]:
    nomes = [[f"Linha {autor} {numero}" for numero in range(20)] for autor in ("A", "B")]

    def criar_linhas(conexao: Client, nomes_da_conexao: list[str]) -> None:
        for nome in nomes_da_conexao:
            criar(portal, conexao, "definir_linha", plano=1, nome=nome, descricao="Linha em paralelo")

    with ThreadPoolExecutor(2) as executor:
        list(executor.map(criar_linhas, [ia, nova_ia], nomes))
    return {nome for nomes_da_conexao in nomes for nome in nomes_da_conexao}


@when(parsers.parse('a IA remove a linha {linha:d} e cria a linha "{nome}"'))
def remove_e_cria_linha(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], linha: int, nome: str
) -> None:
    respostas.append(chamar(portal, ia, "remover_item", tipo="linha", id=linha))
    respostas.append(chamar(portal, ia, "definir_linha", plano=1, nome=nome, descricao="Linha nova"))


@then(parsers.parse('a linha "{nome}" recebe o ID {identificador:d}'))
def linha_recebe_o_id(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], nome: str, identificador: int
) -> None:
    assert respostas[-1] == {"status": "success", "id": identificador}
    linhas = ver_plano(portal, ia)["linhas"]
    assert [linha["id"] for linha in linhas if linha["nome"] == nome] == [identificador]


@then(parsers.parse("o ver_plano mostra a métrica {metrica:d} com valor {valor:d}"))
def mostra_o_valor_da_metrica(portal: BlockingPortal, ia: Client, metrica: int, valor: int) -> None:
    metricas = itens(ver_plano(portal, ia))["metricas"]
    assert [item["valor"] for item in metricas if item["id"] == metrica] == [valor]


@then(
    parsers.parse(
        "a resposta conta {linhas:d} linha, {objetivos:d} objetivos, "
        "{indicadores:d} indicadores e {metricas:d} métricas removidos"
    )
)
def conta_os_removidos(
    respostas: list[Resposta], linhas: int, objetivos: int, indicadores: int, metricas: int
) -> None:
    removidos = {
        "linhas": linhas,
        "objetivos": objetivos,
        "indicadores": indicadores,
        "metricas": metricas,
    }
    assert respostas[-1] == {"status": "success", "removidos": removidos}


@then(parsers.parse('o ver_plano mostra só a linha "{nome}"'))
def mostra_so_a_linha(portal: BlockingPortal, ia: Client, nome: str) -> None:
    niveis = itens(ver_plano(portal, ia))
    assert [linha["nome"] for linha in niveis["linhas"]] == [nome]
    assert {nivel: len(lista) for nivel, lista in niveis.items()} == {
        "linhas": 1,
        "objetivos": 2,
        "indicadores": 4,
        "metricas": 8,
    }


@then(parsers.parse("o plano novo recebe o ID {identificador:d} e não tem nenhuma linha"))
def plano_novo_vazio(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], identificador: int
) -> None:
    assert respostas[-1] == {"status": "success", "id": identificador}
    assert ver_plano(portal, ia, identificador)["linhas"] == []


@then('cada resposta tem status "success" e o ID da tabela')
def respostas_com_ids(respostas: list[Resposta], esperados: list[int]) -> None:
    assert respostas == [{"status": "success", "id": identificador} for identificador in esperados]


@then("o ver_plano do plano 1 mostra os itens com os valores enviados")
def mostra_os_valores(portal: BlockingPortal, ia: Client) -> None:
    assert ver_plano(portal, ia) == {
        "status": "success",
        "id": 1,
        "ano": 2027,
        "estado": "em montagem",
        "linhas": [
            {
                "id": 1,
                "nome": "Carreira",
                "descricao": "Desenvolvimento da carreira",
                "objetivos": [
                    {
                        "id": 1,
                        "nome": "Aumentar networking",
                        "descricao": "Conhecer mais pessoas de outras áreas",
                        "indicadores": [
                            {
                                "id": 1,
                                "nome": "Cafés",
                                "descricao": "Cafés com pessoas de outras áreas",
                                "tipo": "contagem",
                                "metricas": [
                                    {"id": 1, "inicio": "2027-01-01", "fim": "2027-06-30", "valor": 12},
                                    {"id": 2, "inicio": "2027-07-01", "fim": "2027-12-31", "valor": 12},
                                ],
                            },
                            {
                                "id": 2,
                                "nome": "Peso",
                                "descricao": "Peso corporal",
                                "tipo": "medida",
                                "unidade": "kg",
                                "direcao": "menor",
                                "metricas": [
                                    {"id": 3, "inicio": "2027-01-01", "fim": "2027-06-30", "valor": 84.5}
                                ],
                            },
                        ],
                    }
                ],
            }
        ],
        "falta": ["Definir os pesos das linhas."],
    }


@then(parsers.parse('a resposta tem status "{status}"'))
def resposta_tem_status(respostas: list[Resposta], status: str) -> None:
    assert respostas[-1]["status"] == status, respostas[-1]


@then(parsers.parse('a mensagem é "{mensagem}"'))
def mensagem_e(respostas: list[Resposta], mensagem: str) -> None:
    sem_a_lista = {campo: valor for campo, valor in respostas[-1].items() if campo != "falta"}
    assert sem_a_lista == {"status": "error", "mensagem": mensagem}


@then("o plano continua como estava")
def plano_como_estava(portal: BlockingPortal, ia: Client, plano_anterior: Resposta) -> None:
    assert ver_plano(portal, ia) == plano_anterior


@then("o ver_plano do plano 1 mostra 2 linhas, 4 objetivos, 8 indicadores e 16 métricas, com os IDs")
def mostra_a_historia(portal: BlockingPortal, nova_ia: Client, respostas: list[Resposta]) -> None:
    plano = ver_plano(portal, nova_ia)
    ids = {nivel: [item["id"] for item in lista] for nivel, lista in itens(plano).items()}
    assert ids == {
        "linhas": [1, 2],
        "objetivos": [1, 2, 3, 4],
        "indicadores": list(range(1, 9)),
        "metricas": list(range(1, 17)),
    }
    respostas.append(plano)


@then(parsers.parse('o que falta é "{falta}"'))
def o_que_falta_e(respostas: list[Resposta], falta: str) -> None:
    assert respostas[-1]["falta"] == [falta]


@then("o que falta é:")
def o_que_falta_em_lista(respostas: list[Resposta], datatable: list[list[str]]) -> None:
    assert respostas[-1]["falta"] == [falta for (falta,) in datatable]


@then('a resposta tem status "success" e nenhuma métrica encerrada')
def concluiu_sem_encerradas(respostas: list[Resposta]) -> None:
    assert respostas[-1]["status"] == "success", respostas[-1]
    assert respostas[-1]["metricas_encerradas"] == []


@then(parsers.parse('a resposta tem status "success" e as métricas encerradas {lista}'))
def concluiu_com_encerradas(respostas: list[Resposta], lista: str) -> None:
    assert respostas[-1]["status"] == "success", respostas[-1]
    assert respostas[-1]["metricas_encerradas"] == [int(numero) for numero in re.findall(r"\d+", lista)]


@then(parsers.parse('o ver_plano mostra o estado "{estado}"'))
def mostra_o_estado(portal: BlockingPortal, ia: Client, estado: str) -> None:
    assert ver_plano(portal, ia)["estado"] == estado


def como_na_tabela(pesos: set[float]) -> set[str]:
    return {f"{peso:g}".replace(".", ",") for peso in pesos}


@then("o ver_plano mostra estes pesos:")
def mostra_os_pesos(portal: BlockingPortal, ia: Client, datatable: list[list[str]]) -> None:
    linhas = ver_plano(portal, ia)["linhas"]
    mostrados = []
    for linha in linhas:
        abaixo = itens({"linhas": [linha]})
        mostrados.append(
            (
                linha["nome"],
                como_na_tabela({indicador["peso"] for indicador in abaixo["indicadores"]}),
                como_na_tabela({metrica["peso"] for metrica in abaixo["metricas"]}),
            )
        )
    assert mostrados == [(nome, {indicador}, {metrica}) for nome, indicador, metrica in datatable[1:]]
    assert [linha["peso"] for linha in linhas] == [70, 30]


@then("nenhuma linha tem peso")
def nenhuma_linha_tem_peso(portal: BlockingPortal, ia: Client) -> None:
    assert [linha.get("peso") for linha in ver_plano(portal, ia)["linhas"]] == [None, None]


@then("as 40 linhas aparecem no ver_plano com IDs diferentes")
def quarenta_linhas(portal: BlockingPortal, ia: Client, nomes_criados: set[str]) -> None:
    linhas = ver_plano(portal, ia)["linhas"]
    assert nomes_criados <= {linha["nome"] for linha in linhas}
    assert len(linhas) == 42
    assert len({linha["id"] for linha in linhas}) == 42


@pytest.mark.parametrize(
    ("nome", "mensagem"),
    [
        ("null", "Falta o nome. Informe o campo nome."),
        ("[1]", "O nome precisa ser um texto. Informe o campo nome como texto."),
    ],
)
def test_texto_que_o_sdk_decodifica_e_recusado_em_portugues(
    portal: BlockingPortal, ia: Client, nome: str, mensagem: str
) -> None:
    criar(portal, ia, "iniciar_plano", ano=2027)
    resposta = chamar(portal, ia, "definir_linha", plano=1, nome=nome, descricao="Teste")
    assert resposta == {"status": "error", "mensagem": mensagem}


def test_logs_nao_mostram_nomes_nem_valores(
    portal: BlockingPortal, conectar_ia: ConectarIA, ambiente: Ambiente, tmp_path: Path
) -> None:
    ambiente["MAPA_LOG"] = "DEBUG"
    arquivo_de_log = tmp_path / "log.txt"
    with arquivo_de_log.open("w", encoding="utf-8") as log, conectar_ia(log=log) as ia:
        criar(portal, ia, "iniciar_plano", ano=2027)
        criar(portal, ia, "definir_linha", plano=1, nome="Segredo", descricao="Sigilo")
        criar(portal, ia, "definir_objetivo", linha=1, nome="Reservado", descricao="Oculto")
        criar(
            portal,
            ia,
            "definir_indicador",
            objetivo=1,
            nome="Privado",
            descricao="Particular",
            tipo="medida",
            unidade="moedas",
            direcao="maior",
        )
        criar(portal, ia, "definir_metrica", indicador=1, inicio="2027-01-01", fim="2027-02-01", valor=918273)
        chamar(portal, ia, "definir_linha", plano=1, nome="Segredo", descricao="Sigilo")
        chamar(portal, ia, "definir_linha", plano=1, nome=["Segredo"], descricao="Sigilo")
        ver_plano(portal, ia)
    registrado = arquivo_de_log.read_text(encoding="utf-8")
    assert "Servidor MCP pronto" in registrado
    for dado in ("Segredo", "Sigilo", "Reservado", "Oculto", "Privado", "Particular", "moedas", "918273"):
        assert dado not in registrado
