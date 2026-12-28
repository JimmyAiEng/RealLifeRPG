"""Todo erro do comando diz o que faltou e como corrigir."""

import socket
from pathlib import Path

from tests.e2e.conftest import RodarComando


def test_porta_ocupada(rodar: RodarComando) -> None:
    with socket.create_server(("127.0.0.1", 0)) as ocupada:
        porta = ocupada.getsockname()[1]
        resultado = rodar("web", "--porta", str(porta))
    assert resultado.returncode == 1
    assert f"porta {porta}" in resultado.stderr
    assert "Como corrigir:" in resultado.stderr


def test_porta_impossivel(rodar: RodarComando) -> None:
    resultado = rodar("web", "--porta", "70000")
    assert resultado.returncode == 2
    assert "70000" in resultado.stderr


def test_nivel_de_log_desconhecido(rodar: RodarComando) -> None:
    resultado = rodar("verificar", variaveis={"MAPA_LOG": "tudo"})
    assert resultado.returncode == 1
    assert "use um destes: DEBUG, INFO, WARNING, ERROR" in resultado.stderr


def test_verificar_sem_banco(rodar: RodarComando, pasta: Path) -> None:
    resultado = rodar("verificar")
    assert resultado.returncode == 1
    assert f"Ainda não há banco em {pasta}" in resultado.stderr
    assert not list(pasta.iterdir())


def test_pasta_de_dados_impossivel(rodar: RodarComando, tmp_path: Path) -> None:
    arquivo_no_lugar_da_pasta = tmp_path / "arquivo"
    arquivo_no_lugar_da_pasta.touch()
    resultado = rodar("mcp", variaveis={"MAPA_DADOS": str(arquivo_no_lugar_da_pasta)})
    assert resultado.returncode == 1
    assert "Como corrigir:" in resultado.stderr


def test_servidor_com_banco_ilegivel(rodar: RodarComando, pasta: Path) -> None:
    (pasta / "mapa.db").write_bytes(b"isto nao e um banco" * 500)
    for comando in ("mcp", "verificar"):
        resultado = rodar(comando)
        assert resultado.returncode == 1
        assert "O banco está danificado" in resultado.stderr
