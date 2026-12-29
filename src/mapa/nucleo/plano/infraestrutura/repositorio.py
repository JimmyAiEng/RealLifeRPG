"""Todo o SQL do plano."""

import sqlite3
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import cast

from mapa.nucleo.plano.dominio.plano import Indicador, Linha, Metrica, Objetivo, Plano

NOMES_POR_ITEM_ACIMA = {
    "linha": "SELECT id, nome FROM linha WHERE plano = ? AND removido_em IS NULL",
    "objetivo": "SELECT id, nome FROM objetivo WHERE linha = ? AND removido_em IS NULL",
    "indicador": "SELECT id, nome FROM indicador WHERE objetivo = ? AND removido_em IS NULL",
}
PLANO_DO_ITEM = {
    "plano": "SELECT plano.id, plano.ano, plano.concluido_em IS NOT NULL FROM plano WHERE plano.id = ?",
    "linha": "SELECT plano.id, plano.ano, plano.concluido_em IS NOT NULL FROM linha "
    "JOIN plano ON plano.id = linha.plano WHERE linha.id = ? AND linha.removido_em IS NULL",
    "objetivo": "SELECT plano.id, plano.ano, plano.concluido_em IS NOT NULL FROM objetivo "
    "JOIN linha ON linha.id = objetivo.linha "
    "JOIN plano ON plano.id = linha.plano WHERE objetivo.id = ? AND objetivo.removido_em IS NULL",
    "indicador": "SELECT plano.id, plano.ano, plano.concluido_em IS NOT NULL FROM indicador "
    "JOIN objetivo ON objetivo.id = indicador.objetivo "
    "JOIN linha ON linha.id = objetivo.linha "
    "JOIN plano ON plano.id = linha.plano WHERE indicador.id = ? AND indicador.removido_em IS NULL",
    "metrica": "SELECT plano.id, plano.ano, plano.concluido_em IS NOT NULL FROM metrica "
    "JOIN indicador ON indicador.id = metrica.indicador "
    "JOIN objetivo ON objetivo.id = indicador.objetivo "
    "JOIN linha ON linha.id = objetivo.linha "
    "JOIN plano ON plano.id = linha.plano WHERE metrica.id = ? AND metrica.removido_em IS NULL",
}
ITEM_ACIMA = {
    "linha": "SELECT plano FROM linha WHERE id = ?",
    "objetivo": "SELECT linha FROM objetivo WHERE id = ?",
    "indicador": "SELECT objetivo FROM indicador WHERE id = ?",
}
ATUALIZACAO = {
    "linha": "UPDATE linha SET nome = COALESCE(:nome, nome), "
    "descricao = COALESCE(:descricao, descricao) WHERE id = :id",
    "objetivo": "UPDATE objetivo SET nome = COALESCE(:nome, nome), "
    "descricao = COALESCE(:descricao, descricao) WHERE id = :id",
    "indicador": "UPDATE indicador SET nome = COALESCE(:nome, nome), "
    "descricao = COALESCE(:descricao, descricao), unidade = COALESCE(:unidade, unidade), "
    "direcao = COALESCE(:direcao, direcao) WHERE id = :id",
}
REMOCAO = {
    "plano": "DELETE FROM plano WHERE id = ?",
    "linha": "DELETE FROM linha WHERE id = ?",
    "objetivo": "DELETE FROM objetivo WHERE id = ?",
    "indicador": "DELETE FROM indicador WHERE id = ?",
    "metrica": "DELETE FROM metrica WHERE id = ?",
}
MARCACAO = {
    "linha": "UPDATE linha SET removido_em = ? WHERE id = ?",
    "objetivo": "UPDATE objetivo SET removido_em = ? WHERE id = ?",
    "indicador": "UPDATE indicador SET removido_em = ? WHERE id = ?",
    "metrica": "UPDATE metrica SET removido_em = ? WHERE id = ?",
}
MARCACAO_DO_QUE_ESTA_ABAIXO = (
    "UPDATE objetivo SET removido_em = ? WHERE removido_em IS NULL "
    "AND linha IN (SELECT id FROM linha WHERE removido_em IS NOT NULL)",
    "WITH RECURSIVE fora (id) AS (SELECT id FROM objetivo WHERE removido_em IS NOT NULL "
    "UNION SELECT objetivo.id FROM objetivo JOIN fora ON objetivo.leva_a = fora.id) "
    "UPDATE objetivo SET removido_em = ? WHERE removido_em IS NULL AND id IN (SELECT id FROM fora)",
    "UPDATE indicador SET removido_em = ? WHERE removido_em IS NULL "
    "AND objetivo IN (SELECT id FROM objetivo WHERE removido_em IS NOT NULL)",
    "UPDATE metrica SET removido_em = ? WHERE removido_em IS NULL "
    "AND indicador IN (SELECT id FROM indicador WHERE removido_em IS NOT NULL)",
)


def _inserir(conexao: sqlite3.Connection, comando: str, *campos: object) -> int:
    return cast("int", conexao.execute(comando, campos).lastrowid)


