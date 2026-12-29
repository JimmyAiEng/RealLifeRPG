"""Todo o SQL do histórico de mudanças."""

import json
import sqlite3
from datetime import date
from decimal import Decimal

from mapa.nucleo.mudanca.dominio.mudanca import Campos, Mudanca


def _como_texto(valor: Decimal | date) -> str:
    return format(valor, "f") if isinstance(valor, Decimal) else valor.isoformat()


def _em_json(campos: Campos | None) -> str | None:
    return None if campos is None else json.dumps(campos, default=_como_texto, ensure_ascii=False)


def _dos_campos(texto: str | None, sao_pesos: bool) -> Campos | None:
    if texto is None:
        return None
    return {
        campo: Decimal(valor) if (sao_pesos or campo == "valor") and valor is not None else valor
        for campo, valor in json.loads(texto).items()
    }


def gravar(conexao: sqlite3.Connection, plano: int, mudanca: Mudanca) -> None:
    """Põe a mudança no histórico do plano, com valores e pesos como texto."""
    conexao.execute(
        "INSERT INTO mudanca (plano, data, comando, item, antes, depois, motivo) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            plano,
            mudanca.data.isoformat(),
            mudanca.comando,
            mudanca.item,
            _em_json(mudanca.antes),
            _em_json(mudanca.depois),
            mudanca.motivo,
        ),
    )


def ler(conexao: sqlite3.Connection, plano: int) -> list[Mudanca]:
    """As mudanças do plano, na ordem em que foram feitas."""
    consulta = "SELECT data, comando, item, antes, depois, motivo FROM mudanca WHERE plano = ? ORDER BY id"
    return [
        Mudanca(
            date.fromisoformat(data),
            comando,
            item,
            _dos_campos(antes, comando == "definir_pesos"),
            _dos_campos(depois, comando == "definir_pesos"),
            motivo,
        )
        for data, comando, item, antes, depois, motivo in conexao.execute(consulta, (plano,))
    ]
