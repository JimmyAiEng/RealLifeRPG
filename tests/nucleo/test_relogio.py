"""A hora do software."""

from datetime import UTC, datetime, timedelta

import pytest

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.relogio import agora


def test_sem_hora_fixa_usa_a_do_sistema(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MAPA_AGORA", raising=False)
    assert datetime.now(UTC) - agora() < timedelta(seconds=5)


def test_hora_fixa(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_AGORA", "2027-06-15T12:00:00-03:00")
    assert agora() == datetime(2027, 6, 15, 15, tzinfo=UTC)


@pytest.mark.parametrize("valor", ["amanhã", "2027-06-15", "2027-06-15T12:00:00"])
def test_hora_fixa_sem_fuso_ou_invalida(monkeypatch: pytest.MonkeyPatch, valor: str) -> None:
    monkeypatch.setenv("MAPA_AGORA", valor)
    with pytest.raises(ErroDoMapa, match="use o formato"):
        agora()
