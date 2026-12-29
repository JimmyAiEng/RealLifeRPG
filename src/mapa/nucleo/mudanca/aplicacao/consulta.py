"""Mostra o histórico de mudanças de um plano."""

from dataclasses import asdict
from typing import Any

from mapa.nucleo.banco import transacao_de_leitura
from mapa.nucleo.mudanca.infraestrutura import repositorio
from mapa.nucleo.plano.aplicacao.montagem import nao_existe
from mapa.nucleo.plano.dominio import validacao
from mapa.nucleo.plano.infraestrutura import repositorio as repositorio_do_plano


def ver_mudancas(plano: object) -> dict[str, Any]:
    """As mudanças feitas no plano enquanto ele valia, na ordem em que foram feitas.

    Datas saem como `date`, e valores e pesos, como `Decimal`.
    """
    identificador = validacao.identificador(plano, "plano")
    with transacao_de_leitura() as conexao:
        if repositorio_do_plano.plano_do_item(conexao, "plano", identificador) is None:
            raise nao_existe("plano", identificador)
        mudancas = repositorio.ler(conexao, identificador)
    return {"plano": identificador, "mudancas": [asdict(mudanca) for mudanca in mudancas]}
