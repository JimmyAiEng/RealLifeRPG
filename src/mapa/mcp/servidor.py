"""O servidor MCP por stdio."""

import logging
from importlib.metadata import version

from mcp.server import MCPServer

from mapa.nucleo.banco import preparar_banco

registro_de_log = logging.getLogger(__name__)


def servir() -> None:
    """Prepara o banco e atende uma IA até ela encerrar a conexão."""
    preparar_banco()
    registro_de_log.info("Servidor MCP pronto")
    MCPServer("RealLifeRPG", version=version("reallife-rpg")).run()
