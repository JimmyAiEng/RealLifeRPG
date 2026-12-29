"""Tempo de resposta do andamento (RNF-01)."""

import os
import sys
import time
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from mapa.nucleo.banco import preparar_banco, transacao_de_escrita
from mapa.nucleo.mudanca.aplicacao import mudar
from mapa.nucleo.plano.aplicacao import conclusao, montagem
from mapa.nucleo.registro.dominio.validacao import Envio
from mapa.nucleo.registro.infraestrutura import repositorio
from mapa.nucleo.relogio import agora

REGISTROS_NO_BANCO = 10_000
LINHAS = 10
INDICADORES_POR_LINHA = 4


@pytest.fixture
def plano_cheio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Um plano valendo com 40 indicadores, 480 métricas e 10.000 registros."""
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
    monkeypatch.setenv("MAPA_AGORA", "2027-12-15T12:00:00-03:00")
    with transacao_de_escrita() as conexao:
        for numero in range(REGISTROS_NO_BANCO):
            envio = Envio(
                indicadores[numero % len(indicadores)],
                date(2027, 1, 1) + timedelta(numero % 348),
                Decimal(90 - numero % 80),
                f"Registro {numero}",
            )
            repositorio.inserir(conexao, envio, agora())


async def segundos_do_andamento() -> dict[str, float]:
    servidor = StdioServerParameters(
        command=str(Path(sys.executable).parent / "mapa"), args=["mcp"], env=dict(os.environ)
    )
    pedidos = {"ano": {}, "período": {"inicio": "2027-01-01", "fim": "2027-12-31"}}
    duracoes = {}
    async with Client(stdio_client(servidor), read_timeout_seconds=30) as ia:
        for pedido, argumentos in pedidos.items():
            inicio = time.monotonic()
            resposta = await ia.call_tool("ver_andamento", argumentos)
            duracoes[pedido] = time.monotonic() - inicio
            assert resposta.structured_content is not None
            assert resposta.structured_content["status"] == "success"
    return duracoes


@pytest.mark.usefixtures("plano_cheio")
def test_andamento_responde_em_ate_500_ms_com_10_000_registros() -> None:
    duracoes = anyio.run(segundos_do_andamento)
    assert max(duracoes.values()) <= 0.5, duracoes
