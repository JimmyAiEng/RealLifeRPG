"""Tempo de resposta, gravações juntas e queda numa remoção do plano (RNF-01, RNF-05 e RNF-06)."""

import multiprocessing
import os
import select
import signal
import subprocess
import sys
import time
from calendar import monthrange
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from mapa.nucleo.banco import preparar_banco, transacao_de_escrita, transacao_de_leitura
from mapa.nucleo.mudanca.aplicacao import mudar
from mapa.nucleo.plano.aplicacao import consulta, montagem
from mapa.nucleo.plano.infraestrutura import repositorio
from mapa.nucleo.verificacao import verificar_banco

PROCESSOS = 4
GRAVACOES = 1000
QUEDAS = 10
LINHAS_POR_QUEDA = 40
INDICADORES_POR_LINHA = 4
METRICAS_POR_INDICADOR_REMOVIDO = 25
PRIMEIRO_DIA = date(2027, 1, 1)

REMOVER_LINHAS = """
import sys

from mapa.nucleo.mudanca.aplicacao import mudar

primeira, *demais = map(int, sys.argv[1:])
mudar.remover_item("linha", primeira)
print("pronto", flush=True)
for linha in demais:
    mudar.remover_item("linha", linha)
"""


@pytest.fixture(autouse=True)
def plano_vazio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    monkeypatch.setenv("MAPA_AGORA", "2026-12-29T12:00:00-03:00")
    preparar_banco()
    montagem.iniciar_plano(2027)


def montar_plano_grande() -> None:
    """10 linhas, 40 indicadores e 480 métricas, com pesos."""
    linhas = []
    for numero in range(10):
        linha = mudar.definir_linha(1, f"Linha {numero}", "Carga")
        objetivo = mudar.definir_objetivo(linha, "Objetivo", "Carga")
        for posicao in range(INDICADORES_POR_LINHA):
            indicador = mudar.definir_indicador(
                objetivo, f"Indicador {posicao}", "Carga", "contagem", None, None
            )
            for mes in range(1, 13):
                fim = date(2027, mes, monthrange(2027, mes)[1])
                mudar.definir_metrica(indicador, f"2027-{mes:02}-01", fim.isoformat(), 1)
        linhas.append(linha)
    mudar.definir_pesos(1, {str(linha): 10 for linha in linhas})


async def segundos_do_ver_plano() -> float:
    servidor = StdioServerParameters(
        command=str(Path(sys.executable).parent / "mapa"), args=["mcp"], env=dict(os.environ)
    )
    async with Client(stdio_client(servidor), read_timeout_seconds=30) as ia:
        inicio = time.monotonic()
        resposta = await ia.call_tool("ver_plano", {"plano": 1})
        duracao = time.monotonic() - inicio
    assert resposta.structured_content is not None
    assert resposta.structured_content["status"] == "success"
    assert len(resposta.structured_content["linhas"]) == 10
    return duracao


def test_ver_plano_grande_responde_em_ate_500_ms() -> None:
    montar_plano_grande()
    assert anyio.run(segundos_do_ver_plano) <= 0.5


def gravar_itens(autor: int) -> None:
    linha = mudar.definir_linha(1, f"Linha {autor}", "Carga")
    objetivo = mudar.definir_objetivo(linha, "Objetivo", "Carga")
    indicador = mudar.definir_indicador(objetivo, "Indicador", "Carga", "contagem", None, None)
    for dias in range(GRAVACOES // PROCESSOS - 3):
        dia = (PRIMEIRO_DIA + timedelta(dias)).isoformat()
        mudar.definir_metrica(indicador, dia, dia, 1)


def test_processos_gravam_itens_juntos_sem_erro() -> None:
    contexto = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(PROCESSOS, mp_context=contexto) as executor:
        list(executor.map(gravar_itens, range(PROCESSOS), timeout=120))
    linhas = consulta.ver_plano(1)["linhas"]
    metricas = [
        metrica for linha in linhas for metrica in linha["objetivos"][0]["indicadores"][0]["metricas"]
    ]
    assert len(linhas) == PROCESSOS
    assert len(metricas) == GRAVACOES - 3 * PROCESSOS
    verificar_banco()


def inserir_linhas_completas() -> list[int]:
    linhas = []
    with transacao_de_escrita() as conexao:
        for _ in range(LINHAS_POR_QUEDA):
            linha = repositorio.inserir_linha(conexao, 1, "Linha", "Carga")
            objetivo = repositorio.inserir_objetivo(conexao, linha, None, "Objetivo", "Carga")
            for _ in range(INDICADORES_POR_LINHA):
                indicador = repositorio.inserir_indicador(
                    conexao, objetivo, "Indicador", "Carga", "contagem", None, None
                )
                for dias in range(METRICAS_POR_INDICADOR_REMOVIDO):
                    dia = PRIMEIRO_DIA + timedelta(dias)
                    repositorio.inserir_metrica(conexao, indicador, dia, dia, Decimal(1))
            linhas.append(linha)
    return linhas


def linhas_inteiras_no_banco() -> set[int]:
    """Os IDs das linhas, depois de conferir que nenhuma remoção ficou pela metade."""
    with transacao_de_leitura() as conexao:
        linhas = {identificador for (identificador,) in conexao.execute("SELECT id FROM linha")}
        abaixo = conexao.execute(
            "SELECT (SELECT count(*) FROM objetivo), (SELECT count(*) FROM indicador), "
            "(SELECT count(*) FROM metrica)"
        ).fetchone()
    indicadores = len(linhas) * INDICADORES_POR_LINHA
    assert abaixo == (len(linhas), indicadores, indicadores * METRICAS_POR_INDICADOR_REMOVIDO)
    return linhas


def test_queda_no_meio_da_remocao() -> None:
    sobras = []
    for queda in range(QUEDAS):
        novas = inserir_linhas_completas()
        with subprocess.Popen(
            [sys.executable, "-c", REMOVER_LINHAS, *map(str, novas)], stdout=subprocess.PIPE, text=True
        ) as processo:
            assert processo.stdout is not None
            try:
                assert select.select([processo.stdout], [], [], 30)[0]
                assert processo.stdout.readline() == "pronto\n"
                time.sleep(queda * 0.007)
            finally:
                processo.send_signal(signal.SIGKILL)
        verificar_banco()
        restantes = linhas_inteiras_no_banco().intersection(novas)
        assert len(restantes) < LINHAS_POR_QUEDA
        sobras.append(len(restantes))
    assert any(sobras)
