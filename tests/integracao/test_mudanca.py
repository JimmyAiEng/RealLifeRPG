"""Migração, remoção que guarda o item e mudança do plano valendo com o banco real."""

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

import anyio
import pytest
from mcp.server import MCPServer

from mapa.mcp import ferramentas_de_montagem
from mapa.nucleo.banco import (
    conectar,
    preparar_banco,
    revisao_atual,
    transacao_de_escrita,
    transacao_de_leitura,
)
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.migracoes import MIGRACOES, aplicar_migracoes
from mapa.nucleo.mudanca.aplicacao import consulta, mudar
from mapa.nucleo.pasta_de_dados import caminho_do_banco, criar_arquivo_privado
from mapa.nucleo.plano.aplicacao import conclusao, montagem
from mapa.nucleo.plano.aplicacao import consulta as consulta_do_plano
from mapa.nucleo.plano.infraestrutura import repositorio
from mapa.nucleo.registro.aplicacao.registrar import registrar_valor
from mapa.nucleo.registro.infraestrutura import repositorio as repositorio_do_registro

INICIO, FIM = date(2027, 7, 1), date(2027, 12, 31)
REMOCAO = date(2027, 7, 20)
COLUNAS_PUBLICADAS = (
    "SELECT id, ano, concluido_em FROM plano",
    "SELECT id, plano, nome, descricao, peso FROM linha",
    "SELECT id, linha, nome, descricao FROM objetivo",
    "SELECT id, objetivo, nome, descricao, tipo, unidade, direcao FROM indicador",
    "SELECT id, indicador, inicio, fim, valor FROM metrica",
    "SELECT id, indicador, data, valor, texto, registrado_em FROM registro",
)


@pytest.fixture(autouse=True)
def banco_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    monkeypatch.setenv("MAPA_AGORA", "2027-07-20T12:00:00-03:00")


def gravar_plano_concluido(conexao: sqlite3.Connection) -> None:
    plano = repositorio.inserir_plano(conexao, 2027)
    linha = repositorio.inserir_linha(conexao, plano, "Pessoal", "Vida pessoal")
    comando = "INSERT INTO objetivo (linha, nome, descricao) VALUES (?, 'Descansar', 'Descansar')"
    objetivo = cast("int", conexao.execute(comando, (linha,)).lastrowid)
    indicador = repositorio.inserir_indicador(
        conexao, objetivo, "Cafés", "Cafés tomados", "contagem", None, None
    )
    repositorio.inserir_metrica(conexao, indicador, date(2027, 1, 1), date(2027, 6, 30), Decimal(12))
    repositorio.inserir_metrica(conexao, indicador, INICIO, FIM, Decimal(12))
    repositorio.concluir(conexao, plano, date(2026, 12, 29))


def conteudo(conexao: sqlite3.Connection) -> list[list[tuple[object, ...]]]:
    return [conexao.execute(consulta).fetchall() for consulta in COLUNAS_PUBLICADAS]


def test_banco_com_plano_e_registro_migra_sem_perder_nada() -> None:
    criar_arquivo_privado(caminho_do_banco())
    with closing(conectar(caminho_do_banco(), "rw")) as conexao:
        aplicar_migracoes(conexao, MIGRACOES[:3])
        gravar_plano_concluido(conexao)
        conexao.execute(
            "INSERT INTO registro (indicador, data, valor, texto, registrado_em) "
            "VALUES (1, '2027-07-05', '1', 'Café', '2027-07-05T12:00:00-03:00')"
        )
        antes = conteudo(conexao)

    preparar_banco()

    with transacao_de_leitura() as conexao:
        assert conteudo(conexao) == antes
        lido = repositorio.ler_plano(conexao, 1)
    assert lido is not None
    assert [metrica.id for metrica in lido.linhas[0].objetivos[0].indicadores[0].metricas] == [1, 2]


