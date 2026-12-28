"""Todo o SQL do plano."""

import sqlite3
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import cast

from mapa.nucleo.plano.dominio.plano import Indicador, Linha, Metrica, Objetivo, Plano

NOMES_POR_ITEM_ACIMA = {
    "linha": "SELECT id, nome FROM linha WHERE plano = ?",
    "objetivo": "SELECT id, nome FROM objetivo WHERE linha = ?",
    "indicador": "SELECT id, nome FROM indicador WHERE objetivo = ?",
}
EXISTENCIA = {
    "plano": "SELECT 1 FROM plano WHERE id = ?",
    "linha": "SELECT 1 FROM linha WHERE id = ?",
    "objetivo": "SELECT 1 FROM objetivo WHERE id = ?",
}


def _inserir(conexao: sqlite3.Connection, comando: str, *campos: object) -> int:
    return cast("int", conexao.execute(comando, campos).lastrowid)


def existe(conexao: sqlite3.Connection, item: str, identificador: int) -> bool:
    """Se há um plano, uma linha ou um objetivo com o ID."""
    return conexao.execute(EXISTENCIA[item], (identificador,)).fetchone() is not None


def nomes_abaixo_de(conexao: sqlite3.Connection, item: str, id_do_item_acima: int) -> list[tuple[int, str]]:
    """Os IDs e nomes das linhas, dos objetivos ou dos indicadores de um mesmo lugar."""
    return conexao.execute(NOMES_POR_ITEM_ACIMA[item], (id_do_item_acima,)).fetchall()


def planos(conexao: sqlite3.Connection) -> list[tuple[int, int]]:
    """O ID e o ano de cada plano."""
    return conexao.execute("SELECT id, ano FROM plano ORDER BY id").fetchall()


def indicador_e_ano(conexao: sqlite3.Connection, identificador: int) -> tuple[str, int] | None:
    """O tipo do indicador e o ano do plano em que ele está."""
    encontrado = conexao.execute(
        "SELECT indicador.tipo, plano.ano FROM indicador "
        "JOIN objetivo ON objetivo.id = indicador.objetivo "
        "JOIN linha ON linha.id = objetivo.linha "
        "JOIN plano ON plano.id = linha.plano "
        "WHERE indicador.id = ?",
        (identificador,),
    ).fetchone()
    return None if encontrado is None else (encontrado[0], encontrado[1])


def metrica_do_periodo(conexao: sqlite3.Connection, indicador: int, inicio: date, fim: date) -> int | None:
    """O ID da métrica do indicador com exatamente este período."""
    encontrada = conexao.execute(
        "SELECT id FROM metrica WHERE indicador = ? AND inicio = ? AND fim = ?",
        (indicador, inicio.isoformat(), fim.isoformat()),
    ).fetchone()
    return None if encontrada is None else int(encontrada[0])


def inserir_plano(conexao: sqlite3.Connection, ano: int) -> int:
    """Grava um plano sem itens."""
    return _inserir(conexao, "INSERT INTO plano (ano) VALUES (?)", ano)


def inserir_linha(conexao: sqlite3.Connection, plano: int, nome: str, descricao: str) -> int:
    """Grava uma linha no plano."""
    comando = "INSERT INTO linha (plano, nome, descricao) VALUES (?, ?, ?)"
    return _inserir(conexao, comando, plano, nome, descricao)


def inserir_objetivo(conexao: sqlite3.Connection, linha: int, nome: str, descricao: str) -> int:
    """Grava um objetivo na linha."""
    comando = "INSERT INTO objetivo (linha, nome, descricao) VALUES (?, ?, ?)"
    return _inserir(conexao, comando, linha, nome, descricao)


def inserir_indicador(  # noqa: PLR0913, PLR0917
    conexao: sqlite3.Connection,
    objetivo: int,
    nome: str,
    descricao: str,
    tipo: str,
    unidade: str | None,
    direcao: str | None,
) -> int:
    """Grava um indicador no objetivo."""
    comando = (
        "INSERT INTO indicador (objetivo, nome, descricao, tipo, unidade, direcao) VALUES (?, ?, ?, ?, ?, ?)"
    )
    return _inserir(conexao, comando, objetivo, nome, descricao, tipo, unidade, direcao)


def inserir_metrica(
    conexao: sqlite3.Connection, indicador: int, inicio: date, fim: date, valor: Decimal
) -> int:
    """Grava uma métrica no indicador."""
    comando = "INSERT INTO metrica (indicador, inicio, fim, valor) VALUES (?, ?, ?, ?)"
    return _inserir(conexao, comando, indicador, inicio.isoformat(), fim.isoformat(), format(valor, "f"))


def ler_plano(conexao: sqlite3.Connection, identificador: int) -> Plano | None:
    """O plano com todos os itens, na ordem em que foram criados."""
    plano = conexao.execute("SELECT ano FROM plano WHERE id = ?", (identificador,)).fetchone()
    if plano is None:
        return None
    metricas: defaultdict[int, list[Metrica]] = defaultdict(list)
    for indicador, id_da_metrica, inicio, fim, valor in conexao.execute(
        "SELECT metrica.indicador, metrica.id, metrica.inicio, metrica.fim, metrica.valor FROM metrica "
        "JOIN indicador ON indicador.id = metrica.indicador "
        "JOIN objetivo ON objetivo.id = indicador.objetivo "
        "JOIN linha ON linha.id = objetivo.linha "
        "WHERE linha.plano = ? ORDER BY metrica.id",
        (identificador,),
    ):
        metrica = Metrica(id_da_metrica, date.fromisoformat(inicio), date.fromisoformat(fim), Decimal(valor))
        metricas[indicador].append(metrica)
    indicadores: defaultdict[int, list[Indicador]] = defaultdict(list)
    for objetivo, id_do_indicador, nome, descricao, tipo, unidade, direcao in conexao.execute(
        "SELECT indicador.objetivo, indicador.id, indicador.nome, indicador.descricao, indicador.tipo, "
        "indicador.unidade, indicador.direcao FROM indicador "
        "JOIN objetivo ON objetivo.id = indicador.objetivo "
        "JOIN linha ON linha.id = objetivo.linha "
        "WHERE linha.plano = ? ORDER BY indicador.id",
        (identificador,),
    ):
        indicadores[objetivo].append(
            Indicador(id_do_indicador, nome, descricao, tipo, unidade, direcao, metricas[id_do_indicador])
        )
    objetivos: defaultdict[int, list[Objetivo]] = defaultdict(list)
    for linha, id_do_objetivo, nome, descricao in conexao.execute(
        "SELECT objetivo.linha, objetivo.id, objetivo.nome, objetivo.descricao FROM objetivo "
        "JOIN linha ON linha.id = objetivo.linha WHERE linha.plano = ? ORDER BY objetivo.id",
        (identificador,),
    ):
        objetivos[linha].append(Objetivo(id_do_objetivo, nome, descricao, indicadores[id_do_objetivo]))
    linhas = [
        Linha(id_da_linha, nome, descricao, objetivos[id_da_linha])
        for id_da_linha, nome, descricao in conexao.execute(
            "SELECT id, nome, descricao FROM linha WHERE plano = ? ORDER BY id", (identificador,)
        )
    ]
    return Plano(identificador, plano[0], linhas)
