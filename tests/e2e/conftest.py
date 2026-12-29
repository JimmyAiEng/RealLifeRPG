"""Usa o software por fora: processos reais, cliente MCP real e navegador real."""

import os
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager
from pathlib import Path
from typing import TextIO

import playwright
import pytest
from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

COMANDO = str(Path(sys.executable).parent / "mapa")
LIMITE_EM_SEGUNDOS = 30

Ambiente = dict[str, str]
ConectarIA = Callable[..., AbstractContextManager[Client]]
RodarComando = Callable[..., subprocess.CompletedProcess[str]]


def usar_outro_node_se_o_do_playwright_nao_abrir() -> None:
    """O Node do Playwright exige a libatomic, que falta em imagens mínimas como a da Fabriquinha."""
    node_do_playwright = Path(playwright.__file__).parent / "driver" / "node"
    node_do_sistema = shutil.which("node")
    abriu = (
        subprocess.run([node_do_playwright, "--version"], capture_output=True, check=False).returncode == 0
    )
    if not abriu and node_do_sistema:
        os.environ.setdefault("PLAYWRIGHT_NODEJS_PATH", node_do_sistema)


usar_outro_node_se_o_do_playwright_nao_abrir()


@pytest.fixture
def pasta(tmp_path: Path) -> Path:
    """A pasta de dados do teste, ainda vazia."""
    pasta = tmp_path / "dados"
    pasta.mkdir()
    return pasta


@pytest.fixture
def ambiente(pasta: Path) -> Ambiente:
    """As variáveis que cada processo do teste recebe."""
    herdadas = {nome: valor for nome, valor in os.environ.items() if not nome.startswith("MAPA_")}
    return herdadas | {"MAPA_DADOS": str(pasta)}


@pytest.fixture
def portal() -> Iterator[BlockingPortal]:
    """Roda o cliente MCP, que é assíncrono, a partir de passos síncronos."""
    with start_blocking_portal() as portal:
        yield portal


@pytest.fixture
def conectar_ia(portal: BlockingPortal, ambiente: Ambiente) -> ConectarIA:
    """Abre uma conexão MCP com um processo próprio."""

    def conectar(hoje: str | None = None, log: TextIO = sys.stderr) -> AbstractContextManager[Client]:
        data_fixa = {"MAPA_AGORA": f"{hoje}T12:00:00-03:00"} if hoje else {}
        servidor = StdioServerParameters(command=COMANDO, args=["mcp"], env=ambiente | data_fixa)
        transporte = stdio_client(servidor, errlog=log)
        return portal.wrap_async_context_manager(Client(transporte, read_timeout_seconds=LIMITE_EM_SEGUNDOS))

    return conectar


@pytest.fixture
def rodar(ambiente: Ambiente) -> RodarComando:
    """Roda o comando até o fim."""

    def rodar(
        *argumentos: str, entrada: str | None = None, variaveis: Mapping[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [COMANDO, *argumentos],
            env=ambiente | dict(variaveis or {}),
            input=entrada,
            capture_output=True,
            text=True,
            timeout=LIMITE_EM_SEGUNDOS,
            check=False,
        )

    return rodar


@pytest.fixture
def endereco_da_interface(ambiente: Ambiente) -> Iterator[str]:
    """Abre `mapa web` numa porta livre e o encerra como a pessoa faria, com Ctrl+C."""
    with subprocess.Popen(
        [COMANDO, "web", "--porta", "0"], env=ambiente, stdout=subprocess.PIPE, text=True
    ) as processo:
        assert processo.stdout is not None
        yield processo.stdout.readline().strip().removeprefix("Interface em ")
        processo.send_signal(signal.SIGINT)
        assert processo.wait(LIMITE_EM_SEGUNDOS) == 130
