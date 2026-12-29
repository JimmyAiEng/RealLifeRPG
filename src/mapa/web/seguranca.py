"""As proteções de toda resposta e requisição da interface web."""

from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import Response

HOSTS_DO_PROPRIO_COMPUTADOR = ("127.0.0.1", "localhost")

CABECALHOS_DE_SEGURANCA = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; "
        "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}


async def _acrescentar_cabecalhos(requisicao: Request, responder: RequestResponseEndpoint) -> Response:
    resposta = await responder(requisicao)
    resposta.headers.update(CABECALHOS_DE_SEGURANCA)
    return resposta


PROTECOES = (
    Middleware(BaseHTTPMiddleware, dispatch=_acrescentar_cabecalhos),
    Middleware(TrustedHostMiddleware, allowed_hosts=HOSTS_DO_PROPRIO_COMPUTADOR, www_redirect=False),
)
