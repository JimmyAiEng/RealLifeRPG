"""Os passos de `00-base.feature`."""

import http.client
import json
import socket
import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from mcp.types import LATEST_PROTOCOL_VERSION
from playwright.sync_api import Page, expect
from pytest_bdd import given, parsers, scenarios, then, when

from tests.e2e.conftest import Ambiente, ConectarIA, RodarComando

scenarios("00-base.feature")

LARGURAS_CONFERIDAS = (1440, 720, 375)
SQLITE_ANTIGO = Path(__file__).parent / "apoio" / "sqlite_antigo"

Resultado = subprocess.CompletedProcess[str]


def nome_do_servidor(conectar_ia: ConectarIA) -> str | None:
    """Conecta, pergunta quem atende e encerra."""
    with conectar_ia() as ia:
        return ia.server_info.name if ia.server_info else None


@pytest.fixture
def banco(pasta: Path) -> Path:
    """O arquivo do banco dentro da pasta de dados."""
    return pasta / "mapa.db"


@given("uma pasta de dados vazia")
def pasta_vazia(pasta: Path) -> None:
    assert not list(pasta.iterdir())


@given("o nível de log mais detalhado")
def log_detalhado(ambiente: Ambiente) -> None:
    ambiente["MAPA_LOG"] = "DEBUG"


@given("um Python com SQLite anterior ao 3.51.3")
def sqlite_antigo(ambiente: Ambiente) -> None:
    ambiente["PYTHONPATH"] = str(SQLITE_ANTIGO)


@given("uma pasta de dados com um banco recém-criado")
def banco_recem_criado(conectar_ia: ConectarIA, banco: Path) -> None:
    nome_do_servidor(conectar_ia)
    assert banco.exists()


@given("um banco criado por uma versão mais nova do software", target_fixture="conteudo_anterior")
def banco_mais_novo(conectar_ia: ConectarIA, banco: Path) -> bytes:
    banco_recem_criado(conectar_ia, banco)
    with closing(sqlite3.connect(banco)) as conexao:
        conexao.execute("PRAGMA user_version = 999")
    return banco.read_bytes()


@given("uma pasta de dados com um banco danificado", target_fixture="conteudo_anterior")
def banco_danificado(conectar_ia: ConectarIA, banco: Path) -> bytes:
    banco_recem_criado(conectar_ia, banco)
    with banco.open("r+b") as arquivo:
        arquivo.seek(4096)
        arquivo.write(b"\xff" * 4096)
    return banco.read_bytes()


@given('a interface aberta por "mapa web"', target_fixture="endereco")
def interface_aberta(endereco_da_interface: str) -> str:
    return endereco_da_interface


@when('uma IA se conecta por "mapa mcp"', target_fixture="conexoes")
def uma_ia_conecta(conectar_ia: ConectarIA) -> list[str | None]:
    return [nome_do_servidor(conectar_ia)]


@when('duas IAs se conectam ao mesmo tempo por "mapa mcp"', target_fixture="conexoes")
def duas_ias_conectam(conectar_ia: ConectarIA) -> list[str | None]:
    with ThreadPoolExecutor(2) as executor:
        return list(executor.map(nome_do_servidor, [conectar_ia, conectar_ia]))


@when('a pessoa roda "mapa verificar"', target_fixture="resultado")
def roda_verificar(rodar: RodarComando) -> Resultado:
    return rodar("verificar")


@when("a pessoa abre o endereço mostrado pelo comando", target_fixture="enderecos_pedidos")
def abre_interface(page: Page, endereco: str) -> list[str]:
    pedidos: list[str] = []
    page.on("request", lambda pedido: pedidos.append(pedido.url))
    page.goto(endereco)
    return pedidos


@when(parsers.parse('chega uma requisição com o Host "{host}"'), target_fixture="codigo_da_resposta")
def requisicao_com_host(endereco: str, host: str) -> int:
    conexao = http.client.HTTPConnection(urlsplit(endereco).netloc, timeout=5)
    with closing(conexao):
        conexao.request("GET", "/", headers={"Host": host})
        return conexao.getresponse().status


