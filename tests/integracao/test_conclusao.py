"""Conclusão do plano com o banco real."""

from collections.abc import Callable
from pathlib import Path

import pytest

from mapa.nucleo.banco import preparar_banco, revisao_atual, transacao_de_leitura
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.mudanca.aplicacao import mudar
from mapa.nucleo.plano.aplicacao import conclusao, consulta, montagem

MONTAGEM_TERMINOU = "O plano 1 já foi concluído, e a montagem terminou. Use ver_plano para consultá-lo."
FALTA_O_MOTIVO = "O plano 1 está valendo, e toda mudança precisa de um motivo. Informe o campo motivo."


def fixar_data(monkeypatch: pytest.MonkeyPatch, data: str) -> None:
    monkeypatch.setenv("MAPA_AGORA", f"{data}T12:00:00-03:00")


@pytest.fixture(autouse=True)
def banco_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    fixar_data(monkeypatch, "2026-12-29")
    preparar_banco()


ENCERRADO = (
    "O plano 1, de 2027, foi encerrado no fim do ano e só pode ser consultado. "
    "Inicie um plano para o ano atual."
)
COMANDOS_DE_MUDANCA: list[Callable[[], object]] = [
    lambda: mudar.definir_objetivo(1, "Outro", "Outro"),
    lambda: mudar.definir_indicador(1, "Outro", "Outro", "contagem", None, None),
    lambda: mudar.definir_metrica(1, "2027-07-01", "2027-12-31", 3),
    lambda: mudar.corrigir_item("linha", 1, {"nome": "Outro"}),
    lambda: mudar.remover_item("indicador", 1),
]
COMANDOS_DE_MONTAGEM: list[Callable[[], object]] = [
    lambda: conclusao.concluir_plano(1),
    *COMANDOS_DE_MUDANCA,
]


def criar_plano_completo(ano: int = 2027) -> int:
    plano = montagem.iniciar_plano(ano)
    linha = mudar.definir_linha(plano, "Carreira", "Desenvolvimento da carreira")
    objetivo = mudar.definir_objetivo(linha, "Aumentar networking", "Conhecer pessoas")
    indicador = mudar.definir_indicador(objetivo, "Cafés", "Cafés tomados", "contagem", None, None)
    mudar.definir_metrica(indicador, f"{ano}-01-01", f"{ano}-06-30", 12)
    mudar.definir_pesos(plano, {str(linha): 100})
    return plano


def mensagem_da_recusa(comando: Callable[[], object]) -> str:
    with pytest.raises(ErroDoMapa) as recusa:
        comando()
    return f"{recusa.value.o_que_faltou} {recusa.value.como_corrigir}"


def falta_para_concluir() -> list[str]:
    with pytest.raises(conclusao.PlanoIncompleto) as recusa:
        conclusao.concluir_plano(1)
    return recusa.value.falta


def revisao() -> int:
    with transacao_de_leitura() as conexao:
        return revisao_atual(conexao)


def test_plano_sem_linhas_nao_conclui() -> None:
    montagem.iniciar_plano(2027)

    assert falta_para_concluir() == [
        "O plano 1 não tem linha. Defina uma linha.",
        "Definir os pesos das linhas.",
    ]
    assert consulta.ver_plano(1)["estado"] == "em montagem"


def test_item_sem_item_abaixo_impede_a_conclusao() -> None:
    montagem.iniciar_plano(2027)
    mudar.definir_linha(1, "Carreira", "Desenvolvimento da carreira")
    mudar.definir_linha(1, "Pessoal", "Qualidade de vida")
    mudar.definir_objetivo(2, "Ter lazer", "Descansar")
    mudar.definir_pesos(1, {"1": 50, "2": 50})
    antes = revisao()

    assert falta_para_concluir() == [
        "A linha 1, Carreira, não tem objetivo. Defina um objetivo ou remova a linha.",
        "O objetivo 1, Ter lazer, não tem indicador. Defina um indicador ou remova o objetivo.",
    ]
    assert revisao() == antes


