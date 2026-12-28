"""As versões do esquema do banco, em ordem."""

import logging
import sqlite3
from collections.abc import Sequence

from mapa.nucleo.erros import ErroDoMapa

registro_de_log = logging.getLogger(__name__)

Migracao = Sequence[str]

MIGRACOES: Sequence[Migracao] = (
    (
        "CREATE TABLE revisao (unica INTEGER PRIMARY KEY CHECK (unica = 1), numero INTEGER NOT NULL) STRICT",
        "INSERT INTO revisao (unica, numero) VALUES (1, 0)",
    ),
)


def versao_do_banco(conexao: sqlite3.Connection) -> int:
    """Quantas migrações o banco já recebeu."""
    return int(conexao.execute("PRAGMA user_version").fetchone()[0])


def recusar_banco_mais_novo(conexao: sqlite3.Connection, migracoes: Sequence[Migracao] = MIGRACOES) -> None:
    """Impede que uma versão antiga do software use um esquema que ela não conhece."""
    versao = versao_do_banco(conexao)
    if versao > len(migracoes):
        raise ErroDoMapa(
            f"O banco está na versão {versao}, e este software só conhece até a versão {len(migracoes)}.",
            "atualize o RealLifeRPG para a versão mais recente.",
        )


def aplicar_migracoes(conexao: sqlite3.Connection, migracoes: Sequence[Migracao] = MIGRACOES) -> None:
    """Aplica as migrações que faltam numa transação só: ou todas valem, ou nenhuma."""
    conexao.execute("BEGIN IMMEDIATE")
    try:
        recusar_banco_mais_novo(conexao, migracoes)
        versao_anterior = versao_do_banco(conexao)
        for migracao in migracoes[versao_anterior:]:
            for instrucao in migracao:
                conexao.execute(instrucao)
        conexao.execute(f"PRAGMA user_version = {len(migracoes)}")
    except BaseException:
        conexao.execute("ROLLBACK")
        raise
    conexao.execute("COMMIT")
    registro_de_log.debug("Banco na versão %d, antes %d", len(migracoes), versao_anterior)
