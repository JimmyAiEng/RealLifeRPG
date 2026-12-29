"""A leitura da árvore e as rotas dela, com o banco real."""

from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

import pytest
from starlette.testclient import TestClient

from mapa.nucleo.andamento.aplicacao import consulta as consulta_do_andamento
from mapa.nucleo.banco import preparar_banco, revisao_atual, transacao_de_leitura
from mapa.nucleo.mudanca.aplicacao import mudar
from mapa.nucleo.plano.aplicacao import conclusao, montagem
from mapa.nucleo.registro.aplicacao import registrar
from mapa.web.seguranca import CABECALHOS_DE_SEGURANCA
from mapa.web.servidor import criar_aplicacao


def fixar_data(monkeypatch: pytest.MonkeyPatch, data: str) -> None:
    monkeypatch.setenv("MAPA_AGORA", f"{data}T12:00:00-03:00")


@pytest.fixture(autouse=True)
def banco_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    fixar_data(monkeypatch, "2026-12-29")
    preparar_banco()


@pytest.fixture
def web() -> Iterator[TestClient]:
    with TestClient(criar_aplicacao(), base_url="http://127.0.0.1") as cliente:
        yield cliente


def montar_plano(ano: int = 2027) -> int:
    plano = montagem.iniciar_plano(ano)
    linha = mudar.definir_linha(plano, "Carreira", "Desenvolvimento da carreira")
    objetivo = mudar.definir_objetivo(linha, "Aumentar networking", "Conhecer pessoas")
    cafes = mudar.definir_indicador(objetivo, "Cafés", "Cafés tomados", "contagem", None, None)
    mudar.definir_metrica(cafes, f"{ano}-01-01", f"{ano}-06-30", 4)
    mudar.definir_metrica(cafes, f"{ano}-07-01", f"{ano}-12-31", 4)
    mudar.definir_pesos(plano, {str(linha): 100})
    return plano


def ler(web: TestClient, caminho: str) -> dict[str, Any]:
    resposta = web.get(caminho)
    assert resposta.status_code == 200
    return cast("dict[str, Any]", resposta.json())


def escolhido(web: TestClient) -> int:
    return int(ler(web, "/api/arvore")["plano"]["id"])


