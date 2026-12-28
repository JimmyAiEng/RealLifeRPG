"""A hora usada pelo software, que os testes podem fixar."""

import os
from datetime import UTC, date, datetime

from mapa.nucleo.erros import ErroDoMapa

VARIAVEL_DA_HORA_FIXA = "MAPA_AGORA"


def agora() -> datetime:
    """A hora atual com fuso, ou a hora fixada em `MAPA_AGORA`."""
    hora_fixa = os.environ.get(VARIAVEL_DA_HORA_FIXA)
    if not hora_fixa:
        return datetime.now(UTC)
    try:
        hora = datetime.fromisoformat(hora_fixa)
    except ValueError:
        hora = None
    if hora is None or hora.tzinfo is None:
        raise ErroDoMapa(
            f"{VARIAVEL_DA_HORA_FIXA} não é uma data com hora e fuso: {hora_fixa}",
            "use o formato 2027-06-15T12:00:00-03:00 ou remova a variável.",
        )
    return hora


def hoje() -> date:
    """A data local do computador, ou a data escrita em `MAPA_AGORA`."""
    if os.environ.get(VARIAVEL_DA_HORA_FIXA):
        return agora().date()
    return agora().astimezone().date()
