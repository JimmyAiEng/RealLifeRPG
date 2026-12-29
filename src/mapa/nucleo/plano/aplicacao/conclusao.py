"""Conclui o plano e encerra a montagem."""

from typing import Any, cast

from mapa.nucleo.banco import transacao_de_escrita
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.aplicacao.montagem import id_em_montagem
from mapa.nucleo.plano.dominio.plano import (
    Plano,
    exigir_nenhum_valendo,
    metricas_encerradas,
    o_que_falta,
)
from mapa.nucleo.plano.infraestrutura import repositorio
from mapa.nucleo.relogio import hoje


class PlanoIncompleto(ErroDoMapa):
    """A recusa de concluir, com a lista do que falta."""

    def __init__(self, plano: int, falta: list[str]) -> None:
        super().__init__(
            f"O plano {plano} ainda não pode ser concluído.", "Resolva o que falta e tente de novo."
        )
        self.falta = falta


def concluir_plano(plano: object) -> dict[str, Any]:
    """Põe o plano completo para valer e diz quais métricas já terminaram."""
    with transacao_de_escrita() as conexao:
        id_do_plano = id_em_montagem(conexao, plano, "plano")
        lido = cast("Plano", repositorio.ler_plano(conexao, id_do_plano))
        falta = o_que_falta(lido)
        if falta:
            raise PlanoIncompleto(id_do_plano, falta)
        data_de_hoje = hoje()
        exigir_nenhum_valendo(id_do_plano, repositorio.planos(conexao), data_de_hoje)
        repositorio.concluir(conexao, id_do_plano, data_de_hoje)
        return {"id": id_do_plano, "metricas_encerradas": metricas_encerradas(lido, data_de_hoje)}