def em_texto(valor: object) -> object:
    if isinstance(valor, dict):
        return {chave: em_texto(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [em_texto(item) for item in valor]
    if isinstance(valor, date):
        return valor.isoformat()
    return format(valor, "f") if isinstance(valor, Decimal) else valor


def revisao() -> int:
    with transacao_de_leitura() as conexao:
        return revisao_atual(conexao)


def test_sem_plano_a_arvore_vem_vazia(web: TestClient) -> None:
    assert ler(web, "/api/arvore") == {
        "revisao": revisao(),
        "hoje": "2026-12-29",
        "planos": [],
        "plano": None,
    }


def test_o_plano_valendo_tem_precedencia(web: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    conclusao.concluir_plano(montar_plano(2027))
    montar_plano(2028)
    fixar_data(monkeypatch, "2027-02-10")

    arvore = ler(web, "/api/arvore")

    assert arvore["plano"]["id"] == 1
    assert arvore["planos"] == [
        {"id": 1, "ano": 2027, "estado": "valendo"},
        {"id": 2, "ano": 2028, "estado": "em montagem"},
    ]


def test_so_com_plano_em_montagem_ele_vem(web: TestClient) -> None:
    montar_plano()

    assert escolhido(web) == 1


def test_em_montagem_tem_precedencia_sobre_o_encerrado(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    conclusao.concluir_plano(montar_plano(2027))
    montar_plano(2028)
    fixar_data(monkeypatch, "2028-02-10")

    assert escolhido(web) == 2


def test_so_encerrados_vale_o_de_maior_ano_e_nao_o_de_maior_id(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    conclusao.concluir_plano(montar_plano(2028))
    montar_plano(2027)
    fixar_data(monkeypatch, "2029-01-05")

    assert escolhido(web) == 1


def test_o_encerrado_sem_concluir_vale_se_for_o_mais_recente(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    conclusao.concluir_plano(montar_plano(2027))
    montar_plano(2028)
    fixar_data(monkeypatch, "2029-01-05")

    assert escolhido(web) == 2


def test_o_plano_pedido_e_o_que_vem(web: TestClient) -> None:
    conclusao.concluir_plano(montar_plano(2027))
    montar_plano(2028)

    assert ler(web, "/api/arvore?plano=2")["plano"]["ano"] == 2028


def test_plano_concluido_traz_numeros_iguais_aos_da_ia(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    conclusao.concluir_plano(montar_plano())
    fixar_data(monkeypatch, "2027-07-10")
    registrar.registrar_valor(1, "2027-03-15", 2, "Dois cafés")

    plano = ler(web, "/api/arvore")["plano"]

    da_ia = consulta_do_andamento.ver_andamento(None, None, None)
    for cabecalho in ("plano", "ano", "estado", "hoje"):
        del da_ia[cabecalho]
    assert plano["andamento"] == em_texto(da_ia)
    assert plano["concluido"] is True
    assert plano["falta"] == []
    [linha] = plano["linhas"]
    indicador = linha["objetivos"][0]["indicadores"][0]
    assert [linha["peso"], linha["conquistado"]] == ["100%", "25%"]
    assert indicador["metricas"][0] == {
        "id": 1,
        "inicio": "2027-01-01",
        "fim": "2027-06-30",
        "alvo": "4",
        "atual": "2",
        "progresso": "50%",
        "situacao": "atrasada",
        "peso": "50%",
        "conquistado": "25%",
        "falta": [],
    }
    assert indicador["metricas"][1]["situacao"] == "em andamento"


def test_plano_em_montagem_mostra_o_que_falta_em_cada_item_e_nao_tem_andamento(web: TestClient) -> None:
    plano = montagem.iniciar_plano(2027)
    linha = mudar.definir_linha(plano, "Carreira", "Desenvolvimento da carreira")
    objetivo = mudar.definir_objetivo(linha, "Aumentar networking", "Conhecer pessoas")
    mudar.definir_indicador(objetivo, "Cafés", "Cafés tomados", "contagem", None, None)

    lido = ler(web, "/api/arvore")["plano"]

    sem_metrica = "O indicador 1, Cafés, não tem métrica. Defina uma métrica ou remova o indicador."
    assert lido["estado"] == "em montagem"
    assert lido["andamento"] is None
    assert lido["falta"] == [sem_metrica, "Definir os pesos das linhas."]
    indicador = lido["linhas"][0]["objetivos"][0]["indicadores"][0]
    assert indicador["falta"] == [sem_metrica]
    assert [indicador["peso"], indicador["conquistado"]] == [None, None]


def test_plano_encerrado_concluido_mostra_o_resultado(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    conclusao.concluir_plano(montar_plano())
    fixar_data(monkeypatch, "2028-01-05")

    plano = ler(web, "/api/arvore")["plano"]

    assert plano["estado"] == "encerrado"
    assert plano["andamento"]["encerradas"] == {"peso": "100%", "conquistado": "0%"}


def test_plano_encerrado_sem_concluir_nao_tem_andamento_nem_atraso(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    montar_plano()
    fixar_data(monkeypatch, "2028-01-05")

    plano = ler(web, "/api/arvore")["plano"]

    assert [plano["estado"], plano["concluido"], plano["andamento"]] == ["encerrado", False, None]
    metrica = plano["linhas"][0]["objetivos"][0]["indicadores"][0]["metricas"][0]
    assert [metrica["situacao"], metrica["progresso"], metrica["peso"]] == [None, None, "50%"]


def test_a_revisao_muda_com_a_escrita_e_nao_com_a_leitura(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    conclusao.concluir_plano(montar_plano())
    antes = revisao()

    ler(web, "/api/arvore")
    ler(web, "/api/indicadores/1/registros")

    assert ler(web, "/api/revisao") == {"revisao": antes, "hoje": "2026-12-29"}
    fixar_data(monkeypatch, "2027-01-01")
    assert ler(web, "/api/revisao") == {"revisao": antes, "hoje": "2027-01-01"}
    registrar.registrar_valor(1, "2027-01-01", 1, "Um café")
    assert ler(web, "/api/revisao")["revisao"] == antes + 1


def test_os_registros_vem_do_mais_recente_para_o_mais_antigo(
    web: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    conclusao.concluir_plano(montar_plano())
    fixar_data(monkeypatch, "2027-07-10")
    registrar.registrar_valor(1, "2027-06-10", 1, "Primeiro de junho")
    registrar.registrar_valor(1, "2027-02-10", 2, "<script>alert(1)</script>")
    registrar.registrar_valor(1, "2027-06-10", 3, "Segundo de junho")

    assert ler(web, "/api/indicadores/1/registros") == {
        "registros": [
            {"id": 3, "data": "2027-06-10", "valor": "3", "texto": "Segundo de junho"},
            {"id": 1, "data": "2027-06-10", "valor": "1", "texto": "Primeiro de junho"},
            {"id": 2, "data": "2027-02-10", "valor": "2", "texto": "<script>alert(1)</script>"},
        ]
    }


@pytest.mark.parametrize("identificador", ["abc", "0", "-1", "1.5", "99999999999999999999", "9" * 5000, "7"])
@pytest.mark.parametrize("caminho", ["/api/arvore?plano={}", "/api/indicadores/{}/registros"])
def test_id_que_nao_e_de_nenhum_item_da_404_com_mensagem(
    web: TestClient, caminho: str, identificador: str
) -> None:
    montar_plano()

    resposta = web.get(caminho.format(identificador))

    assert resposta.status_code == 404
    assert resposta.json()["mensagem"]


def test_indicador_removido_da_404(web: TestClient) -> None:
    montar_plano()
    mudar.remover_item("indicador", 1)

    resposta = web.get("/api/indicadores/1/registros")

    assert resposta.status_code == 404
    assert resposta.json() == {
        "mensagem": "O indicador 1 não existe. Crie o indicador ou informe um ID existente."
    }


@pytest.mark.parametrize("caminho", ["/api/revisao", "/api/arvore", "/api/indicadores/1/registros"])
def test_as_rotas_so_leem_e_tem_os_cabecalhos_de_seguranca(web: TestClient, caminho: str) -> None:
    montar_plano()

    lida = web.get(caminho)
    recusada = web.post(caminho)

    assert lida.status_code == 200
    assert recusada.status_code == 405
    for resposta in (lida, recusada):
        assert {nome: resposta.headers[nome] for nome in CABECALHOS_DE_SEGURANCA} == CABECALHOS_DE_SEGURANCA
    assert web.get(caminho, headers={"Host": "exemplo.invalido"}).status_code == 400
