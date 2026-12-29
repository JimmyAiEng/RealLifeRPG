"""Inicia o plano, define os pesos e cria, corrige e remove os itens dele."""

import sqlite3
from datetime import date
from typing import cast

from mapa.nucleo.banco import transacao_de_escrita
from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio import pesos, validacao
from mapa.nucleo.plano.dominio.plano import EM_MONTAGEM, estado, exigir_aberto, exigir_montagem
from mapa.nucleo.plano.infraestrutura import repositorio
from mapa.nucleo.relogio import hoje

ITEM_INEXISTENTE = {
    "plano": ("O plano {} não existe.", "Crie o plano"),
    "linha": ("A linha {} não existe.", "Crie a linha"),
    "objetivo": ("O objetivo {} não existe.", "Crie o objetivo"),
    "indicador": ("O indicador {} não existe.", "Crie o indicador"),
    "metrica": ("A métrica {} não existe.", "Crie a métrica"),
}
NOME_REPETIDO = {
    "linha": ("O plano {} já tem a linha", "a linha"),
    "objetivo": ("A linha {} já tem o objetivo", "o objetivo"),
    "indicador": ("O objetivo {} já tem o indicador", "o indicador"),
}


def nao_existe(item: str, identificador: int) -> ErroDoMapa:
    """A recusa de um ID que não é de nenhum item."""
    o_que_faltou, criar = ITEM_INEXISTENTE[item]
    return ErroDoMapa(o_que_faltou.format(identificador), f"{criar} ou informe um ID existente.")


def _plano_do_item(conexao: sqlite3.Connection, item: str, identificador: int) -> tuple[int, int, bool]:
    encontrado = repositorio.plano_do_item(conexao, item, identificador)
    if encontrado is None:
        raise nao_existe(item, identificador)
    return encontrado


def _exigir_item_aberto(conexao: sqlite3.Connection, item: str, identificador: int) -> bool:
    """Recusa o item que não existe ou de plano encerrado, e diz se o plano foi concluído."""
    plano, ano, concluido = _plano_do_item(conexao, item, identificador)
    exigir_aberto(plano, ano, hoje())
    return concluido


def _id_aberto(conexao: sqlite3.Connection, valor: object, item: str, campo: str | None = None) -> int:
    identificador = validacao.identificador(valor, item, campo)
    _exigir_item_aberto(conexao, item, identificador)
    return identificador


def id_em_montagem(conexao: sqlite3.Connection, valor: object, item: str) -> int:
    """O ID informado de um item que existe e cujo plano está em montagem."""
    identificador = validacao.identificador(valor, item)
    plano, ano, concluido = _plano_do_item(conexao, item, identificador)
    exigir_montagem(plano, ano, hoje(), concluido)
    return identificador


def _nome_livre(
    conexao: sqlite3.Connection,
    item: str,
    id_do_item_acima: int,
    informado: object,
    proprio: int | None = None,
) -> str:
    nome = validacao.nome(informado)
    for identificador, existente in repositorio.nomes_abaixo_de(conexao, item, id_do_item_acima):
        if identificador != proprio and existente.strip().casefold() == nome.casefold():
            ja_tem, o_item = NOME_REPETIDO[item]
            raise ErroDoMapa(
                f"{ja_tem.format(id_do_item_acima)} {existente}, com o ID {identificador}.",
                f"Use outro nome ou corrija {o_item} {identificador}.",
            )
    return nome


def _periodo_livre(
    conexao: sqlite3.Connection, indicador: int, inicio: date, fim: date, propria: int | None = None
) -> None:
    repetida = repositorio.metrica_do_periodo(conexao, indicador, inicio, fim)
    if repetida not in (None, propria):
        raise ErroDoMapa(
            f"O indicador {indicador} já tem uma métrica de "
            f"{validacao.data_por_extenso(inicio)} a {validacao.data_por_extenso(fim)}, "
            f"com o ID {repetida}.",
            f"Corrija a métrica {repetida} ou use outro período.",
        )


