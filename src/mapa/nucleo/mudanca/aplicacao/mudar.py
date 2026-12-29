"""Cria, corrige e remove os itens do plano e define os pesos, cada comando em uma transação.

Com o plano valendo, o comando exige um motivo e entra no histórico, e toda recusa desfaz tudo.
Nos outros casos não há motivo nem histórico, e a montagem aceita ou recusa o comando.
"""

import sqlite3
from collections.abc import Callable
from typing import Any, cast

from mapa.nucleo.banco import transacao_de_escrita
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.mudanca.dominio import mudanca as regras
from mapa.nucleo.mudanca.infraestrutura import repositorio
from mapa.nucleo.plano.aplicacao import montagem
from mapa.nucleo.plano.dominio import validacao
from mapa.nucleo.plano.dominio.plano import VALENDO, Indicador, Metrica, Plano, estado
from mapa.nucleo.plano.infraestrutura import repositorio as repositorio_do_plano
from mapa.nucleo.registro.dominio.progresso import Registro, calcular, texto_do_progresso
from mapa.nucleo.registro.infraestrutura import repositorio as repositorio_do_registro
from mapa.nucleo.relogio import hoje


def _valendo(
    conexao: sqlite3.Connection, tipo: object, informado: object, aceitos: tuple[str, ...]
) -> tuple[int, str, int] | None:
    """O plano, o tipo e o ID do item, se ele existe num plano que está valendo."""
    try:
        item = validacao.tipo_de_item(tipo, aceitos)
        identificador = validacao.identificador(informado, item)
    except ErroDoMapa:
        return None
    encontrado = repositorio_do_plano.plano_do_item(conexao, item, identificador)
    if encontrado is None:
        return None
    plano, ano, concluido = encontrado
    return (plano, item, identificador) if estado(ano, hoje(), concluido) == VALENDO else None


def _ler(conexao: sqlite3.Connection, plano: int) -> Plano:
    return cast("Plano", repositorio_do_plano.ler_plano(conexao, plano))


def _criar(
    tipo: str, acima: str, id_acima: object, informado: object, criar: Callable[[sqlite3.Connection], int]
) -> int:
    with transacao_de_escrita() as conexao:
        valendo = _valendo(conexao, acima, id_acima, validacao.ITENS_REMOVIVEIS)
        if valendo is None:
            return criar(conexao)
        plano = valendo[0]
        motivo = regras.motivo(informado, plano)
        criado = criar(conexao)
        item, indicadores = regras.achar(_ler(conexao, plano), tipo, criado)
        rotulo = regras.rotulo(tipo, item, indicadores)
        depois = regras.campos(tipo, item)
        nova = regras.Mudanca(hoje(), f"definir_{tipo}", rotulo, None, depois, motivo)
        repositorio.gravar(conexao, plano, nova)
        return criado


def definir_linha(plano: object, nome: object, descricao: object, motivo: object = None) -> int:
    """Cria uma linha no plano."""
    return _criar(
        "linha",
        "plano",
        plano,
        motivo,
        lambda conexao: montagem.definir_linha(conexao, plano, nome, descricao),
    )


def definir_objetivo(
    linha: object, nome: object, descricao: object, motivo: object = None, leva_a: object = None
) -> int:
    """Cria um objetivo na linha ou, com `leva_a`, um intermediário que leva a outro objetivo."""
    acima, id_acima = ("linha", linha) if leva_a is None else ("objetivo", leva_a)
    return _criar(
        "objetivo",
        acima,
        id_acima,
        motivo,
        lambda conexao: montagem.definir_objetivo(conexao, linha, leva_a, nome, descricao),
    )


def definir_indicador(  # noqa: PLR0913, PLR0917
    objetivo: object,
    nome: object,
    descricao: object,
    tipo: object,
    unidade: object,
    direcao: object,
    motivo: object = None,
) -> int:
    """Cria um indicador no objetivo."""
    return _criar(
        "indicador",
        "objetivo",
        objetivo,
        motivo,
        lambda conexao: montagem.definir_indicador(
            conexao, objetivo, nome, descricao, tipo, unidade, direcao
        ),
    )


def definir_metrica(
    indicador: object, inicio: object, fim: object, valor: object, motivo: object = None
) -> int:
    """Cria a meta de um período no indicador."""
    return _criar(
        "metrica",
        "indicador",
        indicador,
        motivo,
        lambda conexao: montagem.definir_metrica(conexao, indicador, inicio, fim, valor),
    )


