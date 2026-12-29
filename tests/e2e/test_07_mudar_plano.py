"""Os passos de `07-mudar-plano.feature`."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from anyio.from_thread import BlockingPortal
from mcp import Client
from pytest_bdd import given, parsers, scenarios, then, when

from tests.e2e.conftest import (
    Ambiente,
    ConectarIA,
    Resposta,
    chamar,
    concluir_historia,
    criar,
    enviar,
    itens,
    linhas_da_tabela,
    montar_historia,
    peso_na_tabela,
    ver_plano,
)

FEATURE = "07-mudar-plano.feature"
MOTIVO = "Ajuste no meio do ano"
NIVEIS = {"linha": "linhas", "objetivo": "objetivos", "indicador": "indicadores", "métrica": "metricas"}

pytestmark = pytest.mark.usefixtures("data_do_teste")


scenarios(FEATURE)


def ler_campos(celula: str) -> Any:
    """Lê `{campo: valor}` ou `nulo`, como o cenário escreve."""
    com_aspas = re.sub(r"(\w+):", r'"\1":', celula)
    return json.loads(com_aspas.replace("nulo", "null"))


def ver_mudancas(portal: BlockingPortal, ia: Client, plano: int = 1) -> list[Resposta]:
    resposta = chamar(portal, ia, "ver_mudancas", plano=plano)
    assert resposta["status"] == "success", resposta
    return list(resposta["mudancas"])


def plano_e_historico(portal: BlockingPortal, ia: Client) -> tuple[Resposta, list[Resposta]]:
    return ver_plano(portal, ia), ver_mudancas(portal, ia)


def mudar(portal: BlockingPortal, ia: Client, ferramenta: str, /, **campos: object) -> Resposta:
    resposta = chamar(portal, ia, ferramenta, motivo=MOTIVO, **campos)
    assert resposta["status"] == "success", resposta
    return resposta


def metricas_listadas(portal: BlockingPortal, ia: Client, metrica: int) -> list[Resposta]:
    indicadores = chamar(portal, ia, "listar_indicadores")["indicadores"]
    return [item for indicador in indicadores for item in indicador["metricas"] if item["id"] == metrica]


@when(parsers.parse("a IA envia {comando}"), target_fixture="estado_anterior")
def ia_envia_guardando_o_estado(
    portal: BlockingPortal, ia: Client, respostas: list[Resposta], comando: str
) -> tuple[Resposta, list[Resposta]]:
    """Como o passo comum, mas guarda o plano e o histórico de antes do comando."""
    anterior = plano_e_historico(portal, ia)
    respostas.append(enviar(portal, ia, comando))
    return anterior


@given(parsers.parse("o indicador {indicador:d}, Viagens curtas, removido com motivo"))
def indicador_removido(portal: BlockingPortal, ia: Client, indicador: int) -> None:
    mudar(portal, ia, "remover_item", tipo="indicador", id=indicador)


@given(parsers.parse("a linha {linha:d}, Pessoal, removida com motivo"))
def linha_removida(portal: BlockingPortal, ia: Client, linha: int) -> None:
    mudar(portal, ia, "remover_item", tipo="linha", id=linha)


@given(parsers.parse('a linha {linha:d}, "{nome}", criada com motivo e sem nenhuma métrica'))
def linha_sem_metrica_criada(portal: BlockingPortal, ia: Client, linha: int, nome: str) -> None:
    assert mudar(portal, ia, "definir_linha", plano=1, nome=nome, descricao="Aprender")["id"] == linha


@given(parsers.parse("a métrica {metrica:d} corrigida para {valor:d}, com motivo"))
def metrica_corrigida(portal: BlockingPortal, ia: Client, metrica: int, valor: int) -> None:
    mudar(portal, ia, "corrigir_item", tipo="metrica", id=metrica, valor=valor)


@given(parsers.parse("o plano {plano:d}, de {ano:d}, em montagem"))
def outro_plano_em_montagem(portal: BlockingPortal, ia: Client, plano: int, ano: int) -> None:
    assert criar(portal, ia, "iniciar_plano", ano=ano) == plano


@when(
    parsers.parse(
        'a IA cria a linha {linha:d}, "{nome}", com o objetivo {objetivo:d}, '
        'o indicador {indicador:d}, "{do_indicador}", e a métrica {metrica:d}, com motivo'
    )
)
def cria_linha_completa(  # noqa: PLR0913, PLR0917
    portal: BlockingPortal,
    ia: Client,
    linha: int,
    nome: str,
    objetivo: int,
    indicador: int,
    do_indicador: str,
    metrica: int,
) -> None:
    criada = mudar(portal, ia, "definir_linha", plano=1, nome=nome, descricao="Aprender")
    assert criada["id"] == linha
    abaixo = mudar(portal, ia, "definir_objetivo", linha=linha, nome="Aprender um idioma", descricao="Falar")
    assert abaixo["id"] == objetivo
    contado = mudar(
        portal,
        ia,
        "definir_indicador",
        objetivo=objetivo,
        nome=do_indicador,
        descricao="Aulas feitas",
        tipo="contagem",
    )
    assert contado["id"] == indicador
    meta = mudar(
        portal,
        ia,
        "definir_metrica",
        indicador=indicador,
        inicio="2027-07-01",
        fim="2027-12-31",
        valor=40,
    )
    assert meta["id"] == metrica


@when(parsers.parse("a IA remove as métricas {primeira:d} e {segunda:d}, de Viagens curtas, com motivo"))
def remove_as_metricas(portal: BlockingPortal, ia: Client, primeira: int, segunda: int) -> None:
    for metrica in (primeira, segunda):
        mudar(portal, ia, "remover_item", tipo="metrica", id=metrica)


@when(
    parsers.parse(
        'a IA cria no objetivo {objetivo:d} o indicador "{nome}", '
        'com uma métrica de "{inicio}" a "{fim}" e valor {valor:d}, com motivo'
    )
)
def cria_indicador_com_metrica(  # noqa: PLR0913, PLR0917
    portal: BlockingPortal,
    ia: Client,
    respostas: list[Resposta],
    objetivo: int,
    nome: str,
    inicio: str,
    fim: str,
    valor: int,
) -> None:
    criado = mudar(
        portal,
        ia,
        "definir_indicador",
        objetivo=objetivo,
        nome=nome,
        descricao="Viagens de até três dias",
        tipo="contagem",
    )
    mudar(portal, ia, "definir_metrica", indicador=criado["id"], inicio=inicio, fim=fim, valor=valor)
    respostas.append(criado)


@then(parsers.parse("a resposta mostra antes {antes} e depois {depois}"))
def mostra_antes_e_depois(respostas: list[Resposta], antes: str, depois: str) -> None:
    resposta = respostas[-1]
    assert resposta["status"] == "success", resposta
    assert (resposta["antes"], resposta["depois"]) == (ler_campos(antes), ler_campos(depois))


@then(parsers.parse('a resposta tem status "success" e ID {identificador:d}'))
def aceito_com_id(respostas: list[Resposta], identificador: int) -> None:
    assert respostas[-1] == {"status": "success", "id": identificador}


@then(parsers.parse("o indicador novo recebe o ID {identificador:d}"))
def indicador_novo_recebe_o_id(respostas: list[Resposta], identificador: int) -> None:
    assert respostas[-1]["id"] == identificador


@then(parsers.re(r"a resposta conta (?P<contados>.+) removid[oa]s?, com (?P<registros>\d+) registros?"))
def conta_o_que_saiu(respostas: list[Resposta], contados: str, registros: str) -> None:
    removidos = {
        NIVEIS[nivel]: int(quantos)
        for quantos, nivel in re.findall(r"(\d+) (linha|objetivo|indicador|métrica)", contados)
    }
    assert respostas[-1] == {"status": "success", "removidos": removidos, "registros": int(registros)}


@then(parsers.parse('o que falta no ver_plano é "{falta}"'))
def falta_no_ver_plano(portal: BlockingPortal, ia: Client, falta: str) -> None:
    assert " ".join(ver_plano(portal, ia)["falta"]) == falta


@then("não falta nada no ver_plano")
def nao_falta_nada(portal: BlockingPortal, ia: Client) -> None:
    assert ver_plano(portal, ia)["falta"] == []


@then("o ver_plano mostra estes pesos:")
def mostra_os_pesos_dos_itens(portal: BlockingPortal, ia: Client, datatable: list[list[str]]) -> None:
    niveis = itens(ver_plano(portal, ia))
    pesos = {
        f"{nivel} {item['id']}": peso_na_tabela(item.get("peso"))
        for nivel, plural in NIVEIS.items()
        for item in niveis[plural]
    }
    esperados = {linha["item"]: linha["peso"] for linha in linhas_da_tabela(datatable)}
    assert {item: pesos[item] for item in esperados} == esperados


@then(parsers.parse("o ver_plano e o listar_indicadores não mostram o indicador {indicador:d}"))
def indicador_sumiu_das_listas(portal: BlockingPortal, ia: Client, indicador: int) -> None:
    for mostrados in (
        itens(ver_plano(portal, ia))["indicadores"],
        chamar(portal, ia, "listar_indicadores")["indicadores"],
    ):
        assert [item["id"] for item in mostrados] == [numero for numero in range(1, 9) if numero != indicador]


@then(
    parsers.parse(
        'o listar_indicadores mostra a métrica {metrica:d} com atual {atual:d} e progresso "{progresso}"'
    )
)
def listar_mostra_a_metrica(
    portal: BlockingPortal, ia: Client, metrica: int, atual: int, progresso: str
) -> None:
    (mostrada,) = metricas_listadas(portal, ia, metrica)
    assert (mostrada["atual"], mostrada["progresso"]) == (atual, progresso)


@then(parsers.parse("o ver_mudancas do plano {plano:d} mostra:"))
def mostra_as_mudancas(portal: BlockingPortal, ia: Client, plano: int, datatable: list[list[str]]) -> None:
    esperadas = [
        linha | {"antes": ler_campos(linha["antes"]), "depois": ler_campos(linha["depois"])}
        for linha in linhas_da_tabela(datatable)
    ]
    assert ver_mudancas(portal, ia, plano) == esperadas


@then(parsers.parse("o ver_mudancas do plano {plano:d} não mostra nenhuma mudança"))
def nenhuma_mudanca(portal: BlockingPortal, ia: Client, plano: int) -> None:
    assert ver_mudancas(portal, ia, plano) == []


@then(parsers.parse("o ver_mudancas do plano {plano:d} mostra {quantas:d} mudança"))
def quantas_mudancas(portal: BlockingPortal, ia: Client, plano: int, quantas: int) -> None:
    assert len(ver_mudancas(portal, ia, plano)) == quantas


@then("o plano e o histórico continuam como estavam")
def plano_e_historico_como_estavam(
    portal: BlockingPortal, ia: Client, estado_anterior: tuple[Resposta, list[Resposta]]
) -> None:
    assert plano_e_historico(portal, ia) == estado_anterior


@then("as instruções do servidor contêm:")
def instrucoes_contem(instrucoes: str, docstring: str) -> None:
    assert docstring in instrucoes


def test_logs_nao_mostram_o_motivo(
    portal: BlockingPortal, conectar_ia: ConectarIA, ambiente: Ambiente, tmp_path: Path
) -> None:
    ambiente["MAPA_LOG"] = "DEBUG"
    arquivo_de_log = tmp_path / "log.txt"
    with arquivo_de_log.open("w", encoding="utf-8") as log, conectar_ia(log=log) as ia:
        montar_historia(portal, ia)
        concluir_historia(portal, ia)
        envios = [
            ("corrigir_item", {"tipo": "metrica", "id": 1, "valor": 8, "motivo": "Segredo"}),
            ("corrigir_item", {"tipo": "metrica", "id": 1, "valor": 8, "motivo": "Sigilo"}),
            ("definir_linha", {"plano": 1, "nome": "Estudos", "descricao": "Ler", "motivo": "Oculto"}),
            ("definir_pesos", {"plano": 1, "pesos": {1: 70, 2: 25}, "motivo": "Reservado"}),
            ("remover_item", {"tipo": "indicador", "id": 8, "motivo": "Privado " * 200}),
            ("remover_item", {"tipo": "indicador", "id": 8, "motivo": ["Particular"]}),
            ("remover_item", {"tipo": "indicador", "id": 8, "motivo": "Confidencial"}),
        ]
        situacoes = [chamar(portal, ia, ferramenta, **campos)["status"] for ferramenta, campos in envios]
        ver_mudancas(portal, ia)
    assert situacoes == ["success", "error", "success", "error", "error", "error", "success"]
    registrado = arquivo_de_log.read_text(encoding="utf-8")
    assert "Servidor MCP pronto" in registrado
    for motivo in ("Segredo", "Sigilo", "Oculto", "Reservado", "Privado", "Particular", "Confidencial"):
        assert motivo not in registrado