def test_remover_com_data_esconde_o_que_esta_abaixo_e_mantem_os_registros() -> None:
    preparar_banco()
    with transacao_de_escrita() as conexao:
        gravar_plano_concluido(conexao)
    registrar_valor(1, "2027-07-05", 1, "Café")

    with transacao_de_escrita() as conexao:
        da_metrica = repositorio.remover(conexao, "metrica", 2, date(2027, 7, 1))
        sem_a_metrica = repositorio.ler_indicador(conexao, 1)
        periodo_livre = repositorio.metrica_do_periodo(conexao, 1, INICIO, FIM)
        da_linha = repositorio.remover(conexao, "linha", 1, REMOCAO)

    assert da_metrica == {"planos": 0, "linhas": 0, "objetivos": 0, "indicadores": 0, "metricas": 1}
    assert [metrica.id for metrica in sem_a_metrica.metricas] == [1]
    assert periodo_livre is None
    assert da_linha == {"planos": 0, "linhas": 1, "objetivos": 1, "indicadores": 1, "metricas": 1}
    with transacao_de_leitura() as conexao:
        lido = repositorio.ler_plano(conexao, 1)
        for item in ("linha", "objetivo", "indicador", "metrica"):
            assert repositorio.plano_do_item(conexao, item, 1) is None
        assert repositorio.nomes_abaixo_de(conexao, "linha", 1) == []
        assert repositorio.nomes_abaixo_de(conexao, "objetivo", 1) == []
        assert repositorio.nomes_abaixo_de(conexao, "indicador", 1) == []
        datas = conexao.execute("SELECT removido_em FROM metrica ORDER BY id").fetchall()
        assert len(repositorio_do_registro.registros_do_indicador(conexao, 1)) == 1
    assert lido is not None
    assert lido.linhas == []
    assert datas == [("2027-07-20",), ("2027-07-01",)]
    with pytest.raises(ErroDoMapa, match="indicador 1 não existe"):
        registrar_valor(1, "2027-07-06", 1, "Outro café")


def plano_valendo() -> None:
    """Carreira com 100%, um objetivo e o indicador Cafés com uma métrica por semestre."""
    preparar_banco()
    montagem.iniciar_plano(2027)
    mudar.definir_linha(1, "Carreira", "Desenvolvimento da carreira")
    mudar.definir_objetivo(1, "Aumentar networking", "Conhecer pessoas")
    mudar.definir_indicador(1, "Cafés", "Cafés tomados", "contagem", None, None)
    mudar.definir_metrica(1, "2027-01-01", "2027-06-30", 12)
    mudar.definir_metrica(1, "2027-07-01", "2027-12-31", 12)
    mudar.definir_pesos(1, {"1": 100})
    conclusao.concluir_plano(1)


def criar_linha_de_estudos() -> None:
    mudar.definir_linha(1, "Estudos", "Aprender", "Quero estudar")


def revisao() -> int:
    with transacao_de_leitura() as conexao:
        return revisao_atual(conexao)


def mudancas(plano: int = 1) -> list[dict[str, Any]]:
    historico: list[dict[str, Any]] = consulta.ver_mudancas(plano)["mudancas"]
    return historico


@pytest.mark.parametrize(
    ("registrado", "metrica", "campos", "antes", "depois"),
    [
        (
            ("2027-07-15", 2),
            2,
            {"valor": 8},
            {"valor": Decimal(12), "progresso": "16,66%"},
            {"valor": Decimal(8), "progresso": "25%"},
        ),
        (
            ("2027-06-25", 9),
            1,
            {"valor": 9},
            {"valor": Decimal(12), "progresso": "75%"},
            {"valor": Decimal(9), "progresso": "100%"},
        ),
        (
            ("2027-06-25", 3),
            2,
            {"inicio": "2027-06-01"},
            {"inicio": date(2027, 7, 1), "progresso": "0%"},
            {"inicio": date(2027, 6, 1), "progresso": "25%"},
        ),
    ],
)
def test_correcao_de_metrica_mostra_o_progresso_antes_e_depois(
    registrado: tuple[str, int],
    metrica: int,
    campos: dict[str, object],
    antes: dict[str, object],
    depois: dict[str, object],
) -> None:
    plano_valendo()
    registrar_valor(1, *registrado, "Cafés")

    resposta = mudar.corrigir_item("metrica", metrica, campos, "Ajuste")

    assert resposta == {"id": metrica, "antes": antes, "depois": depois}
    assert "progresso" not in mudancas()[0]["antes"]


