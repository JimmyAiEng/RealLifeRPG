"""As ferramentas que a IA usa para montar o plano. Só traduzem a entrada e a saída."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from fractions import Fraction
from typing import Annotated, Any

from mcp.server import MCPServer
from pydantic import WithJsonSchema

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.aplicacao import conclusao, consulta, montagem

Inteiro = Annotated[Any, WithJsonSchema({"type": "integer"})]
Numero = Annotated[Any, WithJsonSchema({"type": "number"})]
Texto = Annotated[Any, WithJsonSchema({"type": "string"})]
Data = Annotated[Any, WithJsonSchema({"type": "string", "format": "date"})]
Tipo = Annotated[Any, WithJsonSchema({"type": "string", "enum": ["contagem", "medida"]})]
Direcao = Annotated[Any, WithJsonSchema({"type": "string", "enum": ["maior", "menor"]})]
ItemCorrigivel = Annotated[
    Any, WithJsonSchema({"type": "string", "enum": ["linha", "objetivo", "indicador", "metrica"]})
]
ItemRemovivel = Annotated[
    Any, WithJsonSchema({"type": "string", "enum": ["plano", "linha", "objetivo", "indicador", "metrica"]})
]
Pesos = Annotated[Any, WithJsonSchema({"type": "object", "additionalProperties": {"type": "number"}})]

Resposta = dict[str, Any]


def _para_json(valor: object) -> Any:
    if isinstance(valor, dict):
        return {chave: _para_json(item) for chave, item in valor.items() if item is not None}
    if isinstance(valor, list):
        return [_para_json(item) for item in valor]
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, Fraction):
        return _para_json(Decimal(round(valor * 100)).scaleb(-2))
    if isinstance(valor, Decimal):
        return int(valor) if valor == valor.to_integral_value() else float(valor)
    return valor


def _responder(acao: Callable[[], Resposta]) -> Resposta:
    try:
        return {"status": "success", **_para_json(acao())}
    except ErroDoMapa as erro:
        recusa = {"status": "error", "mensagem": f"{erro.o_que_faltou} {erro.como_corrigir}"}
        if isinstance(erro, conclusao.PlanoIncompleto):
            return recusa | {"falta": erro.falta}
        return recusa


def iniciar_plano(ano: Inteiro = None) -> Resposta:
    """Começa o plano de um ano."""
    return _responder(lambda: {"id": montagem.iniciar_plano(ano)})


def definir_linha(plano: Inteiro = None, nome: Texto = None, descricao: Texto = None) -> Resposta:
    """Cria uma linha, uma área da vida, no plano."""
    return _responder(lambda: {"id": montagem.definir_linha(plano, nome, descricao)})


def definir_objetivo(linha: Inteiro = None, nome: Texto = None, descricao: Texto = None) -> Resposta:
    """Cria um objetivo na linha."""
    return _responder(lambda: {"id": montagem.definir_objetivo(linha, nome, descricao)})


def definir_indicador(  # noqa: PLR0913, PLR0917
    objetivo: Inteiro = None,
    nome: Texto = None,
    descricao: Texto = None,
    tipo: Tipo = None,
    unidade: Texto = None,
    direcao: Direcao = None,
) -> Resposta:
    """Cria um indicador no objetivo. Unidade e direção são só da medida."""
    return _responder(
        lambda: {"id": montagem.definir_indicador(objetivo, nome, descricao, tipo, unidade, direcao)}
    )


def definir_metrica(
    indicador: Inteiro = None, inicio: Data = None, fim: Data = None, valor: Numero = None
) -> Resposta:
    """Cria a meta de um período no indicador, com datas AAAA-MM-DD."""
    return _responder(lambda: {"id": montagem.definir_metrica(indicador, inicio, fim, valor)})


def definir_pesos(plano: Inteiro = None, pesos: Pesos = None) -> Resposta:
    """Define de uma vez o peso de todas as linhas, pelo ID delas, em % e somando 100."""
    return _responder(lambda: {"id": montagem.definir_pesos(plano, pesos)})


def corrigir_item(  # noqa: PLR0913, PLR0917
    tipo: ItemCorrigivel = None,
    id: Inteiro = None,  # noqa: A002
    nome: Texto = None,
    descricao: Texto = None,
    unidade: Texto = None,
    direcao: Direcao = None,
    inicio: Data = None,
    fim: Data = None,
    valor: Numero = None,
) -> Resposta:
    """Corrige os campos informados de um item. O tipo de um indicador não muda."""
    informados = {
        "nome": nome,
        "descricao": descricao,
        "unidade": unidade,
        "direcao": direcao,
        "inicio": inicio,
        "fim": fim,
        "valor": valor,
    }
    return _responder(lambda: {"id": montagem.corrigir_item(tipo, id, informados)})


def remover_item(tipo: ItemRemovivel = None, id: Inteiro = None) -> Resposta:  # noqa: A002
    """Remove um item e tudo o que está abaixo dele, sem como desfazer."""
    return _responder(lambda: {"removidos": montagem.remover_item(tipo, id)})


def ver_plano(plano: Inteiro = None) -> Resposta:
    """Mostra o plano com os IDs de todos os itens e o que falta."""
    return _responder(lambda: consulta.ver_plano(plano))


def concluir_plano(plano: Inteiro = None) -> Resposta:
    """Põe o plano completo para valer. Depois disso ele não muda mais."""
    return _responder(lambda: conclusao.concluir_plano(plano))


def registrar_ferramentas(servidor: MCPServer) -> None:
    """Põe as ferramentas de montagem no servidor."""
    for ferramenta in (
        iniciar_plano,
        definir_linha,
        definir_objetivo,
        definir_indicador,
        definir_metrica,
        definir_pesos,
        corrigir_item,
        remover_item,
        ver_plano,
        concluir_plano,
    ):
        servidor.add_tool(ferramenta)
