"""A ferramenta que a IA usa para mostrar como a pessoa está. Só traduz a entrada e a saída."""

from mcp.server import MCPServer

from mapa.mcp.ferramentas_de_montagem import Data, Inteiro, Resposta
from mapa.mcp.ferramentas_de_registro import responder
from mapa.nucleo.andamento.aplicacao import consulta


def ver_andamento(plano: Inteiro = None, inicio: Data = None, fim: Data = None) -> Resposta:
    """Mostra o conquistado no ano ou, com inicio e fim AAAA-MM-DD, o avanço no período, e os atrasos.

    Sem plano, é o que está valendo.
    """
    return responder(lambda: consulta.ver_andamento(plano, inicio, fim))


def registrar_ferramentas(servidor: MCPServer) -> None:
    """Põe a ferramenta de andamento no servidor."""
    servidor.add_tool(ver_andamento)
