"""Validação do ID do plano e das datas do período."""

from collections.abc import Callable
from datetime import date

import pytest

from mapa.nucleo.andamento.dominio import validacao
from mapa.nucleo.erros import ErroDoMapa

HOJE = date(2027, 8, 31)
ID_RECUSADO = "O ID do plano precisa ser um número inteiro. Informe um ID existente."
OU_NENHUM = "Informe o início e o fim, ou nenhum dos dois para ver o ano."
DENTRO_DO_ANO = "está fora do ano do plano, 2027. Use datas de 01/01/2027 a 31/12/2027."
USE_O_FORMATO = "Use AAAA-MM-DD, como 2027-08-31."


def mensagem_da_recusa(validar: Callable[[], object]) -> str:
    with pytest.raises(ErroDoMapa) as recusa:
        validar()
    return f"{recusa.value.o_que_faltou} {recusa.value.como_corrigir}"


@pytest.mark.parametrize("informado", [None, 1, 2**63 - 1])
def test_o_id_do_plano_pode_faltar_ou_ser_um_inteiro_positivo(informado: int | None) -> None:
    assert validacao.identificador_do_plano(informado) == informado


@pytest.mark.parametrize("informado", [0, -1, 2**63, 1.0, True, "1", "Carreira"])
def test_o_id_do_plano_recusado_diz_como_informar(informado: object) -> None:
    assert mensagem_da_recusa(lambda: validacao.identificador_do_plano(informado)) == ID_RECUSADO


@pytest.mark.parametrize(
    ("inicio", "fim", "esperado"),
    [
        (None, None, None),
        ("2027-08-01", "2027-08-31", (date(2027, 8, 1), date(2027, 8, 31))),
        ("2027-08-31", "2027-08-31", (date(2027, 8, 31), date(2027, 8, 31))),
        ("2027-01-01", "2027-12-31", (date(2027, 1, 1), date(2027, 12, 31))),
    ],
)
def test_o_periodo_aceito(inicio: str | None, fim: str | None, esperado: tuple[date, date] | None) -> None:
    assert validacao.periodo_informado(inicio, fim, 2027, HOJE) == esperado


@pytest.mark.parametrize(
    ("inicio", "fim", "mensagem"),
    [
        ("2027-08-01", None, f"Falta o fim do período. {OU_NENHUM}"),
        (None, "2027-08-31", f"Falta o início do período. {OU_NENHUM}"),
        ("08/2027", None, f"Falta o fim do período. {OU_NENHUM}"),
        ("08/2027", "31/08", f"A data 08/2027 não está no formato esperado. {USE_O_FORMATO}"),
        ("2027-08-01", "31/08", f"A data 31/08 não está no formato esperado. {USE_O_FORMATO}"),
        (20270801, "2027-08-31", f"A data 20270801 não está no formato esperado. {USE_O_FORMATO}"),
        ("2027-02-30", "2027-08-31", f"A data 2027-02-30 não existe. {USE_O_FORMATO}"),
        (
            "2027-08-31",
            "2027-08-01",
            "O fim, 01/08/2027, é anterior ao início, 31/08/2027. Corrija as datas.",
        ),
        (
            "2028-02-01",
            "2028-01-01",
            "O fim, 01/01/2028, é anterior ao início, 01/02/2028. Corrija as datas.",
        ),
        ("2027-12-01", "2028-01-31", f"O fim, 31/01/2028, {DENTRO_DO_ANO}"),
        ("2026-12-01", "2027-01-31", f"O início, 01/12/2026, {DENTRO_DO_ANO}"),
        ("2026-12-01", "2028-01-31", f"O início, 01/12/2026, {DENTRO_DO_ANO}"),
        (
            "2027-09-01",
            "2027-09-30",
            "O período ainda não começou: hoje é 31/08/2027. "
            "Informe um período que já começou, ou nenhuma data para ver o ano.",
        ),
    ],
)
def test_o_periodo_recusado_diz_qual_data_corrigir(inicio: object, fim: object, mensagem: str) -> None:
    assert mensagem_da_recusa(lambda: validacao.periodo_informado(inicio, fim, 2027, HOJE)) == mensagem
