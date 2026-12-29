"""Grava o que a pessoa fez e mostra o quanto cada métrica andou."""

import sqlite3
from datetime import date
from typing import Any, cast

from mapa.nucleo.banco import transacao_de_escrita
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.plano import EM_MONTAGEM, ENCERRADO, Indicador, Metrica, Plano, estado
from mapa.nucleo.plano.dominio.validacao import CONTAGEM, MAIOR_ID, data_por_extenso
from mapa.nucleo.plano.infraestrutura import repositorio as repositorio_do_plano
from mapa.nucleo.registro.dominio import validacao
from mapa.nucleo.registro.dominio.progresso import Registro, calcular, texto_do_progresso
from mapa.nucleo.registro.infraestrutura import repositorio
from mapa.nucleo.relogio import agora, hoje


class RegistroIncompleto(ErroDoMapa):
    """A recusa de um envio sem algum campo, com a lista do que falta."""

    def __init__(self, falta: list[str]) -> None:
        super().__init__("O registro está incompleto.", "Informe o que falta e envie de novo.")
        self.falta = falta


def plano_em_montagem(plano: int, ano: int) -> ErroDoMapa:
    """A recusa de usar um plano que ainda não foi concluído."""
    return ErroDoMapa(
        f"O plano de {ano} ainda está em montagem, com o ID {plano}.",
        "Conclua o plano antes de registrar.",
    )


def _indicador_do_plano_que_vale(
    conexao: sqlite3.Connection, identificador: int, data_de_hoje: date
) -> Indicador:
    situacao_do_plano = (
        repositorio_do_plano.plano_do_item(conexao, "indicador", identificador)
        if 1 <= identificador <= MAIOR_ID
        else None
    )
    if situacao_do_plano is None:
        raise validacao.indicador_inexistente(identificador)
    plano, ano, concluido = situacao_do_plano
    situacao = estado(ano, data_de_hoje, concluido)
    if situacao == EM_MONTAGEM:
        raise plano_em_montagem(plano, ano)
    if situacao == ENCERRADO:
        raise ErroDoMapa(
            f"O plano {plano}, de {ano}, foi encerrado no fim do ano e não recebe mais registros.",
            "Use ver_plano para consultá-lo.",
        )
    lido = cast("Plano", repositorio_do_plano.ler_plano(conexao, plano))
    return next(
        indicador
        for linha in lido.linhas
        for objetivo in linha.objetivos
        for indicador in objetivo.indicadores
        if indicador.id == identificador
    )


def _exigir_metrica_na_data(indicador: Indicador, data: date) -> None:
    if indicador.tipo == CONTAGEM:
        conta = any(metrica.inicio <= data <= metrica.fim for metrica in indicador.metricas)
        quando = f"em {data_por_extenso(data)}"
    else:
        conta = any(metrica.fim >= data for metrica in indicador.metricas)
        quando = f"em {data_por_extenso(data)} nem depois"
    if not conta:
        raise ErroDoMapa(
            f"O indicador {indicador.id}, {indicador.nome}, não tem métrica {quando}, "
            "e o registro não contaria.",
            "Confira a data ou escolha outro indicador.",
        )


def _antes_e_depois(
    indicador: Indicador, metrica: Metrica, antes: list[Registro], novo: Registro
) -> dict[str, Any]:
    anterior = calcular(antes, metrica, indicador.tipo, indicador.direcao)
    posterior = calcular([*antes, novo], metrica, indicador.tipo, indicador.direcao)
    return {
        "id": metrica.id,
        "antes": anterior.atual,
        "depois": posterior.atual,
        "alvo": metrica.valor,
        "progresso": texto_do_progresso(posterior.progresso),
    }


def registrar_valor(indicador: object, data: object, valor: object, texto: object) -> dict[str, Any]:
    """Grava o fato, se ele conta no plano que vale e ainda não foi gravado.

    Os valores saem como `Decimal`, ou nada quando a medida ainda não tem registro no período.
    """
    with transacao_de_escrita() as conexao:
        falta = validacao.campos_que_faltam(indicador, data, valor, texto)
        if falta:
            raise RegistroIncompleto(falta)
        data_de_hoje = hoje()
        envio = validacao.conferir_formato(indicador, data, valor, texto, data_de_hoje)
        lido = _indicador_do_plano_que_vale(conexao, envio.indicador, data_de_hoje)
        validacao.valor_do_tipo(envio.valor, lido.tipo)
        validacao.recusar_data_futura(envio.data, data_de_hoje)
        _exigir_metrica_na_data(lido, envio.data)
        repetido = repositorio.registro_identico(conexao, envio)
        if repetido is not None:
            raise ErroDoMapa(
                f"Esse registro já existe, com o ID {repetido}.", "Se for outro fato, mude o texto."
            )
        antes = repositorio.registros_do_indicador(conexao, envio.indicador)
        novo = Registro(repositorio.inserir(conexao, envio, agora()), envio.data, envio.valor)
        return {
            "id": novo.id,
            "metricas": [
                _antes_e_depois(lido, metrica, antes, novo)
                for metrica in lido.metricas
                if metrica.inicio <= envio.data <= metrica.fim
            ],
        }
