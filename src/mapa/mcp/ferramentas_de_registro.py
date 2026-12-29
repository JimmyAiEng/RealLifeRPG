"""As ferramentas que a IA usa para registrar o que a pessoa fez. Só traduzem a entrada e a saída."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Annotated, Any

from mcp.server import MCPServer
from pydantic import SkipValidation, WithJsonSchema

from mapa.mcp.ferramentas_de_montagem import Data, Inteiro, Numero, Resposta
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.registro.aplicacao import consulta, registrar

TextoComoVeio = Annotated[str, SkipValidation, WithJsonSchema({"type": "string"})]
"""Anotado como `str` para o SDK não ler como JSON o que a pessoa disse. O núcleo confere o tipo."""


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


def _responder(acao: Callable[[], Resposta]) -> Resposta:
    try:
        return {"status": "success", **_para_json(acao())}
    except ErroDoMapa as erro:
        recusa = {"status": "error", "mensagem": f"{erro.o_que_faltou} {erro.como_corrigir}"}
        if isinstance(erro, registrar.RegistroIncompleto):
            return recusa | {"falta": erro.falta}
        return recusa


def listar_indicadores() -> Resposta:
    """Mostra a data de hoje e os indicadores do plano que está valendo, com os IDs e o andamento."""
    return _responder(consulta.listar_indicadores)


def registrar_valor(
    indicador: Inteiro = None,
    data: Data = None,
    valor: Numero = None,
    texto: TextoComoVeio = None,  # type: ignore[assignment]
) -> Resposta:
    """Grava o que a pessoa fez num indicador, na data AAAA-MM-DD do fato, com as palavras dela."""
    return _responder(lambda: registrar.registrar_valor(indicador, data, valor, texto))


def registrar_ferramentas(servidor: MCPServer) -> None:
    """Põe as ferramentas de registro no servidor."""
    for ferramenta in (listar_indicadores, registrar_valor):
        servidor.add_tool(ferramenta)
