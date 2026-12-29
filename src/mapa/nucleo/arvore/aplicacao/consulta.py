"""Lê o que a tela da árvore mostra, sem gravar nada.

Datas e valores saem como `date` e `Decimal`, e percentagens como texto.
"""

import sqlite3
from datetime import date
from typing import Any, cast

from mapa.nucleo.andamento.dominio import andamento
from mapa.nucleo.banco import revisao_atual, transacao_de_leitura
from mapa.nucleo.plano.aplicacao.montagem import nao_existe
from mapa.nucleo.plano.dominio import pesos, validacao
from mapa.nucleo.plano.dominio.plano import (
    EM_MONTAGEM,
    VALENDO,
    Falta,
    Indicador,
    Linha,
    Metrica,
    Objetivo,
    Plano,
    estado,
    faltas_por_item,
    indicadores_dos,
)
from mapa.nucleo.plano.infraestrutura import repositorio as repositorio_do_plano
from mapa.nucleo.registro.infraestrutura import repositorio as repositorio_do_registro
from mapa.nucleo.relogio import hoje

PlanoNaLista = tuple[int, int, bool]


def _escolhido(planos: list[PlanoNaLista], informado: int | None, data_de_hoje: date) -> PlanoNaLista | None:
    """O plano pedido; sem pedido, o que vale, o primeiro em montagem ou o encerrado mais recente."""
    if informado is not None:
        for plano in planos:
            if plano[0] == informado:
                return plano
        raise nao_existe("plano", informado)
    for procurado in (VALENDO, EM_MONTAGEM):
        for plano in planos:
            if estado(plano[1], data_de_hoje, plano[2]) == procurado:
                return plano
    return max(planos, key=lambda plano: (plano[1], plano[0]), default=None)


class _Arvore:
    def __init__(self, plano: Plano, registros: andamento.Registros | None, data_de_hoje: date) -> None:
        self.registros = registros
        self.hoje = data_de_hoje
        self.faltas: list[Falta] = faltas_por_item(plano)

    def falta(self, item: str, identificador: int) -> list[str]:
        return [mensagem for tipo, dono, mensagem in self.faltas if (tipo, dono) == (item, identificador)]

    def somas(self, indicadores: list[Indicador]) -> dict[str, str | None]:
        return andamento.dos_indicadores(indicadores, self.registros, self.hoje)

    def metrica(self, indicador: Indicador, metrica: Metrica) -> dict[str, Any]:
        return (
            {"id": metrica.id, "inicio": metrica.inicio, "fim": metrica.fim, "alvo": metrica.valor}
            | andamento.da_metrica(indicador, metrica, self.registros, self.hoje)
            | {"falta": self.falta("metrica", metrica.id)}
        )

    def indicador(self, indicador: Indicador) -> dict[str, Any]:
        return (
            {"id": indicador.id, "nome": indicador.nome, "descricao": indicador.descricao}
            | self.somas([indicador])
            | {
                "falta": self.falta("indicador", indicador.id),
                "tipo": indicador.tipo,
                "unidade": indicador.unidade,
                "direcao": indicador.direcao,
                "metricas": [self.metrica(indicador, metrica) for metrica in indicador.metricas],
            }
        )

    def objetivo(self, objetivo: Objetivo) -> dict[str, Any]:
        return (
            {"id": objetivo.id, "nome": objetivo.nome, "descricao": objetivo.descricao}
            | self.somas(indicadores_dos([objetivo]))
            | {
                "falta": self.falta("objetivo", objetivo.id),
                "indicadores": [self.indicador(indicador) for indicador in objetivo.indicadores],
                "intermediarios": [self.objetivo(etapa) for etapa in objetivo.intermediarios],
            }
        )

    def linha(self, linha: Linha) -> dict[str, Any]:
        return (
            {"id": linha.id, "nome": linha.nome, "descricao": linha.descricao}
            | self.somas(indicadores_dos(linha.objetivos))
            | {
                "falta": self.falta("linha", linha.id),
                "objetivos": [self.objetivo(objetivo) for objetivo in linha.objetivos],
            }
        )


def _plano_montado(
    conexao: sqlite3.Connection, escolhido: PlanoNaLista, data_de_hoje: date
) -> dict[str, Any]:
    identificador, ano, concluido = escolhido
    lido = pesos.dividir(cast("Plano", repositorio_do_plano.ler_plano(conexao, identificador)))
    registros = repositorio_do_registro.registros_do_plano(conexao, identificador) if concluido else None
    montada = _Arvore(lido, registros, data_de_hoje)
    return {
        "id": identificador,
        "ano": ano,
        "estado": estado(ano, data_de_hoje, concluido),
        "concluido": concluido,
        "falta": [mensagem for *_, mensagem in montada.faltas],
        "andamento": None if registros is None else andamento.ano(lido, registros, data_de_hoje),
        "linhas": [montada.linha(linha) for linha in lido.linhas],
    }


def revisao() -> dict[str, Any]:
    """O número que muda a cada escrita e a data de hoje."""
    with transacao_de_leitura() as conexao:
        return {"revisao": revisao_atual(conexao), "hoje": hoje()}


def arvore(plano: object = None) -> dict[str, Any]:
    """Os planos e a árvore de um deles. Sem o ID, o que vale, o em montagem ou o encerrado."""
    informado = None if plano is None else validacao.identificador(plano, "plano")
    with transacao_de_leitura() as conexao:
        data_de_hoje = hoje()
        planos = repositorio_do_plano.planos(conexao)
        escolhido = _escolhido(planos, informado, data_de_hoje)
        return {
            "revisao": revisao_atual(conexao),
            "hoje": data_de_hoje,
            "planos": [
                {"id": cada, "ano": ano, "estado": estado(ano, data_de_hoje, concluido)}
                for cada, ano, concluido in planos
            ],
            "plano": None if escolhido is None else _plano_montado(conexao, escolhido, data_de_hoje),
        }


def registros_do_indicador(indicador: object) -> dict[str, Any]:
    """Todos os registros do indicador, do mais recente para o mais antigo."""
    identificador = validacao.identificador(indicador, "indicador")
    with transacao_de_leitura() as conexao:
        if repositorio_do_plano.plano_do_item(conexao, "indicador", identificador) is None:
            raise nao_existe("indicador", identificador)
        return {"registros": repositorio_do_registro.registros_com_texto(conexao, identificador)}
