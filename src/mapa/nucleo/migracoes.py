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
    (
        "CREATE TABLE plano (id INTEGER PRIMARY KEY AUTOINCREMENT, ano INTEGER NOT NULL UNIQUE, "
        "concluido_em TEXT) STRICT",
        "CREATE TABLE linha (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "plano INTEGER NOT NULL REFERENCES plano (id) ON DELETE CASCADE, "
        "nome TEXT NOT NULL, descricao TEXT NOT NULL, peso TEXT) STRICT",
        "CREATE TABLE objetivo (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "linha INTEGER NOT NULL REFERENCES linha (id) ON DELETE CASCADE, "
        "nome TEXT NOT NULL, descricao TEXT NOT NULL) STRICT",
        "CREATE TABLE indicador (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "objetivo INTEGER NOT NULL REFERENCES objetivo (id) ON DELETE CASCADE, "
        "nome TEXT NOT NULL, descricao TEXT NOT NULL, tipo TEXT NOT NULL, unidade TEXT, direcao TEXT) STRICT",
        "CREATE TABLE metrica (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "indicador INTEGER NOT NULL REFERENCES indicador (id) ON DELETE CASCADE, "
        "inicio TEXT NOT NULL, fim TEXT NOT NULL, valor TEXT NOT NULL) STRICT",
    ),
    (
        "CREATE TABLE registro (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "indicador INTEGER NOT NULL REFERENCES indicador (id), "
        "data TEXT NOT NULL, valor TEXT NOT NULL, texto TEXT NOT NULL, registrado_em TEXT NOT NULL) STRICT",
        "CREATE INDEX registro_por_indicador_e_data ON registro (indicador, data)",
    ),
    (
        "ALTER TABLE linha ADD COLUMN removido_em TEXT",
        "ALTER TABLE objetivo ADD COLUMN removido_em TEXT",
        "ALTER TABLE indicador ADD COLUMN removido_em TEXT",
        "ALTER TABLE metrica ADD COLUMN removido_em TEXT",
        "CREATE TABLE mudanca (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "plano INTEGER NOT NULL REFERENCES plano (id), "
        "data TEXT NOT NULL, comando TEXT NOT NULL, item TEXT NOT NULL, "
        "antes TEXT, depois TEXT, motivo TEXT NOT NULL) STRICT",
    ),
    (
        "ALTER TABLE registro ADD COLUMN anulado_em TEXT",
        "ALTER TABLE registro ADD COLUMN motivo_da_anulacao TEXT",
    ),
    ("ALTER TABLE objetivo ADD COLUMN leva_a INTEGER REFERENCES objetivo (id) ON DELETE CASCADE",),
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
