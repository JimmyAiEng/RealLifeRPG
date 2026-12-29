"""Faz um registro errado deixar de contar, sem apagá-lo."""

import sqlite3
from datetime import date
from typing import Any

from mapa.nucleo.banco import transacao_de_escrita
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.plano import ENCERRADO, estado
from mapa.nucleo.plano.dominio.validacao import MAIOR_ID, data_por_extenso
from mapa.nucleo.plano.infraestrutura import repositorio as repositorio_do_plano
from mapa.nucleo.registro.aplicacao.registrar import antes_e_depois
from mapa.nucleo.registro.dominio import validacao
from mapa.nucleo.registro.infraestrutura import repositorio
from mapa.nucleo.relogio import hoje


class AnulacaoIncompleta(ErroDoMapa):
    """A recusa de um pedido sem algum campo, com a lista do que falta."""

    def __init__(self, falta: list[str]) -> None:
        super().__init__("A anulação está incompleta.", "Informe o que falta e envie de novo.")
        self.falta = falta


def _registro_que_pode_ser_anulado(
    conexao: sqlite3.Connection, identificador: int, data_de_hoje: date
) -> repositorio.RegistroGravado:
    registro = repositorio.ler_registro(conexao, identificador) if 1 <= identificador <= MAIOR_ID else None
    if registro is None:
        raise validacao.registro_inexistente(identificador)
    if registro.anulado_em is not None:
        raise ErroDoMapa(
            f"O registro {identificador} já foi anulado em {data_por_extenso(registro.anulado_em)}.",
            "Se o fato ocorreu, registre de novo.",
        )
    situacao_do_plano = repositorio_do_plano.plano_do_item(conexao, "indicador", registro.indicador)
    if situacao_do_plano is None:
        raise ErroDoMapa(
            f"O registro {identificador} é de um indicador que saiu do plano e já não conta.",
            "Não é preciso anular.",
        )
    plano, ano, concluido = situacao_do_plano
    if estado(ano, data_de_hoje, concluido) == ENCERRADO:
        raise ErroDoMapa(
            f"O plano {plano}, de {ano}, foi encerrado no fim do ano, e os registros dele não mudam mais.",
            "Use listar_registros para consultá-los.",
        )
    return registro


def anular_registro(identificador: object, motivo: object) -> dict[str, Any]:
    """Marca o registro como anulado e mostra o quanto cada métrica voltou.

    Os valores saem como `Decimal`, ou nada quando a medida fica sem registro no período.
    """
    with transacao_de_escrita() as conexao:
        falta = validacao.campos_da_anulacao_que_faltam(identificador, motivo)
        if falta:
            raise AnulacaoIncompleta(falta)
        numero, texto_do_motivo = validacao.conferir_anulacao(identificador, motivo)
        data_de_hoje = hoje()
        registro = _registro_que_pode_ser_anulado(conexao, numero, data_de_hoje)
        indicador = repositorio_do_plano.ler_indicador(conexao, registro.indicador)
        antes = repositorio.registros_do_indicador(conexao, registro.indicador)
        depois = [outro for outro in antes if outro.id != numero]
        repositorio.anular(conexao, numero, data_de_hoje, texto_do_motivo)
        return {
            "id": numero,
            "metricas": [
                antes_e_depois(indicador, metrica, antes, depois)
                for metrica in indicador.metricas
                if metrica.inicio <= registro.data <= metrica.fim
            ],
        }
