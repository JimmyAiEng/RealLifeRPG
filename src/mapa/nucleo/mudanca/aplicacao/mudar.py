"""Cria, corrige e remove os itens do plano e define os pesos, cada comando em uma transação."""

from mapa.nucleo.banco import transacao_de_escrita
from mapa.nucleo.plano.aplicacao import montagem


def definir_linha(plano: object, nome: object, descricao: object) -> int:
    """Cria uma linha no plano."""
    with transacao_de_escrita() as conexao:
        return montagem.definir_linha(conexao, plano, nome, descricao)


def definir_objetivo(linha: object, nome: object, descricao: object) -> int:
    """Cria um objetivo na linha."""
    with transacao_de_escrita() as conexao:
        return montagem.definir_objetivo(conexao, linha, nome, descricao)


def definir_indicador(  # noqa: PLR0913, PLR0917
    objetivo: object, nome: object, descricao: object, tipo: object, unidade: object, direcao: object
) -> int:
    """Cria um indicador no objetivo."""
    with transacao_de_escrita() as conexao:
        return montagem.definir_indicador(conexao, objetivo, nome, descricao, tipo, unidade, direcao)


def definir_metrica(indicador: object, inicio: object, fim: object, valor: object) -> int:
    """Cria a meta de um período no indicador."""
    with transacao_de_escrita() as conexao:
        return montagem.definir_metrica(conexao, indicador, inicio, fim, valor)


def definir_pesos(plano: object, informados: object) -> dict[str, int]:
    """Grava de uma vez o peso de todas as linhas do plano."""
    with transacao_de_escrita() as conexao:
        return {"id": montagem.definir_pesos(conexao, plano, informados)}


def corrigir_item(tipo: object, identificador: object, informados: dict[str, object]) -> dict[str, int]:
    """Muda os campos informados de um item."""
    with transacao_de_escrita() as conexao:
        return {"id": montagem.corrigir_item(conexao, tipo, identificador, informados)}


def remover_item(tipo: object, identificador: object) -> dict[str, dict[str, int]]:
    """Remove o item e o que está abaixo dele."""
    with transacao_de_escrita() as conexao:
        return {"removidos": montagem.remover_item(conexao, tipo, identificador)}
