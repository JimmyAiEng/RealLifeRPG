"""O servidor da interface web."""

import socket
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from mapa.nucleo.banco import preparar_banco
from mapa.nucleo.erros import ErroDoMapa
from mapa.web.rotas import ROTAS_DA_ARVORE
from mapa.web.seguranca import PROTECOES

ENDERECO_LOCAL = "127.0.0.1"
ARQUIVOS_DA_PAGINA = Path(__file__).parent / "estaticos"


def _pagina(_requisicao: Request) -> FileResponse:
    return FileResponse(ARQUIVOS_DA_PAGINA / "index.html")


def criar_aplicacao() -> Starlette:
    """As rotas da interface, com as proteções."""
    return Starlette(
        routes=[
            Route("/", _pagina),
            *ROTAS_DA_ARVORE,
            Mount("/estaticos", StaticFiles(directory=ARQUIVOS_DA_PAGINA)),
        ],
        middleware=PROTECOES,
    )


def _reservar_porta(porta: int) -> socket.socket:
    try:
        return socket.create_server((ENDERECO_LOCAL, porta))
    except OSError as erro:
        raise ErroDoMapa(
            f"Não foi possível usar a porta {porta}: {erro.strerror}",
            "feche o programa que usa essa porta ou escolha outra com `mapa web --porta`.",
        ) from erro


def servir(porta: int) -> None:
    """Prepara o banco e atende a interface até a pessoa encerrar o comando."""
    preparar_banco()
    with _reservar_porta(porta) as entrada:
        print(f"Interface em http://{ENDERECO_LOCAL}:{entrada.getsockname()[1]}", flush=True)
        uvicorn.Server(uvicorn.Config(criar_aplicacao(), log_config=None, access_log=False)).run([entrada])
