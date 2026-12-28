"""Validação dos campos que a IA envia."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal

import pytest

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio import validacao


def mensagem_da_recusa(validar: Callable[[], object]) -> str:
    with pytest.raises(ErroDoMapa) as recusa:
        validar()
    return f"{recusa.value.o_que_faltou} {recusa.value.como_corrigir}"


@pytest.mark.parametrize("valor", [1, 2**63 - 1])
def test_identificador_aceito(valor: int) -> None:
    assert validacao.identificador(valor, "linha") == valor


@pytest.mark.parametrize("valor", [0, -1, 2**63, True, 1.0, 1.5, "1", [1], {}])
def test_identificador_recusado(valor: object) -> None:
    mensagem = mensagem_da_recusa(lambda: validacao.identificador(valor, "linha"))
    assert mensagem == "O ID da linha precisa ser um número inteiro positivo. Informe o ID no campo linha."


def test_identificador_ausente() -> None:
    mensagem = mensagem_da_recusa(lambda: validacao.identificador(None, "objetivo"))
    assert mensagem == "Falta o ID do objetivo. Informe o campo objetivo."


@pytest.mark.parametrize(("valor", "esperado"), [(2026, 2026), (2027, 2027), (9999, 9999)])
def test_ano_aceito(valor: int, esperado: int) -> None:
    assert validacao.ano(valor, 2026) == esperado


@pytest.mark.parametrize(
    ("valor", "trecho"),
    [
        (None, "Falta o ano."),
        (2025, "O ano de 2025 já terminou. Informe 2026"),
        (10000, "O ano precisa ser um número inteiro até 9999."),
        ("2027", "O ano precisa ser um número inteiro até 9999."),
        (True, "O ano precisa ser um número inteiro até 9999."),
        (2027.0, "O ano precisa ser um número inteiro até 9999."),
    ],
)
def test_ano_recusado(valor: object, trecho: str) -> None:
    assert trecho in mensagem_da_recusa(lambda: validacao.ano(valor, 2026))


@pytest.mark.parametrize(("valor", "esperado"), [("  Casa \n", "Casa"), ("a" * 100, "a" * 100)])
def test_nome_aceito(valor: str, esperado: str) -> None:
    assert validacao.nome(valor) == esperado


@pytest.mark.parametrize("valor", [None, "", "   "])
def test_nome_vazio(valor: object) -> None:
    assert mensagem_da_recusa(lambda: validacao.nome(valor)) == "Falta o nome. Informe o campo nome."


@pytest.mark.parametrize(
    ("validar", "valor", "mensagem"),
    [
        (validacao.nome, "a" * 101, "O nome tem 101 caracteres, e o limite é 100. Use um nome mais curto."),
        (
            validacao.descricao,
            "a" * 1001,
            "A descrição tem 1.001 caracteres, e o limite é 1.000. Use uma descrição mais curta.",
        ),
        (
            validacao.unidade,
            "a" * 101,
            "A unidade tem 101 caracteres, e o limite é 100. Use uma unidade mais curta.",
        ),
        (validacao.descricao, None, "Falta a descrição. Informe o campo descricao."),
        (validacao.unidade, None, "Falta a unidade. Informe o campo unidade."),
        (validacao.nome, 3, "O nome precisa ser um texto. Informe o campo nome como texto."),
        (validacao.tipo, None, "Falta o tipo. Informe contagem ou medida."),
        (validacao.tipo, "nota", "O tipo nota não existe. Use contagem ou medida."),
        (validacao.direcao, None, "Falta a direção. Informe maior ou menor."),
        (validacao.direcao, "cima", "A direção cima não existe. Use maior ou menor."),
    ],
)
def test_texto_recusado(validar: Callable[[object], str], valor: object, mensagem: str) -> None:
    assert mensagem_da_recusa(lambda: validar(valor)) == mensagem


@pytest.mark.parametrize(
    ("valor", "mensagem"),
    [
        (None, "Falta o tipo. Informe linha ou metrica."),
        ("plano", "O tipo plano não vale aqui. Use linha ou metrica."),
        (["linha"], "O tipo ['linha'] não vale aqui. Use linha ou metrica."),
    ],
)
def test_tipo_de_item_recusado(valor: object, mensagem: str) -> None:
    assert mensagem_da_recusa(lambda: validacao.tipo_de_item(valor, ("linha", "metrica"))) == mensagem


def test_correcao_fica_so_com_os_campos_enviados() -> None:
    informados: dict[str, object] = {"nome": "", "descricao": None, "valor": None}
    assert validacao.campos_da_correcao("linha", informados) == {"nome": ""}


def test_periodo_dentro_do_ano() -> None:
    esperado = (date(2027, 1, 1), date(2027, 12, 31))
    assert validacao.periodo("2027-01-01", "2027-12-31", 2027) == esperado


def test_periodo_de_um_dia() -> None:
    dia = date(2027, 3, 5)
    assert validacao.periodo("2027-03-05", "2027-03-05", 2027) == (dia, dia)


@pytest.mark.parametrize(
    ("inicio", "fim", "trecho"),
    [
        (None, "2027-01-02", "Falta o início. Informe o campo inicio."),
        ("2027-01-01", None, "Falta o fim. Informe o campo fim."),
        ("20270101", "2027-01-02", "O início 20270101 não é uma data. Use o formato AAAA-MM-DD."),
        ("2027-02-30", "2027-03-01", "O início 2027-02-30 não é uma data."),
        ("2027-01-01", "2027-W01-1", "O fim 2027-W01-1 não é uma data."),
        ("2027-01-01", 20270102, "O fim 20270102 não é uma data."),
        ("2027-06-30", "2027-01-01", "O fim, 01/01/2027, é anterior ao início, 30/06/2027."),
        ("2026-12-31", "2027-01-31", "O início, 31/12/2026, está fora do ano do plano, 2027."),
        ("2027-10-01", "2028-01-31", "O fim, 31/01/2028, está fora do ano do plano, 2027."),
    ],
)
def test_periodo_recusado(inicio: object, fim: object, trecho: str) -> None:
    assert trecho in mensagem_da_recusa(lambda: validacao.periodo(inicio, fim, 2027))


@pytest.mark.parametrize(
    ("tipo", "valor", "esperado"),
    [
        ("contagem", 1, "1"),
        ("contagem", 12.0, "12"),
        ("contagem", 10, "10"),
        ("medida", 84.5, "84.5"),
        ("medida", -3, "-3"),
        ("medida", 0, "0"),
        ("medida", 0.1, "0.1"),
        ("medida", 999999999999999, "999999999999999"),
    ],
)
def test_valor_aceito(tipo: str, valor: float, esperado: str) -> None:
    validado = validacao.valor(valor, tipo)
    assert isinstance(validado, Decimal)
    assert format(validado, "f") == esperado


@pytest.mark.parametrize("valor", [0, -1, 2.5])
def test_contagem_quebrada_ou_menor_que_um(valor: float) -> None:
    mensagem = mensagem_da_recusa(lambda: validacao.valor(valor, "contagem"))
    informado = str(valor).replace(".", ",")
    assert mensagem == (
        f"Uma contagem precisa de um número inteiro a partir de 1. O valor informado foi {informado}."
    )


@pytest.mark.parametrize(
    "valor",
    [float("nan"), float("inf"), 10**15, 10**5000, 1e300, 1e-20, 0.1 + 0.2],
    ids=["nan", "infinito", "16 algarismos", "enorme", "1e300", "1e-20", "0.1+0.2"],
)
def test_valor_com_algarismos_demais(valor: float) -> None:
    mensagem = mensagem_da_recusa(lambda: validacao.valor(valor, "medida"))
    assert mensagem == "O valor precisa ser um número de até 15 algarismos. Informe outro valor."


@pytest.mark.parametrize("valor", ["12", True, [1]])
def test_valor_que_nao_e_numero(valor: object) -> None:
    mensagem = mensagem_da_recusa(lambda: validacao.valor(valor, "medida"))
    assert mensagem == "O valor precisa ser um número. Informe o campo valor como número."


def test_valor_ausente() -> None:
    mensagem = mensagem_da_recusa(lambda: validacao.valor(None, "medida"))
    assert mensagem == "Falta o valor. Informe o campo valor."