def definir_pesos(plano: object, informados: object, motivo: object = None) -> dict[str, Any]:
    """Grava de uma vez o peso de todas as linhas do plano."""
    with transacao_de_escrita() as conexao:
        valendo = _valendo(conexao, "plano", plano, validacao.ITENS_REMOVIVEIS)
        if valendo is None:
            return {"id": montagem.definir_pesos(conexao, plano, informados)}
        identificador = valendo[0]
        motivo_aceito = regras.motivo(motivo, identificador)
        anterior = _ler(conexao, identificador)
        regras.exigir_linhas_com_metrica(anterior)
        montagem.definir_pesos(conexao, plano, informados)
        antes, depois = regras.o_que_mudou(
            regras.pesos(anterior), regras.pesos(_ler(conexao, identificador)), "nos pesos das linhas"
        )
        nova = regras.Mudanca(hoje(), "definir_pesos", "pesos das linhas", antes, depois, motivo_aceito)
        repositorio.gravar(conexao, identificador, nova)
        return {"id": identificador, "antes": antes, "depois": depois}


def _com_progresso(
    campos: regras.Campos, registros: list[Registro], indicador: Indicador, metrica: Metrica
) -> regras.Campos:
    calculado = calcular(registros, metrica, indicador.tipo, indicador.direcao)
    return campos | {"progresso": texto_do_progresso(calculado.progresso)}


def corrigir_item(
    tipo: object, identificador: object, informados: dict[str, object], motivo: object = None
) -> dict[str, Any]:
    """Muda os campos informados de um item. Na métrica valendo, mostra também o progresso."""
    with transacao_de_escrita() as conexao:
        valendo = _valendo(conexao, tipo, identificador, validacao.ITENS_CORRIGIVEIS)
        if valendo is None:
            return {"id": montagem.corrigir_item(conexao, tipo, identificador, informados)}
        plano, item_corrigido, id_do_item = valendo
        motivo_aceito = regras.motivo(motivo, plano)
        anterior, indicadores = regras.achar(_ler(conexao, plano), item_corrigido, id_do_item)
        montagem.corrigir_item(conexao, tipo, identificador, informados)
        posterior, _ = regras.achar(_ler(conexao, plano), item_corrigido, id_do_item)
        antes, depois = regras.o_que_mudou(
            regras.campos(item_corrigido, anterior),
            regras.campos(item_corrigido, posterior),
            f"{regras.ONDE[item_corrigido]} {id_do_item}",
        )
        rotulo = regras.rotulo(item_corrigido, anterior, indicadores)
        nova = regras.Mudanca(hoje(), "corrigir_item", rotulo, antes, depois, motivo_aceito)
        repositorio.gravar(conexao, plano, nova)
        if isinstance(anterior, Metrica):
            registros = repositorio_do_registro.registros_do_indicador(conexao, indicadores[0].id)
            antes = _com_progresso(antes, registros, indicadores[0], anterior)
            depois = _com_progresso(depois, registros, indicadores[0], cast("Metrica", posterior))
        return {"id": id_do_item, "antes": antes, "depois": depois}


def remover_item(tipo: object, identificador: object, motivo: object = None) -> dict[str, Any]:
    """Remove o item e o que está abaixo dele. Com o plano valendo, os registros ficam e são contados."""
    with transacao_de_escrita() as conexao:
        valendo = _valendo(conexao, tipo, identificador, validacao.ITENS_REMOVIVEIS)
        if valendo is None:
            return {"removidos": montagem.remover_item(conexao, tipo, identificador)}
        plano, item_removido, id_do_item = valendo
        motivo_aceito = regras.motivo(motivo, plano)
        anterior = _ler(conexao, plano)
        regras.exigir_removivel(anterior, item_removido)
        item, indicadores = regras.achar(anterior, item_removido, id_do_item)
        removidos = montagem.remover_item(conexao, tipo, identificador)
        registros = (
            0
            if isinstance(item, Metrica)
            else sum(
                len(repositorio_do_registro.registros_do_indicador(conexao, indicador.id))
                for indicador in indicadores
            )
        )
        rotulo = regras.rotulo(item_removido, item, indicadores)
        antes = regras.campos(item_removido, item)
        nova = regras.Mudanca(hoje(), "remover_item", rotulo, antes, None, motivo_aceito)
        repositorio.gravar(conexao, plano, nova)
        return {
            "removidos": {nivel: quantos for nivel, quantos in removidos.items() if quantos},
            "registros": registros,
        }
