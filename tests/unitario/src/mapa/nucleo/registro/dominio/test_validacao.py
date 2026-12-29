"""Validação dos campos de um registro."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal

import pytest

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.registro.dominio import validacao
from mapa.nucleo.registro.dominio.validacao import Envio

HOJE = date(2027, 4, 20)


def mensagem_da_recusa(validar: Callable[[], object]) -> str:
    with pytest.raises(ErroDoMapa) as recusa:
        validar()
    return f"{recusa.value.o_que_faltou} {recusa.value.como_corrigir}"


def conferir(
    indicador: object = 1, data: object = "2027-04-20", valor: object = 1, texto: object = "Café"
) -> Envio:
    return validacao.conferir_formato(indicador, data, valor, texto, HOJE)


@pytest.mark.parametrize(
    ("campos", "faltam"),
    [
        ((1, "2027-04-20", 0, "Café"), []),
        ((1, None, 1, None), ["Informe a data.", "Informe o texto."]),
        ((1, "2027-04-20", 1, "  "), ["Informe o texto."]),
        ((1, "2027-04-20", 1, ""), ["Informe o texto."]),
        (
            (None, None, None, None),
            ["Informe o ID do indicador.", "Informe a data.", "Informe o valor.", "Informe o texto."],
        ),
    ],
)
def test_campos_que_faltam_saem_todos_juntos(
    campos: tuple[object, object, object, object], faltam: list[str]
) -> None:
    assert validacao.campos_que_faltam(*campos) == faltam


def test_envio_no_formato_guarda_o_texto_como_veio() -> None:
    envio = conferir(valor=85.5, texto="  Café com o Bruno \n")
    assert envio == Envio(1, HOJE, Decimal("85.5"), "  Café com o Bruno \n")


@pytest.mark.parametrize("indicador", ["Cafés", "1", 1.0, True, [1]])
def test_indicador_que_nao_e_inteiro(indicador: object) -> None:
    assert mensagem_da_recusa(lambda: conferir(indicador=indicador)) == (
        "O ID do indicador precisa ser um número inteiro. Use listar_indicadores para ver os IDs."
    )


@pytest.mark.parametrize("indicador", [99, 0, -1, 2**63])
def test_indicador_inteiro_passa_pelo_formato_e_tem_recusa_de_inexistente(indicador: int) -> None:
    assert conferir(indicador=indicador).indicador == indicador
    erro = validacao.indicador_inexistente(indicador)
    assert f"{erro.o_que_faltou} {erro.como_corrigir}" == (
        f"O indicador {indicador} não existe. Use listar_indicadores para ver os IDs."
    )


@pytest.mark.parametrize(
    ("data", "mensagem"),
    [
        (
            "20/04/2027",
            "A data 20/04/2027 não está no formato esperado. Use AAAA-MM-DD, como 2027-04-20.",
        ),
        ("20270420", "A data 20270420 não está no formato esperado. Use AAAA-MM-DD, como 2027-04-20."),
        (20270420, "A data 20270420 não está no formato esperado. Use AAAA-MM-DD, como 2027-04-20."),
        ("2027-02-30", "A data 2027-02-30 não existe. Use AAAA-MM-DD, como 2027-04-20."),
    ],
)
def test_data_recusada(data: object, mensagem: str) -> None:
    assert mensagem_da_recusa(lambda: conferir(data=data)) == mensagem


@pytest.mark.parametrize(
    ("valor", "texto"),
    [
        (1, "1"),
        (1.0, "1"),
        (0, "0"),
        (-0.0, "0"),
        (100000, "100000"),
        (-2.5, "-2.5"),
        (999999999999999, "999999999999999"),
        (0.00000000000001, "0.00000000000001"),
    ],
)
def test_valor_normalizado(valor: float, texto: str) -> None:
    assert validacao.texto_do_valor(conferir(valor=valor).valor) == texto


@pytest.mark.parametrize(
    ("valor", "informado"),
    [("oitenta", "oitenta"), (True, "True"), (float("inf"), "inf"), (float("nan"), "nan"), ([1], "[1]")],
)
def test_valor_que_nao_e_numero(valor: object, informado: str) -> None:
    assert mensagem_da_recusa(lambda: conferir(valor=valor)) == (
        f"O valor precisa ser um número. O valor informado foi {informado}."
    )


@pytest.mark.parametrize(
    ("valor", "algarismos"), [(1000000000000000, 16), (1e16, 17), (0.0000000000000001, 16)]
)
def test_valor_com_algarismos_demais(valor: float, algarismos: int) -> None:
    assert mensagem_da_recusa(lambda: conferir(valor=valor)) == (
        f"O valor tem {algarismos} algarismos, e o limite é 15. Confira o valor."
    )


def test_texto_no_limite() -> None:
    assert conferir(texto="a" * 2000).texto == "a" * 2000


@pytest.mark.parametrize(
    ("texto", "mensagem"),
    [
        (5, "O texto precisa ser um texto. Informe o campo texto como texto."),
        ("a" * 2001, "O texto tem 2.001 caracteres, e o limite é 2.000. Use um texto mais curto."),
    ],
)
def test_texto_recusado(texto: object, mensagem: str) -> None:
    assert mensagem_da_recusa(lambda: conferir(texto=texto)) == mensagem


@pytest.mark.parametrize(
    ("campos", "comeco"),
    [
        ({"indicador": "x", "data": "x", "valor": "x", "texto": 1}, "O ID do indicador"),
        ({"data": "x", "valor": "x", "texto": 1}, "A data x"),
        ({"valor": "x", "texto": 1}, "O valor"),
    ],
)
def test_formato_e_conferido_na_ordem_dos_campos(campos: dict[str, object], comeco: str) -> None:
    assert mensagem_da_recusa(lambda: conferir(**campos)).startswith(comeco)


@pytest.mark.parametrize(("valor", "tipo"), [("0", "contagem"), ("5", "contagem"), ("-2.5", "medida")])
def test_valor_aceito_pelo_tipo(valor: str, tipo: str) -> None:
    validacao.valor_do_tipo(Decimal(valor), tipo)


@pytest.mark.parametrize(
    ("valor", "mensagem"),
    [
        ("1.5", "O valor informado foi 1,5."),
        (
            "-1",
            "O valor informado foi -1. Se um registro anterior está errado, é ele que precisa ser anulado.",
        ),
    ],
)
def test_contagem_negativa_ou_quebrada(valor: str, mensagem: str) -> None:
    decimal = Decimal(valor)
    assert mensagem_da_recusa(lambda: validacao.valor_do_tipo(decimal, "contagem")) == (
        f"Uma contagem precisa de um número inteiro a partir de zero. {mensagem}"
    )


@pytest.mark.parametrize("data", [date(2026, 12, 31), HOJE])
def test_data_ate_hoje(data: date) -> None:
    validacao.recusar_data_futura(data, HOJE)


def test_data_futura() -> None:
    amanha = date(2027, 4, 21)
    assert mensagem_da_recusa(lambda: validacao.recusar_data_futura(amanha, HOJE)) == (
        "A data 21/04/2027 ainda não chegou. Registre o que ocorreu até hoje, 20/04/2027."
    )


@pytest.mark.parametrize(
    ("indicador", "mensagem"),
    [
        (None, "Falta o ID do indicador. Use listar_indicadores para ver os IDs."),
        ("1", "O ID do indicador precisa ser um número inteiro. Use listar_indicadores para ver os IDs."),
        (True, "O ID do indicador precisa ser um número inteiro. Use listar_indicadores para ver os IDs."),
        (1.0, "O ID do indicador precisa ser um número inteiro. Use listar_indicadores para ver os IDs."),
    ],
)
def test_indicador_a_listar_recusado(indicador: object, mensagem: str) -> None:
    assert mensagem_da_recusa(lambda: validacao.identificador_a_listar(indicador)) == mensagem


def test_indicador_a_listar_inteiro() -> None:
    assert validacao.identificador_a_listar(99) == 99


@pytest.mark.parametrize(
    ("identificador", "motivo", "faltam"),
    [
        (1, "Engano", []),
        (0, 5, []),
        (1, None, ["Informe o motivo."]),
        (1, "  ", ["Informe o motivo."]),
        (None, None, ["Informe o ID do registro.", "Informe o motivo."]),
    ],
)
def test_campos_da_anulacao_que_faltam(identificador: object, motivo: object, faltam: list[str]) -> None:
    assert validacao.campos_da_anulacao_que_faltam(identificador, motivo) == faltam


def test_anulacao_guarda_o_motivo_sem_espacos_nas_pontas() -> None:
    motivo = "a" * 1000

    assert validacao.conferir_anulacao(3, f"  {motivo}  ") == (3, motivo)


@pytest.mark.parametrize(
    ("identificador", "motivo", "mensagem"),
    [
        (
            "café",
            5,
            "O ID do registro precisa ser um número inteiro. Use listar_registros para ver os IDs.",
        ),
        (
            True,
            "Engano",
            "O ID do registro precisa ser um número inteiro. Use listar_registros para ver os IDs.",
        ),
        (1, 5, "O motivo precisa ser um texto. Informe o campo motivo como texto."),
        (1, "a" * 1001, "O motivo tem 1.001 caracteres, e o limite é 1.000. Use um motivo mais curto."),
    ],
)
def test_anulacao_com_campo_no_formato_errado(identificador: object, motivo: object, mensagem: str) -> None:
    assert mensagem_da_recusa(lambda: validacao.conferir_anulacao(identificador, motivo)) == mensagem