def iniciar_plano(ano: object) -> int:
    """Começa o plano de um ano, se não houver outro em montagem."""
    with transacao_de_escrita() as conexao:
        data_de_hoje = hoje()
        ano_do_plano = validacao.ano(ano, data_de_hoje.year)
        for identificador, ano_existente, concluido in repositorio.planos(conexao):
            if concluido and ano_existente == ano_do_plano:
                raise ErroDoMapa(
                    f"O plano de {ano_existente} já foi concluído, com o ID {identificador}.",
                    "Use ver_plano para consultá-lo.",
                )
            if estado(ano_existente, data_de_hoje, concluido) == EM_MONTAGEM:
                como_corrigir = (
                    "Use ver_plano para continuar."
                    if ano_existente == ano_do_plano
                    else "Conclua ou remova esse plano antes de iniciar outro."
                )
                raise ErroDoMapa(
                    f"O plano de {ano_existente} já está em montagem, com o ID {identificador}.",
                    como_corrigir,
                )
        return repositorio.inserir_plano(conexao, ano_do_plano)


def definir_linha(conexao: sqlite3.Connection, plano: object, nome: object, descricao: object) -> int:
    """Cria uma linha no plano."""
    id_do_plano = _id_aberto(conexao, plano, "plano")
    return repositorio.inserir_linha(
        conexao,
        id_do_plano,
        _nome_livre(conexao, "linha", id_do_plano, nome),
        validacao.descricao(descricao),
    )


def definir_objetivo(
    conexao: sqlite3.Connection, linha: object, leva_a: object, nome: object, descricao: object
) -> int:
    """Cria um objetivo na linha ou um intermediário, que fica na linha do objetivo a que leva."""
    validacao.exigir_linha_ou_objetivo(linha, leva_a)
    if leva_a is None:
        id_do_destino = None
        id_da_linha = _id_aberto(conexao, linha, "linha")
    else:
        id_do_destino = _id_aberto(conexao, leva_a, "objetivo", "leva_a")
        id_da_linha = repositorio.item_acima(conexao, "objetivo", id_do_destino)
    return repositorio.inserir_objetivo(
        conexao,
        id_da_linha,
        id_do_destino,
        _nome_livre(conexao, "objetivo", id_da_linha, nome),
        validacao.descricao(descricao),
    )


def definir_indicador(  # noqa: PLR0913, PLR0917
    conexao: sqlite3.Connection,
    objetivo: object,
    nome: object,
    descricao: object,
    tipo: object,
    unidade: object,
    direcao: object,
) -> int:
    """Cria um indicador no objetivo. Só a medida tem unidade e direção."""
    id_do_objetivo = _id_aberto(conexao, objetivo, "objetivo")
    nome_aceito = _nome_livre(conexao, "indicador", id_do_objetivo, nome)
    descricao_aceita = validacao.descricao(descricao)
    tipo_aceito = validacao.tipo(tipo)
    if tipo_aceito == validacao.CONTAGEM:
        validacao.recusar_campo_de_medida(unidade, "unidade", "unidade")
        validacao.recusar_campo_de_medida(direcao, "direcao", "direção")
        direcao_aceita = unidade_aceita = None
    else:
        direcao_aceita = validacao.direcao(direcao)
        unidade_aceita = validacao.unidade(unidade)
    return repositorio.inserir_indicador(
        conexao,
        id_do_objetivo,
        nome_aceito,
        descricao_aceita,
        tipo_aceito,
        unidade_aceita,
        direcao_aceita,
    )


def definir_metrica(
    conexao: sqlite3.Connection, indicador: object, inicio: object, fim: object, valor: object
) -> int:
    """Cria a meta de um período no indicador."""
    id_do_indicador = _id_aberto(conexao, indicador, "indicador")
    tipo, ano = cast("tuple[str, int]", repositorio.indicador_e_ano(conexao, id_do_indicador))
    primeiro_dia, ultimo_dia = validacao.periodo(inicio, fim, ano)
    meta = validacao.valor(valor, tipo)
    _periodo_livre(conexao, id_do_indicador, primeiro_dia, ultimo_dia)
    return repositorio.inserir_metrica(conexao, id_do_indicador, primeiro_dia, ultimo_dia, meta)


