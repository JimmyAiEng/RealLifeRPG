"""Mostra o plano."""

from dataclasses import asdict
from typing import Any

from mapa.nucleo.banco import transacao_de_leitura
from mapa.nucleo.plano.aplicacao.montagem import nao_existe
from mapa.nucleo.plano.dominio import pesos, validacao
from mapa.nucleo.plano.dominio.plano import estado, o_que_falta
from mapa.nucleo.plano.infraestrutura import repositorio
from mapa.nucleo.relogio import hoje


def ver_plano(plano: object) -> dict[str, Any]:
    """O plano inteiro, com o estado e o que falta.

    Datas, valores e pesos saem como `date`, `Decimal` e `Fraction`.
    """
    identificador = validacao.identificador(plano, "plano")
    with transacao_de_leitura() as conexao:
        lido = repositorio.ler_plano(conexao, identificador)
    if lido is None:
        raise nao_existe("plano", identificador)
    return asdict(pesos.dividir(lido)) | {"estado": estado(lido.ano, hoje()), "falta": o_que_falta(lido)}
