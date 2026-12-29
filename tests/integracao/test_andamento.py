"""Andamento com o banco real."""

from pathlib import Path

import pytest

from mapa.nucleo.andamento.aplicacao import consulta
from mapa.nucleo.banco import preparar_banco, revisao_atual, transacao_de_leitura
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.mudanca.aplicacao import mudar
from mapa.nucleo.plano.aplicacao import conclusao, montagem
from mapa.nucleo.registro.aplicacao import registrar


def fixar_data(monkeypatch: pytest.MonkeyPatch, data: str) -> None:
    monkeypatch.setenv("MAPA_AGORA", f"{data}T12:00:00-03:00")


@pytest.fixture(autouse=True)
def banco_do_teste(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPA_DADOS", str(tmp_path))
    fixar_data(monkeypatch, "2026-12-29")
    preparar_banco()


def montar_plano(ano: int = 2027) -> int:
    plano = montagem.iniciar_plano(ano)
    linha = mudar.definir_linha(plano, "Carreira", "Desenvolvimento da carreira")
    objetivo = mudar.definir_objetivo(linha, "Aumentar networking", "Conhecer pessoas")
    cafes = mudar.definir_indicador(objetivo, "Cafés", "Cafés tomados", "contagem", None, None)
    mudar.definir_metrica(cafes, f"{ano}-01-01", f"{ano}-06-30", 4)
    mudar.definir_pesos(plano, {str(linha): 100})
    return plano


def recusa(plano: object = None) -> str:
    with pytest.raises(ErroDoMapa) as erro:
        consulta.ver_andamento(plano, None, None)
    return f"{erro.value.o_que_faltou} {erro.value.como_corrigir}"


def test_sem_plano_informado_vale_o_que_esta_valendo(monkeypatch: pytest.MonkeyPatch) -> None:
    conclusao.concluir_plano(montar_plano(2027))
    montar_plano(2028)
    fixar_data(monkeypatch, "2027-02-10")
    assert consulta.ver_andamento(None, None, None)["plano"] == 1


def test_plano_em_montagem_tem_precedencia_sobre_o_encerrado(monkeypatch: pytest.MonkeyPatch) -> None:
    conclusao.concluir_plano(montar_plano(2027))
    montar_plano(2028)
    fixar_data(monkeypatch, "2028-02-10")
    assert recusa() == (
        "O plano de 2028 ainda está em montagem, com o ID 2. Conclua o plano antes de ver o andamento."
    )


def test_sem_plano_valendo_indica_o_encerrado_concluido_de_maior_ano(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conclusao.concluir_plano(montar_plano(2027))
    fixar_data(monkeypatch, "2028-01-05")
    conclusao.concluir_plano(montar_plano(2028))
    fixar_data(monkeypatch, "2029-01-05")
    assert recusa() == (
        "Nenhum plano está valendo. "
        "O plano de 2028 foi encerrado: para ver o resultado dele, informe plano=2."
    )


def test_so_com_plano_encerrado_sem_concluir_pede_um_plano_novo(monkeypatch: pytest.MonkeyPatch) -> None:
    montar_plano()
    fixar_data(monkeypatch, "2028-01-05")
    assert recusa() == "Nenhum plano está valendo. Monte um plano com iniciar_plano e conclua a montagem."


def test_itens_removidos_sem_metrica_ou_sem_peso_nao_contam(monkeypatch: pytest.MonkeyPatch) -> None:
    plano = montar_plano()
    conclusao.concluir_plano(plano)
    fixar_data(monkeypatch, "2027-07-10")
    registrar.registrar_valor(1, "2027-03-01", 1, "Um café")
    antes = consulta.ver_andamento(None, None, None)

    removido = mudar.definir_indicador(1, "Eventos", "Eventos", "contagem", None, None, "Teste")
    mudar.definir_metrica(removido, "2027-07-01", "2027-12-31", 2, "Teste")
    registrar.registrar_valor(removido, "2027-07-02", 1, "Um evento")
    mudar.remover_item("indicador", removido, "Teste")
    mudar.definir_indicador(1, "Palestras", "Palestras", "contagem", None, None, "Teste")
    estudos = mudar.definir_linha(plano, "Estudos", "Ler", "Teste")
    objetivo = mudar.definir_objetivo(estudos, "Idioma", "Falar", "Teste")
    aulas = mudar.definir_indicador(objetivo, "Aulas", "Aulas", "contagem", None, None, "Teste")
    mudar.definir_metrica(aulas, "2027-07-01", "2027-12-31", 10, "Teste")
    registrar.registrar_valor(aulas, "2027-07-03", 5, "Aulas")

    assert consulta.ver_andamento(None, None, None) == antes
    assert antes["encerradas"] == {"peso": "100%", "conquistado": "25%"}


def test_consultar_o_andamento_nao_grava(monkeypatch: pytest.MonkeyPatch) -> None:
    conclusao.concluir_plano(montar_plano())
    fixar_data(monkeypatch, "2027-07-10")
    with transacao_de_leitura() as conexao:
        antes = revisao_atual(conexao)
    consulta.ver_andamento(1, "2027-01-01", "2027-06-30")
    with transacao_de_leitura() as conexao:
        assert revisao_atual(conexao) == antes