def definir_pesos(conexao: sqlite3.Connection, plano: object, informados: object) -> int:
    """Grava de uma vez o peso de todas as linhas do plano, ou nenhum."""
    id_do_plano = _id_aberto(conexao, plano, "plano")
    linhas = dict(repositorio.nomes_abaixo_de(conexao, "linha", id_do_plano))
    repositorio.gravar_pesos(conexao, pesos.conferir(informados, id_do_plano, linhas))
    return id_do_plano


def _item_existente(
    conexao: sqlite3.Connection, tipo: object, informado: object, aceitos: tuple[str, ...]
) -> tuple[str, int, bool]:
    item = validacao.tipo_de_item(tipo, aceitos)
    identificador = validacao.identificador(informado, item, "id")
    return item, identificador, _exigir_item_aberto(conexao, item, identificador)


def _corrigir_metrica(conexao: sqlite3.Connection, identificador: int, campos: dict[str, object]) -> None:
    indicador, inicio, fim = repositorio.metrica_gravada(conexao, identificador)
    tipo, ano = cast("tuple[str, int]", repositorio.indicador_e_ano(conexao, indicador))
    primeiro_dia, ultimo_dia = validacao.periodo(campos.get("inicio", inicio), campos.get("fim", fim), ano)
    meta = validacao.valor(campos["valor"], tipo) if "valor" in campos else None
    _periodo_livre(conexao, indicador, primeiro_dia, ultimo_dia, identificador)
    repositorio.atualizar_metrica(conexao, identificador, primeiro_dia, ultimo_dia, meta)


def _campos_de_medida(
    conexao: sqlite3.Connection, indicador: int, campos: dict[str, object]
) -> dict[str, str]:
    tipo, _ = cast("tuple[str, int]", repositorio.indicador_e_ano(conexao, indicador))
    if tipo == validacao.CONTAGEM:
        validacao.recusar_campo_de_medida(campos.get("unidade"), "unidade", "unidade")
        validacao.recusar_campo_de_medida(campos.get("direcao"), "direcao", "direção")
    validadores = {"direcao": validacao.direcao, "unidade": validacao.unidade}
    return {campo: validar(campos[campo]) for campo, validar in validadores.items() if campo in campos}


def _corrigir_item_com_nome(
    conexao: sqlite3.Connection, item: str, identificador: int, campos: dict[str, object]
) -> None:
    valores: dict[str, str | None] = dict.fromkeys(validacao.CAMPOS_DO_ITEM[item])
    if "nome" in campos:
        acima = repositorio.item_acima(conexao, item, identificador)
        valores["nome"] = _nome_livre(conexao, item, acima, campos["nome"], identificador)
    if "descricao" in campos:
        valores["descricao"] = validacao.descricao(campos["descricao"])
    if item == "indicador":
        valores |= _campos_de_medida(conexao, identificador, campos)
    repositorio.atualizar(conexao, item, identificador, valores)


def corrigir_item(
    conexao: sqlite3.Connection, tipo: object, identificador: object, informados: dict[str, object]
) -> int:
    """Muda os campos informados de um item, com as regras da criação. Campo nulo não foi informado."""
    item, id_do_item, _ = _item_existente(conexao, tipo, identificador, validacao.ITENS_CORRIGIVEIS)
    campos = validacao.campos_da_correcao(item, informados)
    if item == "metrica":
        _corrigir_metrica(conexao, id_do_item, campos)
    else:
        _corrigir_item_com_nome(conexao, item, id_do_item, campos)
    return id_do_item


def remover_item(conexao: sqlite3.Connection, tipo: object, identificador: object) -> dict[str, int]:
    """Tira o item e o que está abaixo dele. A contagem de planos só aparece ao remover um plano.

    Na montagem, apaga. Em plano concluído, só marca como removido.
    """
    item, id_do_item, concluido = _item_existente(conexao, tipo, identificador, validacao.ITENS_REMOVIVEIS)
    removidos = repositorio.remover(conexao, item, id_do_item, hoje() if concluido else None)
    if item != "plano":
        del removidos["planos"]
    return removidos