def test_historico_guarda_cada_mudanca_em_ordem(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo()
    mudar.corrigir_item("metrica", 2, {"valor": 8}, "  Menos cafés  ")
    mudar.definir_metrica(1, "2027-01-01", "2027-12-31", 20, "Ano todo")
    criar_linha_de_estudos()
    mudar.definir_objetivo(2, "Falar inglês", "Fluência", "Quero estudar")
    mudar.definir_indicador(2, "Nota", "Nota da prova", "medida", "pontos", "maior", "Quero estudar")
    mudar.definir_metrica(2, "2027-07-01", "2027-12-31", 7.5, "Quero estudar")
    monkeypatch.setenv("MAPA_AGORA", "2027-08-02T12:00:00-03:00")
    mudar.definir_pesos(1, {"1": 60.5, "2": 39.5}, "Mais tempo")
    mudar.corrigir_item("linha", 1, {"nome": "Trabalho"}, "Outro nome")
    mudar.remover_item("metrica", 3, "Sem o ano todo")

    historico = mudancas()

    assert [(mudanca["comando"], mudanca["item"]) for mudanca in historico] == [
        ("corrigir_item", "métrica 2, de Cafés"),
        ("definir_metrica", "métrica 3, de Cafés"),
        ("definir_linha", "linha 2, Estudos"),
        ("definir_objetivo", "objetivo 2, Falar inglês"),
        ("definir_indicador", "indicador 2, Nota"),
        ("definir_metrica", "métrica 4, de Nota"),
        ("definir_pesos", "pesos das linhas"),
        ("corrigir_item", "linha 1, Carreira"),
        ("remover_item", "métrica 3, de Cafés"),
    ]
    assert historico[0] == {
        "data": date(2027, 7, 20),
        "comando": "corrigir_item",
        "item": "métrica 2, de Cafés",
        "antes": {"valor": Decimal(12)},
        "depois": {"valor": Decimal(8)},
        "motivo": "Menos cafés",
    }
    assert historico[4]["antes"] is None
    assert historico[4]["depois"] == {
        "nome": "Nota",
        "descricao": "Nota da prova",
        "tipo": "medida",
        "unidade": "pontos",
        "direcao": "maior",
    }
    assert historico[5]["depois"] == {"inicio": "2027-07-01", "fim": "2027-12-31", "valor": Decimal("7.5")}
    assert historico[6]["data"] == date(2027, 8, 2)
    assert historico[6]["antes"] == {"1": Decimal(100), "2": None}
    assert historico[6]["depois"] == {"1": Decimal("60.5"), "2": Decimal("39.5")}
    assert historico[8]["depois"] is None


def test_remocao_conta_o_que_saiu_e_os_registros_dos_indicadores() -> None:
    plano_valendo()
    criar_linha_de_estudos()
    registrar_valor(1, "2027-07-15", 2, "Dois cafés em julho")

    da_metrica = mudar.remover_item("metrica", 2, "Só o primeiro semestre")
    da_linha = mudar.remover_item("linha", 1, "Só estudos")

    assert da_metrica == {"removidos": {"metricas": 1}, "registros": 0}
    assert da_linha == {
        "removidos": {"linhas": 1, "objetivos": 1, "indicadores": 1, "metricas": 1},
        "registros": 1,
    }
    assert mudancas()[-1]["antes"] == {"nome": "Carreira", "descricao": "Desenvolvimento da carreira"}


RECUSAS_DO_PLANO_VALENDO: list[tuple[Callable[[], object], str]] = [
    (
        lambda: mudar.definir_linha(1, "Outra", "Outra"),
        "O plano 1 está valendo, e toda mudança precisa de um motivo. Informe o campo motivo.",
    ),
    (
        lambda: mudar.remover_item("plano", 1, "Recomeçar"),
        "O plano 1 já foi concluído e não pode ser removido. Remova só os itens que não quer mais.",
    ),
    (
        lambda: mudar.remover_item("linha", 1, "Mudei de ideia"),
        "A linha 1, Carreira, é a única do plano e não pode ser removida. Crie outra linha antes.",
    ),
    (
        lambda: mudar.corrigir_item("metrica", 2, {"valor": 12}, "Conferência"),
        "A correção não muda nada na métrica 2. Confira os valores.",
    ),
    (
        lambda: mudar.definir_pesos(1, {"1": 100}, "Conferência"),
        "A correção não muda nada nos pesos das linhas. Confira os valores.",
    ),
    (
        lambda: mudar.definir_pesos(1, {"1": 95}, "Menos peso"),
        "Os pesos somam 95%. Faltam 5% para chegar a 100%.",
    ),
    (
        lambda: mudar.corrigir_item("plano", 1, {"nome": "Outro"}),
        "O tipo plano não vale aqui. Use linha, objetivo, indicador ou metrica.",
    ),
]


@pytest.mark.parametrize(("comando", "mensagem"), RECUSAS_DO_PLANO_VALENDO)
def test_recusa_nao_grava_nada(comando: Callable[[], object], mensagem: str) -> None:
    plano_valendo()
    antes = consulta_do_plano.ver_plano(1), revisao()

    with pytest.raises(ErroDoMapa) as recusa:
        comando()

    assert f"{recusa.value.o_que_faltou} {recusa.value.como_corrigir}" == mensagem
    assert (consulta_do_plano.ver_plano(1), revisao()) == antes
    assert mudancas() == []


def test_pesos_so_sao_definidos_com_todas_as_linhas_completas() -> None:
    plano_valendo()
    criar_linha_de_estudos()
    antes = revisao()

    with pytest.raises(ErroDoMapa) as recusa:
        mudar.definir_pesos(1, {"1": 60, "2": 40}, "Dar espaço")

    assert recusa.value.o_que_faltou == "A linha 2, Estudos, ainda não tem métrica."
    assert recusa.value.como_corrigir == "Complete ou remova a linha antes de definir os pesos."
    assert revisao() == antes


def test_montagem_nao_entra_no_historico_e_ignora_o_motivo() -> None:
    preparar_banco()
    montagem.iniciar_plano(2027)
    mudar.definir_linha(1, "Carreira", "Carreira", "Qualquer")
    mudar.corrigir_item("linha", 1, {"nome": "Carreira"}, "  ")

    assert mudar.definir_pesos(1, {"1": 100}, 5) == {"id": 1}
    assert mudar.remover_item("linha", 1) == {
        "removidos": {"linhas": 1, "objetivos": 0, "indicadores": 0, "metricas": 0}
    }
    assert mudancas() == []


def test_plano_encerrado_recusa_e_ainda_mostra_o_historico(monkeypatch: pytest.MonkeyPatch) -> None:
    plano_valendo()
    mudar.corrigir_item("metrica", 2, {"valor": 8}, "Menos cafés")
    monkeypatch.setenv("MAPA_AGORA", "2028-01-05T12:00:00-03:00")

    with pytest.raises(ErroDoMapa, match="só pode ser consultado"):
        mudar.corrigir_item("metrica", 2, {"valor": 6}, "Menos ainda")

    assert len(mudancas()) == 1


def test_historico_de_plano_que_nao_existe() -> None:
    preparar_banco()

    with pytest.raises(ErroDoMapa, match="O plano 9 não existe"):
        consulta.ver_mudancas(9)


def test_ferramentas_mostram_os_nulos_do_antes_e_do_depois() -> None:
    plano_valendo()
    criar_linha_de_estudos()
    mudar.definir_objetivo(2, "Falar inglês", "Fluência", "Quero estudar")
    mudar.definir_indicador(2, "Aulas", "Aulas feitas", "contagem", None, None, "Quero estudar")
    mudar.definir_metrica(2, "2027-07-01", "2027-12-31", 40, "Quero estudar")

    resposta = ferramentas_de_montagem.definir_pesos(1, {"1": 60, "2": 40}, "Dar espaço")
    historico = ferramentas_de_montagem.ver_mudancas(1)

    assert resposta == {
        "status": "success",
        "id": 1,
        "antes": {"1": 100, "2": None},
        "depois": {"1": 60, "2": 40},
    }
    assert historico["plano"] == 1
    assert historico["mudancas"][0]["antes"] is None
    assert historico["mudancas"][-1]["antes"] == {"1": 100, "2": None}
    assert historico["mudancas"][-1]["data"] == "2027-07-20"
    assert json.dumps(historico)


@pytest.mark.parametrize("motivo", ['{"cafés": 2}', "[2]", "null"])
def test_motivo_com_cara_de_json_e_guardado_como_veio(motivo: str) -> None:
    plano_valendo()
    servidor = MCPServer("teste")
    ferramentas_de_montagem.registrar_ferramentas(servidor)
    envio = {"tipo": "metrica", "id": 2, "valor": 8, "motivo": motivo}

    anyio.run(servidor.call_tool, "corrigir_item", envio)

    assert [mudanca["motivo"] for mudanca in mudancas()] == [motivo]


def test_etapa_criada_e_removida_com_o_plano_valendo() -> None:
    plano_valendo()
    etapa = mudar.definir_objetivo(None, "Conversar mais", "Puxar conversa", "Ir por etapas", 1)
    anterior = mudar.definir_objetivo(None, "Cumprimentar", "Dizer bom dia", "Ir por etapas", etapa)
    indicador = mudar.definir_indicador(anterior, "Dias", "Dias", "contagem", None, None, "Medir a etapa")
    mudar.definir_metrica(indicador, "2027-07-01", "2027-09-30", 30, "Medir a etapa")
    registrar_valor(indicador, "2027-07-05", 1, "Dei bom dia")

    resposta = mudar.remover_item("objetivo", etapa, "Não preciso mais da etapa")

    assert resposta == {"removidos": {"objetivos": 2, "indicadores": 1, "metricas": 1}, "registros": 1}
    linhas = consulta_do_plano.ver_plano(1)["linhas"]
    assert [objetivo["id"] for objetivo in linhas[0]["objetivos"]] == [1]
    assert linhas[0]["objetivos"][0]["intermediarios"] == []
    assert [mudanca["item"] for mudanca in consulta.ver_mudancas(1)["mudancas"]] == [
        "objetivo 2, Conversar mais",
        "objetivo 3, Cumprimentar",
        "indicador 2, Dias",
        "métrica 3, de Dias",
        "objetivo 2, Conversar mais",
    ]


def test_etapa_no_plano_valendo_pede_motivo() -> None:
    plano_valendo()
    with pytest.raises(ErroDoMapa, match="toda mudança precisa de um motivo"):
        mudar.definir_objetivo(None, "Conversar mais", "Puxar conversa", None, 1)
