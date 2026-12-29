"""Migração da mudança do plano e remoção que guarda o item."""

import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from mapa.nucleo.banco import conectar, preparar_banco, transacao_de_escrita, transacao_de_leitura
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.migracoes import MIGRACOES, aplicar_migracoes
from mapa.nucleo.pasta_de_dados import caminho_do_banco, criar_arquivo_privado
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
    objetivo = repositorio.inserir_objetivo(conexao, linha, "Descansar", "Descansar")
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
