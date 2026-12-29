"""Todo o SQL do registro."""

import sqlite3
from datetime import date, datetime
from decimal import Decimal
from typing import cast

from mapa.nucleo.registro.dominio.progresso import Registro
from mapa.nucleo.registro.dominio.validacao import Envio, texto_do_valor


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
        "SELECT id FROM registro WHERE indicador = ? AND data = ? AND valor = ? AND texto = ?",
        (envio.indicador, envio.data.isoformat(), texto_do_valor(envio.valor), envio.texto),
    ).fetchone()
    return None if encontrado is None else int(encontrado[0])


def ultimos_registros(conexao: sqlite3.Connection) -> dict[int, date]:
    """A data do fato mais recente de cada indicador que tem registro."""
    return {
        indicador: date.fromisoformat(data)
        for indicador, data in conexao.execute("SELECT indicador, MAX(data) FROM registro GROUP BY indicador")
    }


def registros_do_indicador(conexao: sqlite3.Connection, indicador: int) -> list[Registro]:
    """Todos os registros do indicador, de qualquer data."""
    return [
        Registro(identificador, date.fromisoformat(data), Decimal(valor))
        for identificador, data, valor in conexao.execute(
            "SELECT id, data, valor FROM registro WHERE indicador = ?", (indicador,)
        )
    ]
