"""A ferramenta que entrega à IA a prova de domínio de um assunto."""

from mcp.server import MCPServer

from mapa.mcp.ferramentas_de_montagem import Resposta
from mapa.mcp.roteiros import PROVA_DE_DOMINIO


def ver_roteiro_da_prova() -> Resposta:
    """Mostra o roteiro da prova de domínio de um assunto, para aplicar antes de registrar o valor."""
    return {"status": "success", "roteiro": PROVA_DE_DOMINIO}


def registrar_ferramentas(servidor: MCPServer) -> None:
    """Põe a ferramenta da prova no servidor."""
    servidor.add_tool(ver_roteiro_da_prova)