@when("outro endereço da máquina recebe uma conexão na mesma porta", target_fixture="codigo_da_conexao")
def conexao_por_outro_endereco(endereco: str) -> int:
    with socket.socket() as conexao:
        conexao.settimeout(5)
        return conexao.connect_ex(("127.0.0.2", urlsplit(endereco).port))


@then("a conexão é aceita")
@then("as duas conexões são aceitas")
def conexoes_aceitas(conexoes: list[str | None]) -> None:
    assert set(conexoes) == {"RealLifeRPG"}


@then("a pasta de dados passa a ter o banco")
def pasta_tem_banco(banco: Path) -> None:
    assert banco.is_file()


@then("só o usuário do sistema pode ler a pasta e o banco")
def so_o_usuario_le(banco: Path) -> None:
    assert banco.parent.stat().st_mode & 0o777 == 0o700
    assert banco.stat().st_mode & 0o777 == 0o600


@then('"mapa verificar" informa que o banco está íntegro')
def verificar_informa_integro(rodar: RodarComando) -> None:
    resultado = rodar("verificar")
    termina_com_sucesso(resultado)
    diz_integro(resultado)


@then("toda linha da saída padrão é uma mensagem do protocolo", target_fixture="saida_de_erro")
def saida_so_com_protocolo(rodar: RodarComando) -> str:
    apresentacao = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": LATEST_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "teste", "version": "1"},
        },
    }
    resultado = rodar("mcp", entrada=json.dumps(apresentacao) + "\n")
    linhas = resultado.stdout.splitlines()
    assert linhas
    assert all(json.loads(linha)["jsonrpc"] == "2.0" for linha in linhas)
    return resultado.stderr


@then("os logs aparecem na saída de erro")
def logs_na_saida_de_erro(saida_de_erro: str) -> None:
    assert "INFO mapa.mcp.servidor: Servidor MCP pronto" in saida_de_erro


@then("o comando termina com sucesso")
def termina_com_sucesso(resultado: Resultado) -> None:
    assert (resultado.returncode, resultado.stderr) == (0, "")


@then("a mensagem diz que o banco está íntegro")
def diz_integro(resultado: Resultado) -> None:
    assert "O banco está íntegro" in resultado.stdout


@then("o comando falha sem criar o banco")
def falha_sem_criar(resultado: Resultado, banco: Path) -> None:
    assert resultado.returncode == 1
    assert not banco.exists()


@then("o comando falha sem alterar o banco")
def falha_sem_alterar(resultado: Resultado, banco: Path, conteudo_anterior: bytes) -> None:
    assert resultado.returncode == 1
    assert banco.read_bytes() == conteudo_anterior


@then("a mensagem diz a versão encontrada, a versão mínima e como corrigir")
def diz_versoes(resultado: Resultado) -> None:
    assert "3.45.1" in resultado.stderr
    assert "3.51.3" in resultado.stderr
    assert "Como corrigir: instale" in resultado.stderr


@then("a mensagem pede para atualizar o software")
def pede_para_atualizar(resultado: Resultado) -> None:
    assert "Como corrigir: atualize o RealLifeRPG" in resultado.stderr


@then("a mensagem diz que o banco está danificado e onde ele está")
def diz_danificado(resultado: Resultado, banco: Path) -> None:
    assert f"O banco está danificado: {banco}" in resultado.stderr


@then("a página do RealLifeRPG aparece")
def pagina_aparece(page: Page) -> None:
    expect(page).to_have_title("RealLifeRPG")
    for largura in LARGURAS_CONFERIDAS:
        page.set_viewport_size({"width": largura, "height": 800})
        expect(page.get_by_role("heading", name="RealLifeRPG")).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth") <= largura


@then("nenhum recurso é carregado de fora do computador")
def nada_de_fora(page: Page, endereco: str, enderecos_pedidos: list[str]) -> None:
    page.wait_for_load_state("networkidle")
    assert len(enderecos_pedidos) > 1
    assert all(pedido.startswith(endereco) for pedido in enderecos_pedidos)
    assert "default-src 'none'" in page.request.get(endereco).headers["content-security-policy"]


@then("a requisição é recusada")
def requisicao_recusada(codigo_da_resposta: int) -> None:
    assert codigo_da_resposta == 400


@then("a conexão é recusada")
def conexao_recusada(codigo_da_conexao: int) -> None:
    assert codigo_da_conexao != 0
