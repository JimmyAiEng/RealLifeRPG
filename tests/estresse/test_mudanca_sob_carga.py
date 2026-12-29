"""Tempo de resposta e gravações juntas na mudança do plano valendo (RNF-01 e RNF-05)."""

import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from mapa.nucleo.banco import preparar_banco, transacao_de_escrita, transacao_de_leitura
from mapa.nucleo.mudanca.aplicacao import consulta, mudar
from mapa.nucleo.plano.aplicacao import conclusao, montagem
from mapa.nucleo.registro.aplicacao import registrar
from mapa.nucleo.registro.dominio.validacao import Envio
from mapa.nucleo.registro.infraestrutura import repositorio
from mapa.nucleo.relogio import agora
from mapa.nucleo.verificacao import verificar_banco
from tests.estresse.test_montagem_sob_carga import montar_plano_grande

REGISTROS_NO_BANCO = 10_000
GRAVACOES = 1000
PROCESSOS = 4
GRAVACOES_POR_PROCESSO = GRAVACOES // PROCESSOS
METRICAS_CORRIGIDAS = (1, 13)
INDICADOR = 1
DIA_DO_FATO = "2027-02-10"


@pytest.fixture(autouse=True)
def plano_valendo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    monkeypatch.setenv("MAPA_AGORA", "2026-12-29T12:00:00-03:00")
    preparar_banco()
    montagem.iniciar_plano(2027)
    montar_plano_grande()
    conclusao.concluir_plano(1)
    monkeypatch.setenv("MAPA_AGORA", "2027-06-15T12:00:00-03:00")


async def segundos_da_correcao() -> float:
    servidor = StdioServerParameters(
        command=str(Path(sys.executable).parent / "mapa"), args=["mcp"], env=dict(os.environ)
    )
    correcao = {"tipo": "metrica", "id": 1, "valor": 2, "motivo": "Carga"}
    async with Client(stdio_client(servidor), read_timeout_seconds=30) as ia:
        inicio = time.monotonic()
        resposta = await ia.call_tool("corrigir_item", correcao)
        duracao = time.monotonic() - inicio
    assert resposta.structured_content is not None
    assert resposta.structured_content["status"] == "success"
    return duracao


def test_corrigir_metrica_responde_em_ate_500_ms_com_10_000_registros() -> None:
    with transacao_de_escrita() as conexao:
        for numero in range(REGISTROS_NO_BANCO):
            dia = date(2027, 1, 1) + timedelta(numero % 165)
            envio = Envio(INDICADOR, dia, Decimal(1), f"Registro {numero}")
            repositorio.inserir(conexao, envio, agora())
    assert anyio.run(segundos_da_correcao) <= 0.5


def corrigir_metrica(metrica: int) -> None:
    for numero in range(GRAVACOES_POR_PROCESSO):
        mudar.corrigir_item("metrica", metrica, {"valor": 2 + numero % 2}, f"Métrica {metrica}, {numero}")


def registrar_valores(autor: int) -> None:
    for numero in range(GRAVACOES_POR_PROCESSO):
        registrar.registrar_valor(INDICADOR, DIA_DO_FATO, 1, f"Processo {autor}, registro {numero}")


def test_processos_mudam_e_registram_juntos_sem_perda_nem_erro() -> None:
    autores = range(PROCESSOS - len(METRICAS_CORRIGIDAS))
    contexto = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(PROCESSOS, mp_context=contexto) as executor:
        processos = [executor.submit(corrigir_metrica, metrica) for metrica in METRICAS_CORRIGIDAS]
        processos += [executor.submit(registrar_valores, autor) for autor in autores]
        for processo in processos:
            processo.result(timeout=120)
    motivos = [mudanca["motivo"] for mudanca in consulta.ver_mudancas(1)["mudancas"]]
    assert sorted(motivos) == sorted(
        f"Métrica {metrica}, {numero}"
        for metrica in METRICAS_CORRIGIDAS
        for numero in range(GRAVACOES_POR_PROCESSO)
    )
    with transacao_de_leitura() as conexao:
        textos = [texto for (texto,) in conexao.execute("SELECT texto FROM registro")]
    assert sorted(textos) == sorted(
        f"Processo {autor}, registro {numero}"
        for autor in autores
        for numero in range(GRAVACOES_POR_PROCESSO)
    )
    verificar_banco()
