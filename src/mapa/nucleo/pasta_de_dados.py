"""Onde os dados da pessoa ficam."""

import os
from pathlib import Path

from platformdirs import user_data_path

from mapa.nucleo.erros import ErroDoMapa

VARIAVEL_DA_PASTA = "MAPA_DADOS"
SO_O_DONO_NA_PASTA = 0o700
SO_O_DONO_NO_ARQUIVO = 0o600


def pasta_de_dados() -> Path:
    """A pasta em `MAPA_DADOS` ou a pasta de dados do sistema operacional."""
    escolhida = os.environ.get(VARIAVEL_DA_PASTA)
    return Path(escolhida).expanduser() if escolhida else user_data_path("RealLifeRPG", appauthor=False)


def caminho_do_banco() -> Path:
    """O arquivo do banco dentro da pasta de dados."""
    return pasta_de_dados() / "mapa.db"


def criar_arquivo_privado(arquivo: Path) -> None:
    """Cria a pasta e o arquivo, se faltarem, e deixa só o dono do sistema ler os dois."""
    try:
        arquivo.parent.mkdir(mode=SO_O_DONO_NA_PASTA, parents=True, exist_ok=True)
        arquivo.touch(mode=SO_O_DONO_NO_ARQUIVO)
        if os.name == "posix":
            arquivo.parent.chmod(SO_O_DONO_NA_PASTA)
            arquivo.chmod(SO_O_DONO_NO_ARQUIVO)
    except OSError as erro:
        raise ErroDoMapa(
            f"Não foi possível preparar a pasta de dados {arquivo.parent}: {erro.strerror}",
            f"dê a você permissão de escrita nela ou escolha outra pasta em {VARIAVEL_DA_PASTA}.",
        ) from erro
