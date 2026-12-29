"""Tempo de resposta, gravações juntas e queda no registro e na anulação (RNF-01, RNF-05 e RNF-06)."""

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

from mapa.nucleo.banco import preparar_banco, revisao_atual, transacao_de_escrita, transacao_de_leitura
from mapa.nucleo.mudanca.aplicacao import mudar
from mapa.nucleo.plano.aplicacao import conclusao, montagem
from mapa.nucleo.registro.aplicacao import anular, consulta, registrar
from mapa.nucleo.registro.dominio.validacao import Envio
from mapa.nucleo.registro.infraestrutura import repositorio
from mapa.nucleo.relogio import agora
from mapa.nucleo.verificacao import verificar_banco

REGISTROS_NO_BANCO = 10_000
REGISTROS_JUNTOS = 1000
PROCESSOS = 4
QUEDAS = 10
LINHAS = 10
INDICADORES_POR_LINHA = 4
DIA_DO_FATO = "2027-02-10"

REGISTRAR_SEM_PARAR = """
import sys
from itertools import count

from mapa.nucleo.registro.aplicacao import registrar

indicador, dia, queda = int(sys.argv[1]), sys.argv[2], sys.argv[3]
for numero in count():
    registrar.registrar_valor(indicador, dia, 90, f"Queda {queda}, registro {numero}")
    print(numero, flush=True)
"""


@pytest.fixture
def indicador(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> int:
    """Um indicador de um plano valendo, com 10 linhas, 40 indicadores e 480 métricas."""
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    monkeypatch.setenv("MAPA_AGORA", "2026-12-29T12:00:00-03:00")
    preparar_banco()
    plano = montagem.iniciar_plano(2027)
    linhas, indicadores = [], []
    for numero in range(LINHAS):
        linha = mudar.definir_linha(plano, f"Linha {numero}", "Carga")
        objetivo = mudar.definir_objetivo(linha, "Objetivo", "Carga")
        for posicao in range(INDICADORES_POR_LINHA):
            novo = mudar.definir_indicador(objetivo, f"Indicador {posicao}", "Carga", "medida", "kg", "menor")
            for mes in range(1, 13):
                fim = date(2027, mes, monthrange(2027, mes)[1])
                mudar.definir_metrica(novo, f"2027-{mes:02}-01", fim.isoformat(), 1)
            indicadores.append(novo)
        linhas.append(linha)
    mudar.definir_pesos(plano, {str(linha): 10 for linha in linhas})
    conclusao.concluir_plano(plano)
    monkeypatch.setenv("MAPA_AGORA", "2027-06-15T12:00:00-03:00")
    return indicadores[0]


def registros_gravados() -> list[tuple[int, str, str, str]]:
    with transacao_de_leitura() as conexao:
        return conexao.execute("SELECT indicador, data, valor, texto FROM registro ORDER BY id").fetchall()


async def segundos_das_ferramentas(indicador: int) -> dict[str, float]:
    servidor = StdioServerParameters(
        command=str(Path(sys.executable).parent / "mapa"), args=["mcp"], env=dict(os.environ)
    )
    envio = {"indicador": indicador, "data": "2027-06-15", "valor": 90, "texto": "Pesagem"}
    chamadas: tuple[tuple[str, dict[str, object]], ...] = (
        ("listar_indicadores", {}),
        ("registrar_valor", envio),
        ("listar_registros", {"indicador": indicador}),
        ("anular_registro", {"id": 1, "motivo": "Engano"}),
    )
    duracoes = {}
    async with Client(stdio_client(servidor), read_timeout_seconds=30) as ia:
        for ferramenta, argumentos in chamadas:
            inicio = time.monotonic()
            resposta = await ia.call_tool(ferramenta, argumentos)
            duracoes[ferramenta] = time.monotonic() - inicio
            assert resposta.structured_content is not None
            assert resposta.structured_content["status"] == "success"
    return duracoes


def test_ferramentas_respondem_em_ate_500_ms_com_10_000_registros(indicador: int) -> None:
    with transacao_de_escrita() as conexao:
        for numero in range(REGISTROS_NO_BANCO):
            dia = date(2027, 1, 1) + timedelta(numero % 165)
            envio = Envio(indicador, dia, Decimal(90), f"Registro {numero}")
            repositorio.inserir(conexao, envio, agora())
    duracoes = anyio.run(segundos_das_ferramentas, indicador)
    assert max(duracoes.values()) <= 0.5, duracoes


def gravar_registros(autor: int, indicador: int) -> None:
    for numero in range(REGISTROS_JUNTOS // PROCESSOS):
        registrar.registrar_valor(indicador, DIA_DO_FATO, 90, f"Processo {autor}, registro {numero}")


def test_processos_registram_juntos_sem_perda_nem_erro(indicador: int) -> None:
    contexto = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(PROCESSOS, mp_context=contexto) as executor:
        list(executor.map(gravar_registros, range(PROCESSOS), [indicador] * PROCESSOS, timeout=120))
    assert sorted(texto for *_, texto in registros_gravados()) == sorted(
        f"Processo {autor}, registro {numero}"
        for autor in range(PROCESSOS)
        for numero in range(REGISTROS_JUNTOS // PROCESSOS)
    )
    verificar_banco()


def registrar_e_anular(autor: int, indicador: int) -> None:
    for numero in range(REGISTROS_JUNTOS // PROCESSOS):
        texto = f"Processo {autor}, registro {numero}"
        gravado = registrar.registrar_valor(indicador, DIA_DO_FATO, 90, texto)
        if numero % 2:
            anular.anular_registro(gravado["id"], "Carga")


def test_processos_registram_e_anulam_juntos_sem_perda_nem_erro(indicador: int) -> None:
    contexto = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(PROCESSOS, mp_context=contexto) as executor:
        list(executor.map(registrar_e_anular, range(PROCESSOS), [indicador] * PROCESSOS, timeout=120))
    listas = consulta.listar_registros(indicador)
    for lista, resto in (("registros", 0), ("anulados", 1)):
        assert sorted(registro["texto"] for registro in listas[lista]) == sorted(
            f"Processo {autor}, registro {numero}"
            for autor in range(PROCESSOS)
            for numero in range(resto, REGISTROS_JUNTOS // PROCESSOS, 2)
        )
    verificar_banco()


def test_queda_no_meio_da_gravacao_de_registros(indicador: int) -> None:
    for queda in range(QUEDAS):
        antes = registros_gravados()
        with transacao_de_leitura() as conexao:
            revisao_antes = revisao_atual(conexao)
        comando = [sys.executable, "-c", REGISTRAR_SEM_PARAR, str(indicador), DIA_DO_FATO, str(queda)]
        with subprocess.Popen(comando, stdout=subprocess.PIPE, text=True) as processo:
            assert processo.stdout is not None
            try:
                assert select.select([processo.stdout], [], [], 30)[0]
                confirmados = processo.stdout.readline()
                time.sleep(queda * 0.007)
            finally:
                processo.send_signal(signal.SIGKILL)
            confirmados += processo.stdout.read()
        assert processo.returncode == -signal.SIGKILL
        verificar_banco()
        novos = registros_gravados()[len(antes) :]
        assert len(novos) >= len(confirmados.split()) > 0
        assert novos == [
            (indicador, DIA_DO_FATO, "90", f"Queda {queda}, registro {numero}")
            for numero in range(len(novos))
        ]
        with transacao_de_leitura() as conexao:
            assert revisao_atual(conexao) - revisao_antes == len(novos)
