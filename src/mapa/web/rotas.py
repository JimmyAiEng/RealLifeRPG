"""As rotas de leitura da árvore. Só traduzem a entrada e a saída."""

import json
import re
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from mapa.nucleo.arvore.aplicacao import consulta
from mapa.nucleo.erros import ErroDoMapa

NUMERO_DE_ID = re.compile(r"[0-9]{1,19}")


def _em_texto(valor: date | Decimal) -> str:
    return valor.isoformat() if isinstance(valor, date) else format(valor, "f")


class _RespostaJson(JSONResponse):
    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False, default=_em_texto).encode()


def _responder(leitura: Callable[[], dict[str, Any]]) -> JSONResponse:
    try:
        return _RespostaJson(leitura())
    except ErroDoMapa as erro:
        return _RespostaJson({"mensagem": f"{erro.o_que_faltou} {erro.como_corrigir}"}, status_code=404)


def _identificador(texto: str | None) -> int | str | None:
    """O número, quando o texto é um. Senão, o próprio texto, que o núcleo recusa."""
    return int(texto) if texto is not None and NUMERO_DE_ID.fullmatch(texto) else texto


def _revisao(_requisicao: Request) -> JSONResponse:
    return _responder(consulta.revisao)


def _arvore(requisicao: Request) -> JSONResponse:
    plano = _identificador(requisicao.query_params.get("plano"))
    return _responder(lambda: consulta.arvore(plano))


def _registros(requisicao: Request) -> JSONResponse:
    indicador = _identificador(requisicao.path_params["indicador"])
    return _responder(lambda: consulta.registros_do_indicador(indicador))


ROTAS_DA_ARVORE = (
    Route("/api/revisao", _revisao),
    Route("/api/arvore", _arvore),
    Route("/api/indicadores/{indicador}/registros", _registros),
)
