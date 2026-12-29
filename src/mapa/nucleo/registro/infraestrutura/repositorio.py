"""Todo o SQL do registro."""

import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, cast

from mapa.nucleo.registro.dominio.progresso import Registro
from mapa.nucleo.registro.dominio.validacao import Envio, texto_do_valor


@dataclass(frozen=True)
class RegistroGravado:
    """O que se precisa saber de um registro para anulá-lo."""

    indicador: int
    data: date
    anulado_em: date | None


def ler_registro(conexao: sqlite3.Connection, identificador: int) -> RegistroGravado | None:
    """O registro com o ID, anulado ou não."""
    encontrado = conexao.execute(
        "SELECT indicador, data, anulado_em FROM registro WHERE id = ?", (identificador,)
    ).fetchone()
    if encontrado is None:
        return None
    indicador, data, anulado_em = encontrado
    return RegistroGravado(
        indicador, date.fromisoformat(data), None if anulado_em is None else date.fromisoformat(anulado_em)
    )


def anular(conexao: sqlite3.Connection, identificador: int, anulado_em: date, motivo: str) -> None:
    """Marca o registro, que continua gravado."""
    conexao.execute(
        "UPDATE registro SET anulado_em = ?, motivo_da_anulacao = ? WHERE id = ?",
        (anulado_em.isoformat(), motivo, identificador),
    )


def inserir(conexao: sqlite3.Connection, envio: Envio, registrado_em: datetime) -> int:
    """Grava o fato informado."""
    cursor = conexao.execute(
        "INSERT INTO registro (indicador, data, valor, texto, registrado_em) VALUES (?, ?, ?, ?, ?)",
        (
            envio.indicador,
            envio.data.isoformat(),
            texto_do_valor(envio.valor),
            envio.texto,
            registrado_em.isoformat(),
        ),
    )
    return cast("int", cursor.lastrowid)


def registro_identico(conexao: sqlite3.Connection, envio: Envio) -> int | None:
    """O ID do registro com o mesmo indicador, data, valor e texto."""
    encontrado = conexao.execute(
        "SELECT id FROM registro "
        "WHERE indicador = ? AND data = ? AND valor = ? AND texto = ? AND anulado_em IS NULL",
        (envio.indicador, envio.data.isoformat(), texto_do_valor(envio.valor), envio.texto),
    ).fetchone()
    return None if encontrado is None else int(encontrado[0])


def ultimos_registros(conexao: sqlite3.Connection) -> dict[int, date]:
    """A data do fato mais recente de cada indicador que tem registro."""
    return {
        indicador: date.fromisoformat(data)
        for indicador, data in conexao.execute(
            "SELECT indicador, MAX(data) FROM registro WHERE anulado_em IS NULL GROUP BY indicador"
        )
    }


def registros_com_texto(conexao: sqlite3.Connection, indicador: int) -> list[dict[str, Any]]:
    """Os registros do indicador com o texto, do fato mais recente para o mais antigo."""
    consulta = (
        "SELECT id, data, valor, texto FROM registro "
        "WHERE indicador = ? AND anulado_em IS NULL ORDER BY data DESC, id DESC"
    )
    return [
        {"id": identificador, "data": date.fromisoformat(data), "valor": Decimal(valor), "texto": texto}
        for identificador, data, valor, texto in conexao.execute(consulta, (indicador,))
    ]


def anulados_com_texto(conexao: sqlite3.Connection, indicador: int) -> list[dict[str, Any]]:
    """Os registros anulados do indicador, do fato mais recente para o mais antigo."""
    consulta = (
        "SELECT id, data, valor, texto, anulado_em, motivo_da_anulacao FROM registro "
        "WHERE indicador = ? AND anulado_em IS NOT NULL ORDER BY data DESC, id DESC"
    )
    return [
        {"id": identificador, "data": date.fromisoformat(data), "valor": Decimal(valor), "texto": texto}
        | {"anulado_em": date.fromisoformat(anulado_em), "motivo": motivo}
        for identificador, data, valor, texto, anulado_em, motivo in conexao.execute(consulta, (indicador,))
    ]


def registros_do_plano(conexao: sqlite3.Connection, plano: int) -> dict[int, list[Registro]]:
    """Os registros de cada indicador do plano, de qualquer data."""
    consulta = (
        "SELECT registro.indicador, registro.id, registro.data, registro.valor FROM registro "
        "JOIN indicador ON indicador.id = registro.indicador "
        "JOIN objetivo ON objetivo.id = indicador.objetivo "
        "JOIN linha ON linha.id = objetivo.linha "
        "WHERE linha.plano = ? AND registro.anulado_em IS NULL"
    )
    registros: defaultdict[int, list[Registro]] = defaultdict(list)
    for indicador, identificador, data, valor in conexao.execute(consulta, (plano,)):
        registros[indicador].append(Registro(identificador, date.fromisoformat(data), Decimal(valor)))
    return dict(registros)


def registros_do_indicador(conexao: sqlite3.Connection, indicador: int) -> list[Registro]:
    """Os registros do indicador que contam, de qualquer data."""
    return [
        Registro(identificador, date.fromisoformat(data), Decimal(valor))
        for identificador, data, valor in conexao.execute(
            "SELECT id, data, valor FROM registro WHERE indicador = ? AND anulado_em IS NULL", (indicador,)
        )
    ]
