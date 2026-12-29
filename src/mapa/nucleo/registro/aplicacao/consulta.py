"""Lista os indicadores do plano que está valendo e os registros de um indicador."""

import sqlite3
from datetime import date
from typing import Any, cast

from mapa.nucleo.banco import transacao_de_leitura
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.plano import (
    EM_MONTAGEM,
    VALENDO,
    Indicador,
    Plano,
    com_intermediarios,
    estado,
)
from mapa.nucleo.plano.dominio.validacao import MAIOR_ID
from mapa.nucleo.plano.infraestrutura import repositorio as repositorio_do_plano
from mapa.nucleo.registro.aplicacao.registrar import plano_em_montagem
from mapa.nucleo.registro.dominio import validacao
from mapa.nucleo.registro.dominio.progresso import calcular, texto_do_progresso
from mapa.nucleo.registro.infraestrutura import repositorio
from mapa.nucleo.relogio import hoje


def _plano_que_vale(conexao: sqlite3.Connection, data_de_hoje: date) -> Plano:
    planos = [
        (identificador, ano, estado(ano, data_de_hoje, concluido))
        for identificador, ano, concluido in repositorio_do_plano.planos(conexao)
    ]
    for identificador, _, situacao in planos:
        if situacao == VALENDO:
            return cast("Plano", repositorio_do_plano.ler_plano(conexao, identificador))
    for identificador, ano, situacao in planos:
        if situacao == EM_MONTAGEM:
            raise plano_em_montagem(identificador, ano)
    raise ErroDoMapa(
        "Nenhum plano está valendo.",
        "Monte um plano com iniciar_plano e conclua a montagem antes de registrar.",
    )


def _andamento(conexao: sqlite3.Connection, indicador: Indicador, data_de_hoje: date) -> list[dict[str, Any]]:
    registros = repositorio.registros_do_indicador(conexao, indicador.id)
    andamento = []
    for metrica in indicador.metricas:
        if metrica.inicio <= data_de_hoje <= metrica.fim:
            calculado = calcular(registros, metrica, indicador.tipo, indicador.direcao)
            andamento.append(
                {
                    "id": metrica.id,
                    "inicio": metrica.inicio,
                    "fim": metrica.fim,
                    "atual": calculado.atual,
                    "alvo": metrica.valor,
                    "progresso": texto_do_progresso(calculado.progresso),
                }
            )
    return andamento


def listar_registros(indicador: object) -> dict[str, Any]:
    """Os registros que contam e os anulados de um indicador, de qualquer plano.

    Datas e valores saem como `date` e `Decimal`.
    """
    identificador = validacao.identificador_a_listar(indicador)
    with transacao_de_leitura() as conexao:
        if not (
            1 <= identificador <= MAIOR_ID
            and repositorio_do_plano.plano_do_item(conexao, "indicador", identificador)
        ):
            raise validacao.indicador_inexistente(identificador)
        return {
            "indicador": identificador,
            "nome": repositorio_do_plano.ler_indicador(conexao, identificador).nome,
            "registros": repositorio.registros_com_texto(conexao, identificador),
            "anulados": repositorio.anulados_com_texto(conexao, identificador),
        }


def listar_indicadores() -> dict[str, Any]:
    """Os indicadores do plano que vale, com o andamento das métricas de hoje.

    Datas e valores saem como `date` e `Decimal`.
    """
    with transacao_de_leitura() as conexao:
        data_de_hoje = hoje()
        plano = _plano_que_vale(conexao, data_de_hoje)
        ultimos = repositorio.ultimos_registros(conexao)
        indicadores = [
            {"id": indicador.id, "nome": indicador.nome, "descricao": indicador.descricao}
            | {"linha": linha.nome, "objetivo": objetivo.nome, "tipo": indicador.tipo}
            | ({} if indicador.unidade is None else {"unidade": indicador.unidade})
            | ({} if indicador.direcao is None else {"direcao": indicador.direcao})
            | {"ultimo_registro": ultimos.get(indicador.id)}
            | {"metricas": _andamento(conexao, indicador, data_de_hoje)}
            for linha in plano.linhas
            for objetivo in com_intermediarios(linha.objetivos)
            for indicador in objetivo.indicadores
        ]
    return {
        "plano": plano.id,
        "ano": plano.ano,
        "hoje": data_de_hoje,
        "indicadores": sorted(indicadores, key=lambda indicador: cast("int", indicador["id"])),
    }
