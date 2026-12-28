"""O comando `mapa`."""

import argparse
import logging
import os
import sys
from collections.abc import Sequence

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.verificacao import verificar_banco

VARIAVEL_DO_LOG = "MAPA_LOG"
NIVEIS_DE_LOG = ("DEBUG", "INFO", "WARNING", "ERROR")
PORTA_PADRAO = 8427
SAIDA_COM_ERRO = 1
SAIDA_INTERROMPIDA = 130


def _configurar_log() -> None:
    """Manda os logs para a saída de erro, com detalhes só do próprio software."""
    nivel = os.environ.get(VARIAVEL_DO_LOG, "WARNING").upper()
    if nivel not in NIVEIS_DE_LOG:
        raise ErroDoMapa(
            f"{VARIAVEL_DO_LOG} não aceita o valor {nivel}", f"use um destes: {', '.join(NIVEIS_DE_LOG)}."
        )
    logging.basicConfig(
        stream=sys.stderr, level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    logging.getLogger("mapa").setLevel(nivel)


def _servir_mcp(_opcoes: argparse.Namespace) -> None:
    from mapa.mcp.servidor import servir  # noqa: PLC0415

    servir()


def _servir_web(opcoes: argparse.Namespace) -> None:
    from mapa.web.servidor import servir  # noqa: PLC0415

    servir(opcoes.porta)


def _verificar(_opcoes: argparse.Namespace) -> None:
    print(f"O banco está íntegro: {verificar_banco()}")


def _porta(texto: str) -> int:
    porta = int(texto)
    if not 0 <= porta <= 65535:  # noqa: PLR2004
        raise ValueError(texto)
    return porta


def _interpretador() -> argparse.ArgumentParser:
    interpretador = argparse.ArgumentParser(prog="mapa", description="RealLifeRPG, o seu plano do ano.")
    comandos = interpretador.add_subparsers(required=True, metavar="comando")

    mcp = comandos.add_parser("mcp", help="atende uma IA por MCP")
    mcp.set_defaults(executar=_servir_mcp)

    web = comandos.add_parser("web", help="abre a interface no navegador")
    web.add_argument(
        "--porta", type=_porta, default=PORTA_PADRAO, help="porta da interface; 0 escolhe uma livre"
    )
    web.set_defaults(executar=_servir_web)

    verificar = comandos.add_parser("verificar", help="confere a integridade do banco")
    verificar.set_defaults(executar=_verificar)
    return interpretador


def principal(argumentos: Sequence[str] | None = None) -> int:
    """Executa o comando e devolve o código de saída."""
    opcoes = _interpretador().parse_args(argumentos)
    try:
        _configurar_log()
        opcoes.executar(opcoes)
    except ErroDoMapa as erro:
        print(erro, file=sys.stderr)
        return SAIDA_COM_ERRO
    except KeyboardInterrupt:
        return SAIDA_INTERROMPIDA
    return 0
