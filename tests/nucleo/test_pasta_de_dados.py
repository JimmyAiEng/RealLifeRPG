"""Onde os dados ficam."""

from pathlib import Path

import pytest
from platformdirs import user_data_path

from mapa.nucleo.pasta_de_dados import pasta_de_dados


def test_pasta_escolhida(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    assert pasta_de_dados() == tmp_path


def test_pasta_do_sistema(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MAPA_DADOS", raising=False)
    assert pasta_de_dados() == user_data_path("RealLifeRPG", appauthor=False)
