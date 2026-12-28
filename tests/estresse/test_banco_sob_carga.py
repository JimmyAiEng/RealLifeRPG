"""Concorrência, queda e tempo de abertura (RNF-02, RNF-05 e RNF-06)."""

import multiprocessing
import select
import signal
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

from mapa.nucleo.banco import (
    preparar_banco,
    revisao_atual,
    transacao_de_escrita,
    transacao_de_leitura,
)
from mapa.nucleo.verificacao import verificar_banco

PROCESSOS = 4
GRAVACOES = 1000
QUEDAS = 15

GRAVAR_PARES_SEM_PARAR = """
from mapa.nucleo.banco import transacao_de_escrita

def gravar_par():
    with transacao_de_escrita() as conexao:
        conexao.execute("INSERT INTO par (metade) VALUES (1)")
        conexao.execute("INSERT INTO par (metade) VALUES (2)")

gravar_par()
print("pronto", flush=True)
while True:
    gravar_par()
"""


@pytest.fixture(autouse=True)
def pasta_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))


def gravar(quantidade: int) -> None:
    preparar_banco()
    for _ in range(quantidade):
        with transacao_de_escrita():
            pass


def ler_ate(revisao_final: int) -> bool:
    preparar_banco()
    anterior = 0
    while anterior < revisao_final:
        with transacao_de_leitura() as conexao:
            atual = revisao_atual(conexao)
        if atual < anterior:
            return False
        anterior = atual
    return True


def test_processos_gravam_juntos_sem_perder_nada() -> None:
    contexto = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(PROCESSOS + 1, mp_context=contexto) as executor:
        leitura = executor.submit(ler_ate, GRAVACOES)
        escritas = [executor.submit(gravar, GRAVACOES // PROCESSOS) for _ in range(PROCESSOS)]
        for escrita in escritas:
            escrita.result(timeout=120)
        assert leitura.result(timeout=30)
    with transacao_de_leitura() as conexao:
        assert revisao_atual(conexao) == GRAVACOES
    verificar_banco()


def test_queda_no_meio_da_gravacao() -> None:
    preparar_banco()
    with transacao_de_escrita() as conexao:
        conexao.execute("CREATE TABLE par (metade INTEGER)")
    for queda in range(QUEDAS):
        with subprocess.Popen(
            [sys.executable, "-c", GRAVAR_PARES_SEM_PARAR], stdout=subprocess.PIPE, text=True
        ) as processo:
            assert processo.stdout is not None
            try:
                assert select.select([processo.stdout], [], [], 30)[0]
                assert processo.stdout.readline() == "pronto\n"
                time.sleep(0.02 + queda * 0.007)
            finally:
                processo.send_signal(signal.SIGKILL)
        verificar_banco()
        with transacao_de_leitura() as conexao:
            primeiras, segundas = conexao.execute(
                "SELECT count(*) FILTER (WHERE metade = 1), count(*) FILTER (WHERE metade = 2) FROM par"
            ).fetchone()
        assert primeiras == segundas > 0


def test_servidor_mcp_abre_em_ate_3_segundos() -> None:
    inicio = time.monotonic()
    pedido = (
        '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",'
        '"capabilities":{},"clientInfo":{"name":"teste","version":"1"}}}\n'
    )
    with subprocess.Popen(
        [str(Path(sys.executable).parent / "mapa"), "mcp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as processo:
        assert processo.stdin is not None
        assert processo.stdout is not None
        processo.stdin.write(pedido)
        processo.stdin.flush()
        assert '"result"' in processo.stdout.readline()
        duracao = time.monotonic() - inicio
        processo.stdin.close()
    assert duracao <= 3
