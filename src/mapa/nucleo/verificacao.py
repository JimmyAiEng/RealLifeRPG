"""A conferência de integridade do banco."""

import sqlite3
from contextlib import closing
from pathlib import Path

from mapa.nucleo.banco import (
    banco_esta_danificado,
    conectar,
    erro_de_banco_danificado,
    recusar_sqlite_com_defeito,
)
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.migracoes import recusar_banco_mais_novo
from mapa.nucleo.pasta_de_dados import caminho_do_banco


def verificar_banco() -> Path:
    """Confere o banco sem alterá-lo e devolve onde ele está."""
    recusar_sqlite_com_defeito()
    caminho = caminho_do_banco()
    if not caminho.exists():
        raise ErroDoMapa(
            f"Ainda não há banco em {caminho.parent}",
            "conecte uma IA por `mapa mcp` ou abra a interface com `mapa web`, que criam o banco.",
        )
    try:
        with closing(conectar(caminho, "ro")) as conexao:
            _recusar_banco_danificado(conexao, caminho)
            recusar_banco_mais_novo(conexao)
    except sqlite3.DatabaseError as erro:
        if banco_esta_danificado(erro):
            raise erro_de_banco_danificado(caminho) from erro
        raise
    return caminho


def _recusar_banco_danificado(conexao: sqlite3.Connection, caminho: Path) -> None:
    resultado = conexao.execute("PRAGMA integrity_check(1)").fetchone()[0]
    chave_orfa = conexao.execute("PRAGMA foreign_key_check").fetchone()
    if resultado != "ok" or chave_orfa is not None:
        raise erro_de_banco_danificado(caminho)
