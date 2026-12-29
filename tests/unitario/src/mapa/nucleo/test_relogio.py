"""A hora do software."""

from datetime import UTC, date, datetime, timedelta

import pytest

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.relogio import agora, hoje


def data_local_do_sistema() -> date:
    return datetime.now(UTC).astimezone().date()


def test_hoje_sem_hora_fixa_e_a_data_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MAPA_AGORA", raising=False)
    antes = data_local_do_sistema()
    assert hoje() in {antes, data_local_do_sistema()}


def test_hoje_e_a_data_escrita_na_hora_fixa(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_AGORA", "2027-12-31T23:00:00-03:00")
    assert hoje() == date(2027, 12, 31)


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