def plano_do_item(conexao: sqlite3.Connection, item: str, identificador: int) -> tuple[int, int, bool] | None:
    """O ID e o ano do plano do item e se ele foi concluído, ou nada se o item não existe."""
    encontrado = conexao.execute(PLANO_DO_ITEM[item], (identificador,)).fetchone()
    return None if encontrado is None else (encontrado[0], encontrado[1], bool(encontrado[2]))


def nomes_abaixo_de(conexao: sqlite3.Connection, item: str, id_do_item_acima: int) -> list[tuple[int, str]]:
    """Os IDs e nomes das linhas, dos objetivos ou dos indicadores de um mesmo lugar."""
    return conexao.execute(NOMES_POR_ITEM_ACIMA[item], (id_do_item_acima,)).fetchall()


def planos(conexao: sqlite3.Connection) -> list[tuple[int, int, bool]]:
    """O ID e o ano de cada plano, e se ele foi concluído."""
    consulta = "SELECT id, ano, concluido_em IS NOT NULL FROM plano ORDER BY id"
    return [
        (identificador, ano, bool(concluido)) for identificador, ano, concluido in conexao.execute(consulta)
    ]


def concluir(conexao: sqlite3.Connection, plano: int, data: date) -> None:
    """Grava o dia em que o plano foi concluído."""
    conexao.execute("UPDATE plano SET concluido_em = ? WHERE id = ?", (data.isoformat(), plano))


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
        "SELECT id FROM metrica WHERE indicador = ? AND inicio = ? AND fim = ? AND removido_em IS NULL",
        (indicador, inicio.isoformat(), fim.isoformat()),
    ).fetchone()
    return None if encontrada is None else int(encontrada[0])


def item_acima(conexao: sqlite3.Connection, item: str, identificador: int) -> int:
    """O ID do item em que está uma linha, um objetivo ou um indicador que existe."""
    return int(conexao.execute(ITEM_ACIMA[item], (identificador,)).fetchone()[0])


def metrica_gravada(conexao: sqlite3.Connection, identificador: int) -> tuple[int, str, str]:
    """O indicador, o início e o fim de uma métrica que existe."""
    indicador, inicio, fim = conexao.execute(
        "SELECT indicador, inicio, fim FROM metrica WHERE id = ?", (identificador,)
    ).fetchone()
    return indicador, inicio, fim


def atualizar(
    conexao: sqlite3.Connection, item: str, identificador: int, campos: dict[str, str | None]
) -> None:
    """Grava os campos de uma linha, um objetivo ou um indicador. Campo nulo fica como estava."""
    conexao.execute(ATUALIZACAO[item], campos | {"id": identificador})


def atualizar_metrica(
    conexao: sqlite3.Connection, identificador: int, inicio: date, fim: date, valor: Decimal | None
) -> None:
    """Grava o período e o valor de uma métrica. Valor nulo fica como estava."""
    conexao.execute(
        "UPDATE metrica SET inicio = ?, fim = ?, valor = COALESCE(?, valor) WHERE id = ?",
        (inicio.isoformat(), fim.isoformat(), None if valor is None else format(valor, "f"), identificador),
    )


def gravar_pesos(conexao: sqlite3.Connection, pesos: dict[int, Decimal]) -> None:
    """Grava o peso de cada linha."""
    conexao.executemany(
        "UPDATE linha SET peso = ? WHERE id = ?",
        [(format(peso, "f"), linha) for linha, peso in pesos.items()],
    )


def _quantidades(conexao: sqlite3.Connection) -> dict[str, int]:
    cursor = conexao.execute(
        "SELECT (SELECT count(*) FROM plano) AS planos, "
        "(SELECT count(*) FROM linha WHERE removido_em IS NULL) AS linhas, "
        "(SELECT count(*) FROM objetivo WHERE removido_em IS NULL) AS objetivos, "
        "(SELECT count(*) FROM indicador WHERE removido_em IS NULL) AS indicadores, "
        "(SELECT count(*) FROM metrica WHERE removido_em IS NULL) AS metricas"
    )
    return dict(zip((coluna[0] for coluna in cursor.description), cursor.fetchone(), strict=True))


def remover(
    conexao: sqlite3.Connection, item: str, identificador: int, removido_em: date | None = None
) -> dict[str, int]:
    """Tira o item e o que está abaixo dele, e conta o que saiu de cada nível.

    Sem data, apaga. Com data, só marca como removido, e os registros ficam. O plano só se apaga.
    """
    antes = _quantidades(conexao)
    if removido_em is None:
        conexao.execute(REMOCAO[item], (identificador,))
    else:
        data = removido_em.isoformat()
        conexao.execute(MARCACAO[item], (data, identificador))
        for marcacao in MARCACAO_DO_QUE_ESTA_ABAIXO:
            conexao.execute(marcacao, (data,))
    depois = _quantidades(conexao)
    return {nivel: antes[nivel] - depois[nivel] for nivel in antes}


