"""Conexões e transações do banco, seguras para vários processos."""

import sqlite3
import time
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.migracoes import aplicar_migracoes
from mapa.nucleo.pasta_de_dados import caminho_do_banco, criar_arquivo_privado

VERSAO_MINIMA_DO_SQLITE = (3, 51, 3)
ESPERA_PELO_BANCO_EM_SEGUNDOS = 10.0
INTERVALO_ENTRE_TENTATIVAS_EM_SEGUNDOS = 0.02


def recusar_sqlite_com_defeito() -> None:
    """Recusa as versões do SQLite que podem corromper um banco em modo WAL."""
    if sqlite3.sqlite_version_info < VERSAO_MINIMA_DO_SQLITE:
        minima = ".".join(map(str, VERSAO_MINIMA_DO_SQLITE))
        raise ErroDoMapa(
            f"O SQLite deste Python é o {sqlite3.sqlite_version}, que pode corromper o banco. "
            f"A versão mínima é a {minima}.",
            "instale o RealLifeRPG com o Python do uv, que traz um SQLite atual.",
        )


def conectar(caminho: Path, modo: str) -> sqlite3.Connection:
    """Abre o banco que já existe, em `rw` ou `ro`, com as proteções de toda conexão."""
    conexao = sqlite3.connect(
        f"{caminho.resolve().as_uri()}?mode={modo}",
        uri=True,
        timeout=ESPERA_PELO_BANCO_EM_SEGUNDOS,
        isolation_level=None,
    )
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def banco_esta_danificado(erro: sqlite3.Error) -> bool:
    """Diz se o SQLite recusou o conteúdo do arquivo, e não o acesso a ele."""
    return getattr(erro, "sqlite_errorcode", None) in {sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB}


def erro_de_banco_danificado(caminho: Path) -> ErroDoMapa:
    """O erro que mostra onde está o arquivo danificado."""
    return ErroDoMapa(
        f"O banco está danificado: {caminho}",
        "guarde uma cópia do arquivo e volte a uma versão anterior dele, se tiver uma.",
    )


def _ativar_wal(conexao: sqlite3.Connection) -> None:
    """Ativa o WAL, insistindo enquanto outro processo cria o mesmo banco."""
    limite = time.monotonic() + ESPERA_PELO_BANCO_EM_SEGUNDOS
    while True:
        try:
            conexao.execute("PRAGMA journal_mode = WAL")
        except sqlite3.OperationalError as erro:
            if erro.sqlite_errorcode != sqlite3.SQLITE_BUSY or time.monotonic() > limite:
                raise
            time.sleep(INTERVALO_ENTRE_TENTATIVAS_EM_SEGUNDOS)
        else:
            return


def preparar_banco() -> None:
    """Cria o banco no primeiro uso e aplica as migrações que faltam."""
    recusar_sqlite_com_defeito()
    caminho = caminho_do_banco()
    criar_arquivo_privado(caminho)
    try:
        with closing(conectar(caminho, "rw")) as conexao:
            _ativar_wal(conexao)
            aplicar_migracoes(conexao)
    except sqlite3.DatabaseError as erro:
        if banco_esta_danificado(erro):
            raise erro_de_banco_danificado(caminho) from erro
        raise


@contextmanager
def _transacao(inicio: str) -> Iterator[sqlite3.Connection]:
    with closing(conectar(caminho_do_banco(), "rw")) as conexao:
        conexao.execute(inicio)
        try:
            yield conexao
        except BaseException:
            conexao.execute("ROLLBACK")
            raise
        conexao.execute("COMMIT")


@contextmanager
def transacao_de_leitura() -> Iterator[sqlite3.Connection]:
    """Lê tudo do mesmo instante do banco."""
    with _transacao("BEGIN") as conexao:
        yield conexao


@contextmanager
def transacao_de_escrita() -> Iterator[sqlite3.Connection]:
    """Reserva a escrita antes de ler e aumenta a revisão ao gravar."""
    with _transacao("BEGIN IMMEDIATE") as conexao:
        yield conexao
        conexao.execute("UPDATE revisao SET numero = numero + 1")


def revisao_atual(conexao: sqlite3.Connection) -> int:
    """O número que muda a cada escrita."""
    return int(conexao.execute("SELECT numero FROM revisao").fetchone()[0])
