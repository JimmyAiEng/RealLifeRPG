"""Transações, revisão e migrações."""

import sqlite3
from pathlib import Path

import pytest

from mapa.nucleo.banco import (
    preparar_banco,
    revisao_atual,
    transacao_de_escrita,
    transacao_de_leitura,
)
from mapa.nucleo.migracoes import MIGRACOES, aplicar_migracoes, versao_do_banco


@pytest.fixture(autouse=True)
def pasta_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    preparar_banco()


def test_escrita_aumenta_a_revisao() -> None:
    with transacao_de_escrita():
        pass
    with transacao_de_leitura() as conexao:
        assert revisao_atual(conexao) == 1


def gravar_e_falhar() -> None:
    with transacao_de_escrita() as conexao:
        conexao.execute("UPDATE revisao SET numero = 50")
        raise RuntimeError


def test_escrita_com_erro_nao_muda_nada() -> None:
    with pytest.raises(RuntimeError):
        gravar_e_falhar()
    with transacao_de_leitura() as conexao:
        assert revisao_atual(conexao) == 0


def test_preparar_de_novo_mantem_os_dados() -> None:
    with transacao_de_escrita():
        pass
    preparar_banco()
    with transacao_de_leitura() as conexao:
        assert revisao_atual(conexao) == 1


def test_migracao_que_falha_deixa_o_banco_como_estava() -> None:
    migracoes_com_defeito = (
        *MIGRACOES,
        ("CREATE TABLE nova (a) STRICT",),
        ("CREATE TABLE boa (a INTEGER)", "ERRO"),
    )
    with transacao_de_leitura() as conexao:
        conexao.execute("COMMIT")
        with pytest.raises(sqlite3.OperationalError):
            aplicar_migracoes(conexao, migracoes_com_defeito)
        tabelas = {linha[0] for linha in conexao.execute("SELECT name FROM sqlite_master")}
        assert "nova" not in tabelas
        assert "boa" not in tabelas
        assert versao_do_banco(conexao) == len(MIGRACOES)
        conexao.execute("BEGIN")