def inserir_plano(conexao: sqlite3.Connection, ano: int) -> int:
    """Grava um plano sem itens."""
    return _inserir(conexao, "INSERT INTO plano (ano) VALUES (?)", ano)


def inserir_linha(conexao: sqlite3.Connection, plano: int, nome: str, descricao: str) -> int:
    """Grava uma linha no plano."""
    comando = "INSERT INTO linha (plano, nome, descricao) VALUES (?, ?, ?)"
    return _inserir(conexao, comando, plano, nome, descricao)


def inserir_objetivo(
    conexao: sqlite3.Connection, linha: int, leva_a: int | None, nome: str, descricao: str
) -> int:
    """Grava um objetivo na linha. O intermediário guarda também o objetivo a que ele leva."""
    comando = "INSERT INTO objetivo (linha, leva_a, nome, descricao) VALUES (?, ?, ?, ?)"
    return _inserir(conexao, comando, linha, leva_a, nome, descricao)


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


def _metrica(identificador: int, inicio: str, fim: str, valor: str) -> Metrica:
    return Metrica(identificador, date.fromisoformat(inicio), date.fromisoformat(fim), Decimal(valor))


def ler_indicador(conexao: sqlite3.Connection, identificador: int) -> Indicador:
    """Um indicador que existe, com as métricas na ordem em que foram criadas."""
    nome, descricao, tipo, unidade, direcao = conexao.execute(
        "SELECT nome, descricao, tipo, unidade, direcao FROM indicador WHERE id = ?", (identificador,)
    ).fetchone()
    metricas = [
        _metrica(*encontrada)
        for encontrada in conexao.execute(
            "SELECT id, inicio, fim, valor FROM metrica "
            "WHERE indicador = ? AND removido_em IS NULL ORDER BY id",
            (identificador,),
        )
    ]
    return Indicador(identificador, nome, descricao, tipo, unidade, direcao, metricas)


def ler_plano(conexao: sqlite3.Connection, identificador: int) -> Plano | None:
    """O plano com todos os itens, na ordem em que foram criados."""
    plano = conexao.execute("SELECT ano FROM plano WHERE id = ?", (identificador,)).fetchone()
    if plano is None:
        return None
    metricas: defaultdict[int, list[Metrica]] = defaultdict(list)
    for indicador, *encontrada in conexao.execute(
        "SELECT metrica.indicador, metrica.id, metrica.inicio, metrica.fim, metrica.valor FROM metrica "
        "JOIN indicador ON indicador.id = metrica.indicador "
        "JOIN objetivo ON objetivo.id = indicador.objetivo "
        "JOIN linha ON linha.id = objetivo.linha "
        "WHERE linha.plano = ? AND metrica.removido_em IS NULL ORDER BY metrica.id",
        (identificador,),
    ):
        metricas[indicador].append(_metrica(*encontrada))
    indicadores: defaultdict[int, list[Indicador]] = defaultdict(list)
    for objetivo, id_do_indicador, nome, descricao, tipo, unidade, direcao in conexao.execute(
        "SELECT indicador.objetivo, indicador.id, indicador.nome, indicador.descricao, indicador.tipo, "
        "indicador.unidade, indicador.direcao FROM indicador "
        "JOIN objetivo ON objetivo.id = indicador.objetivo "
        "JOIN linha ON linha.id = objetivo.linha "
        "WHERE linha.plano = ? AND indicador.removido_em IS NULL ORDER BY indicador.id",
        (identificador,),
    ):
        indicadores[objetivo].append(
            Indicador(id_do_indicador, nome, descricao, tipo, unidade, direcao, metricas[id_do_indicador])
        )
    finais: defaultdict[int, list[Objetivo]] = defaultdict(list)
    intermediarios: defaultdict[int, list[Objetivo]] = defaultdict(list)
    for linha, leva_a, id_do_objetivo, nome, descricao in conexao.execute(
        "SELECT objetivo.linha, objetivo.leva_a, objetivo.id, objetivo.nome, objetivo.descricao "
        "FROM objetivo "
        "JOIN linha ON linha.id = objetivo.linha "
        "WHERE linha.plano = ? AND objetivo.removido_em IS NULL ORDER BY objetivo.id",
        (identificador,),
    ):
        irmaos = finais[linha] if leva_a is None else intermediarios[leva_a]
        irmaos.append(
            Objetivo(
                id_do_objetivo, nome, descricao, indicadores[id_do_objetivo], intermediarios[id_do_objetivo]
            )
        )
    linhas = [
        Linha(
            id_da_linha,
            nome,
            descricao,
            finais[id_da_linha],
            None if peso is None else Decimal(peso),
        )
        for id_da_linha, nome, descricao, peso in conexao.execute(
            "SELECT id, nome, descricao, peso FROM linha WHERE plano = ? AND removido_em IS NULL ORDER BY id",
            (identificador,),
        )
    ]
    return Plano(identificador, plano[0], linhas)
