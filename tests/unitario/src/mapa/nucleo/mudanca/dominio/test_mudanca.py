"""O motivo da mudança e o que mudou entre o antes e o depois."""

from decimal import Decimal

import pytest

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.mudanca.dominio import mudanca

SEM_MOTIVO = "O plano 1 está valendo, e toda mudança precisa de um motivo."


@pytest.mark.parametrize("informado", [None, "", "  \n ", 5])
def test_motivo_ausente_e_pedido(informado: object) -> None:
    with pytest.raises(ErroDoMapa) as recusa:
        mudanca.motivo(informado, 1)

    assert recusa.value.o_que_faltou == SEM_MOTIVO
    assert recusa.value.como_corrigir == "Informe o campo motivo."


def test_motivo_vale_sem_os_espacos_das_pontas_e_ate_o_limite() -> None:
    assert mudanca.motivo(f"  {'a' * 1000}  ", 1) == "a" * 1000


def test_motivo_longo_demais_e_recusado() -> None:
    longo = "a" * 1001

    with pytest.raises(ErroDoMapa) as recusa:
        mudanca.motivo(longo, 1)

    assert recusa.value.o_que_faltou == "O motivo tem 1.001 caracteres, e o limite é 1.000."
    assert recusa.value.como_corrigir == "Use um motivo mais curto."


def test_so_os_campos_que_mudaram_ficam_no_antes_e_no_depois() -> None:
    antes: mudanca.Campos = {"nome": "Cafés", "descricao": "Cafés tomados"}
    depois: mudanca.Campos = {"nome": "Cafés com colegas", "descricao": "Cafés tomados"}

    assert mudanca.o_que_mudou(antes, depois, "no indicador 1") == (
        {"nome": "Cafés"},
        {"nome": "Cafés com colegas"},
    )


def test_linha_que_ganha_o_primeiro_peso_mudou() -> None:
    antes: mudanca.Campos = {"1": Decimal(100), "2": None}
    depois: mudanca.Campos = {"1": Decimal(60), "2": Decimal(40)}

    assert mudanca.o_que_mudou(antes, depois, "nos pesos das linhas") == (antes, depois)


def test_correcao_que_nao_muda_nada_e_recusada() -> None:
    campos: mudanca.Campos = {"valor": Decimal(12)}
    iguais: mudanca.Campos = {"valor": Decimal("12.0")}

    with pytest.raises(ErroDoMapa) as recusa:
        mudanca.o_que_mudou(campos, iguais, "na métrica 2")

    assert recusa.value.o_que_faltou == "A correção não muda nada na métrica 2."
    assert recusa.value.como_corrigir == "Confira os valores."
