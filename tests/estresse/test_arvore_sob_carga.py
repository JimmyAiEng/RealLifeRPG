"""Tempo para a árvore abrir e consultas da tela durante gravações juntas (RNF-03 e RNF-05)."""

import json
import os
import signal
import subprocess
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection
from urllib.parse import urlsplit

import anyio
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import expect, sync_playwright

from mapa.nucleo.banco import transacao_de_leitura
from mapa.nucleo.verificacao import verificar_banco
from tests.e2e.conftest import COMANDO
from tests.estresse.test_andamento_sob_carga import REGISTROS_NO_BANCO, plano_cheio  # noqa: F401

pytestmark = pytest.mark.usefixtures("plano_cheio")

GRAVACOES = 1000
PROCESSOS = 4
GRAVACOES_POR_PROCESSO = GRAVACOES // PROCESSOS
METRICAS = 480
INDICADORES = (1, 11, 21, 31)
DIA_DO_FATO = "2027-02-10"
CONSULTAS = (
    "/api/revisao",
    "/api/arvore",
    *(f"/api/indicadores/{indicador}/registros" for indicador in INDICADORES),
)


@pytest.fixture
def endereco() -> Iterator[str]:
    comando = [COMANDO, "web", "--porta", "0"]
    with subprocess.Popen(comando, stdout=subprocess.PIPE, text=True) as processo:
        assert processo.stdout is not None
        try:
            yield processo.stdout.readline().strip().removeprefix("Interface em ")
        finally:
            processo.send_signal(signal.SIGINT)
            processo.wait(30)


def test_arvore_aparece_em_ate_2_s_com_10_000_registros(endereco: str) -> None:
    with sync_playwright() as playwright, closing(playwright.chromium.launch()) as navegador:
        page = navegador.new_page()
        inicio = time.monotonic()
        page.goto(endereco)
        expect(page.get_by_role("tree")).to_be_visible()
        expect(page.locator('[data-item^="metrica-"]')).to_have_count(METRICAS)
        duracao = time.monotonic() - inicio
    assert duracao <= 2


async def registrar_por_um_processo(autor: int) -> None:
    servidor = StdioServerParameters(command=COMANDO, args=["mcp"], env=dict(os.environ))
    async with Client(stdio_client(servidor), read_timeout_seconds=30) as ia:
        for numero in range(GRAVACOES_POR_PROCESSO):
            envio = {
                "indicador": INDICADORES[autor],
                "data": DIA_DO_FATO,
                "valor": 90,
                "texto": f"Processo {autor}, registro {numero}",
            }
            resposta = await ia.call_tool("registrar_valor", envio)
            assert resposta.structured_content is not None
            assert resposta.structured_content["status"] == "success", resposta.structured_content


async def registrar_por_processos_juntos() -> None:
    async with anyio.create_task_group() as tarefas:
        for autor in range(PROCESSOS):
            tarefas.start_soon(registrar_por_um_processo, autor)


def consultar_ate(fim: threading.Event, endereco: str) -> set[int]:
    revisoes = set()
    with closing(HTTPConnection(urlsplit(endereco).netloc, timeout=30)) as conexao:
        while not fim.is_set():
            for caminho in CONSULTAS:
                conexao.request("GET", caminho)
                resposta = conexao.getresponse()
                corpo = json.loads(resposta.read())
                assert resposta.status == 200, corpo
                if caminho == "/api/revisao":
                    revisoes.add(corpo["revisao"])
    return revisoes


def test_processos_gravam_com_a_tela_consultando_sem_perda_nem_erro(endereco: str) -> None:
    fim = threading.Event()
    with ThreadPoolExecutor(1) as tela:
        consultas = tela.submit(consultar_ate, fim, endereco)
        try:
            anyio.run(registrar_por_processos_juntos)
        finally:
            fim.set()
        assert len(consultas.result(timeout=60)) > 1
    with transacao_de_leitura() as conexao:
        textos = [texto for (texto,) in conexao.execute("SELECT texto FROM registro")]
    assert len(textos) == REGISTROS_NO_BANCO + GRAVACOES
    assert {texto for texto in textos if texto.startswith("Processo ")} == {
        f"Processo {autor}, registro {numero}"
        for autor in range(PROCESSOS)
        for numero in range(GRAVACOES_POR_PROCESSO)
    }
    verificar_banco()
