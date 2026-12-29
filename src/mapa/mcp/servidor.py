"""O servidor MCP por stdio."""

import logging
from importlib.metadata import version

from mcp.server import MCPServer

from mapa.mcp import (
    ferramentas_de_andamento,
    ferramentas_de_montagem,
    ferramentas_de_prova,
    ferramentas_de_registro,
)
from mapa.mcp.roteiros import (
    CORRECAO_DE_REGISTRO,
    RESUMO_DA_PROVA,
    RESUMO_DA_REVISAO,
    RESUMO_DO_ANDAMENTO,
    REVISAO_SEMANAL,
    SIM_ANTES_DE_MUDAR,
)
from mapa.nucleo.banco import preparar_banco

registro_de_log = logging.getLogger(__name__)

INSTRUCOES = (
    "Antes de registrar_valor, chame listar_indicadores para saber os IDs dos indicadores e a data de hoje. "
    "Se não estiver claro qual é o indicador, pergunte à pessoa. "
    "No campo texto, guarde as palavras da pessoa."
)


def servir() -> None:
    """Prepara o banco e atende uma IA até ela encerrar a conexão."""
    preparar_banco()
    registro_de_log.info("Servidor MCP pronto")
    servidor = MCPServer(
        "RealLifeRPG",
        version=version("reallife-rpg"),
        instructions=" ".join(
            (
                INSTRUCOES,
                CORRECAO_DE_REGISTRO,
                RESUMO_DA_REVISAO,
                RESUMO_DA_PROVA,
                SIM_ANTES_DE_MUDAR,
                RESUMO_DO_ANDAMENTO,
            )
        ),
    )
    ferramentas_de_montagem.registrar_ferramentas(servidor)
    ferramentas_de_registro.registrar_ferramentas(servidor)
    ferramentas_de_prova.registrar_ferramentas(servidor)
    ferramentas_de_andamento.registrar_ferramentas(servidor)

    @servidor.prompt(name="revisao_semanal")
    def revisao_semanal() -> str:
        """Roteiro para fazer a revisão da semana com a pessoa."""
        return REVISAO_SEMANAL

    servidor.run()
