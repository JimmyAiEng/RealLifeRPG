"""Mostra o andamento de um plano, no ano ou num período."""

from datetime import date
from typing import Any, cast

from mapa.nucleo.andamento.dominio import andamento, validacao
from mapa.nucleo.banco import transacao_de_leitura
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.aplicacao.montagem import nao_existe
from mapa.nucleo.plano.dominio import pesos
from mapa.nucleo.plano.dominio.plano import EM_MONTAGEM, VALENDO, Plano, estado
from mapa.nucleo.plano.infraestrutura import repositorio as repositorio_do_plano
from mapa.nucleo.registro.infraestrutura import repositorio as repositorio_do_registro
from mapa.nucleo.relogio import hoje

Planos = list[tuple[int, int, bool]]


def _em_montagem(plano: int, ano: int) -> ErroDoMapa:
    return ErroDoMapa(
        f"O plano de {ano} ainda está em montagem, com o ID {plano}.",
        "Conclua o plano antes de ver o andamento.",
    )


def _plano_informado(planos: Planos, informado: int, data_de_hoje: date) -> tuple[int, int, str]:
    for identificador, ano, concluido in planos:
        if identificador != informado:
            continue
        situacao = estado(ano, data_de_hoje, concluido)
        if concluido:
            return identificador, ano, situacao
        if situacao == EM_MONTAGEM:
            raise _em_montagem(identificador, ano)
        raise ErroDoMapa(
            f"O plano {identificador}, de {ano}, foi encerrado sem ser concluído e não tem andamento.",
            "Use ver_plano para consultá-lo.",
        )
    raise nao_existe("plano", informado)


def _plano_de_hoje(planos: Planos, data_de_hoje: date) -> tuple[int, int, str]:
    for identificador, ano, concluido in planos:
        if estado(ano, data_de_hoje, concluido) == VALENDO:
            return identificador, ano, VALENDO
    for identificador, ano, concluido in planos:
        if estado(ano, data_de_hoje, concluido) == EM_MONTAGEM:
            raise _em_montagem(identificador, ano)
    encerrados = [(ano, identificador) for identificador, ano, concluido in planos if concluido]
    if encerrados:
        ano, identificador = max(encerrados)
        raise ErroDoMapa(
            "Nenhum plano está valendo.",
            f"O plano de {ano} foi encerrado: para ver o resultado dele, informe plano={identificador}.",
        )
    raise ErroDoMapa("Nenhum plano está valendo.", "Monte um plano com iniciar_plano e conclua a montagem.")


def ver_andamento(plano: object, inicio: object, fim: object) -> dict[str, Any]:
    """O andamento do ano ou, com as duas datas, de um período. Sem o ID, o do plano que vale.

    Datas saem como `date`, valores como `Decimal` e percentagens como texto.
    """
    informado = validacao.identificador_do_plano(plano)
    with transacao_de_leitura() as conexao:
        data_de_hoje = hoje()
        planos = repositorio_do_plano.planos(conexao)
        identificador, ano, situacao = (
            _plano_de_hoje(planos, data_de_hoje)
            if informado is None
            else _plano_informado(planos, informado, data_de_hoje)
        )
        datas = validacao.periodo_informado(inicio, fim, ano, data_de_hoje)
        lido = pesos.dividir(cast("Plano", repositorio_do_plano.ler_plano(conexao, identificador)))
        registros = repositorio_do_registro.registros_do_plano(conexao, identificador)
    cabecalho = {"plano": identificador, "ano": ano, "estado": situacao, "hoje": data_de_hoje}
    if datas is None:
        return cabecalho | andamento.ano(lido, registros, data_de_hoje)
    primeiro_dia, ultimo_dia = datas
    return (
        cabecalho
        | {"inicio": primeiro_dia, "fim": ultimo_dia}
        | andamento.periodo(lido, registros, primeiro_dia, ultimo_dia, data_de_hoje)
    )
