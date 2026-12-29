"""As ferramentas que a IA usa para registrar o que a pessoa fez. Só traduzem a entrada e a saída."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from mcp.server import MCPServer

from mapa.mcp.ferramentas_de_montagem import Data, Inteiro, Numero, Resposta, TextoComoVeio
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.registro.aplicacao import anular, consulta, registrar


def _para_json(valor: object) -> Any:
    if isinstance(valor, dict):
        return {chave: _para_json(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_para_json(item) for item in valor]
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return int(valor) if valor == valor.to_integral_value() else float(valor)
    return valor


def responder(acao: Callable[[], Resposta]) -> Resposta:
    """Traduz o resultado ou a recusa para a resposta, mantendo os campos nulos."""
    try:
        return {"status": "success", **_para_json(acao())}
    except ErroDoMapa as erro:
        recusa = {"status": "error", "mensagem": f"{erro.o_que_faltou} {erro.como_corrigir}"}
        if isinstance(erro, registrar.RegistroIncompleto | anular.AnulacaoIncompleta):
            return recusa | {"falta": erro.falta}
        return recusa


def listar_indicadores() -> Resposta:
    """Mostra a data de hoje e os indicadores do plano que está valendo, com os IDs e o andamento."""
    return responder(consulta.listar_indicadores)


def registrar_valor(
    indicador: Inteiro = None,
    data: Data = None,
    valor: Numero = None,
    texto: TextoComoVeio = None,  # type: ignore[assignment]
) -> Resposta:
    """Grava o que a pessoa fez num indicador, na data AAAA-MM-DD do fato, com as palavras dela."""
    return responder(lambda: registrar.registrar_valor(indicador, data, valor, texto))


def listar_registros(indicador: Inteiro = None) -> Resposta:
    """Mostra os registros de um indicador, com os IDs, e à parte os que foram anulados."""
    return responder(lambda: consulta.listar_registros(indicador))


def anular_registro(
    id: Inteiro = None,  # noqa: A002
    motivo: TextoComoVeio = None,  # type: ignore[assignment]
) -> Resposta:
    """Faz um registro errado deixar de contar, sem apagá-lo, pelo ID e com o motivo."""
    return responder(lambda: anular.anular_registro(id, motivo))


def registrar_ferramentas(servidor: MCPServer) -> None:
    """Põe as ferramentas de registro no servidor."""
    for ferramenta in (listar_indicadores, registrar_valor, listar_registros, anular_registro):
        servidor.add_tool(ferramenta)