def test_metrica_que_termina_hoje_nao_esta_encerrada(monkeypatch: pytest.MonkeyPatch) -> None:
    criar_plano_completo()
    fixar_data(monkeypatch, "2027-06-30")

    assert conclusao.concluir_plano(1) == {"id": 1, "metricas_encerradas": []}
    assert consulta.ver_plano(1)["estado"] == "valendo"


def test_plano_concluido_nao_conclui_de_novo() -> None:
    criar_plano_completo()
    conclusao.concluir_plano(1)
    antes = revisao()

    assert mensagem_da_recusa(lambda: conclusao.concluir_plano(1)) == MONTAGEM_TERMINOU
    assert revisao() == antes


@pytest.mark.parametrize("comando", COMANDOS_DE_MUDANCA)
def test_plano_concluido_so_muda_com_motivo(comando: Callable[[], object]) -> None:
    criar_plano_completo()
    conclusao.concluir_plano(1)
    antes = revisao()

    assert mensagem_da_recusa(comando) == FALTA_O_MOTIVO
    assert revisao() == antes


@pytest.mark.parametrize("concluido", [False, True])
@pytest.mark.parametrize("comando", COMANDOS_DE_MONTAGEM)
def test_plano_encerrado_nao_muda(
    monkeypatch: pytest.MonkeyPatch, comando: Callable[[], object], concluido: bool
) -> None:
    criar_plano_completo()
    if concluido:
        conclusao.concluir_plano(1)
    fixar_data(monkeypatch, "2028-01-01")
    antes = revisao()

    assert mensagem_da_recusa(comando) == ENCERRADO
    assert revisao() == antes


def test_plano_em_montagem_encerrado_nao_bloqueia_o_ano_novo(monkeypatch: pytest.MonkeyPatch) -> None:
    criar_plano_completo()
    fixar_data(monkeypatch, "2028-01-01")

    assert montagem.iniciar_plano(2028) == 2
    assert consulta.ver_plano(1)["estado"] == "encerrado"


def test_o_plano_do_ano_seguinte_so_conclui_depois_da_virada(monkeypatch: pytest.MonkeyPatch) -> None:
    criar_plano_completo()
    conclusao.concluir_plano(1)
    criar_plano_completo(2028)
    fixar_data(monkeypatch, "2027-12-31")
    antes = revisao()

    assert mensagem_da_recusa(lambda: conclusao.concluir_plano(2)) == (
        "O plano 1, de 2027, vale até 31/12/2027, e só um plano vale por vez. "
        "Conclua o plano 2 a partir de 01/01/2028."
    )
    assert revisao() == antes

    fixar_data(monkeypatch, "2028-01-01")

    assert conclusao.concluir_plano(2) == {"id": 2, "metricas_encerradas": []}
    assert consulta.ver_plano(2)["estado"] == "valendo"


def test_o_plano_de_ano_anterior_ao_que_vale_so_pode_ser_removido() -> None:
    criar_plano_completo(2028)
    conclusao.concluir_plano(1)
    criar_plano_completo(2027)
    antes = revisao()

    assert mensagem_da_recusa(lambda: conclusao.concluir_plano(2)) == (
        "O plano 2, de 2027, não pode mais ser concluído, porque o plano 1, de 2028, já vale. "
        "Remova o plano 2."
    )
    assert revisao() == antes

    assert mudar.remover_item("plano", 2)["removidos"]["planos"] == 1


def test_iniciar_o_ano_de_um_plano_concluido() -> None:
    criar_plano_completo()
    conclusao.concluir_plano(1)

    assert mensagem_da_recusa(lambda: montagem.iniciar_plano(2027)) == (
        "O plano de 2027 já foi concluído, com o ID 1. Use ver_plano para consultá-lo."
    )
    assert montagem.iniciar_plano(2028) == 2
