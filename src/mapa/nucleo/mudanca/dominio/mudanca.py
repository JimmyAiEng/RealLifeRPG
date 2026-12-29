"""O que vale para mudar um plano que está valendo e o que o histórico guarda de cada mudança."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.plano import Indicador, Linha, Metrica, Objetivo, Plano
from mapa.nucleo.plano.dominio.validacao import milhar

LIMITE_DO_MOTIVO = 1000
CAMPOS_NO_HISTORICO = {
    "linha": ("nome", "descricao"),
    "objetivo": ("nome", "descricao"),
    "indicador": ("nome", "descricao", "tipo", "unidade", "direcao"),
    "metrica": ("inicio", "fim", "valor"),
}
ONDE = {"linha": "na linha", "objetivo": "no objetivo", "indicador": "no indicador", "metrica": "na métrica"}

Item = Linha | Objetivo | Indicador | Metrica
Campos = dict[str, object]


@dataclass(frozen=True)
class Mudanca:
    """Uma mudança do histórico. Na criação não há `antes`, e na remoção não há `depois`."""

    data: date
    comando: str
    item: str
    antes: Campos | None
    depois: Campos | None
    motivo: str


def motivo(informado: object, plano: int) -> str:
    """O motivo da mudança, sem espaços nas pontas."""
    texto = informado.strip() if isinstance(informado, str) else ""
    if not texto:
        raise ErroDoMapa(
            f"O plano {plano} está valendo, e toda mudança precisa de um motivo.", "Informe o campo motivo."
        )
    if len(texto) > LIMITE_DO_MOTIVO:
        raise ErroDoMapa(
            f"O motivo tem {milhar(len(texto))} caracteres, e o limite é {milhar(LIMITE_DO_MOTIVO)}.",
            "Use um motivo mais curto.",
        )
    return texto


def _itens(plano: Plano) -> Iterator[tuple[str, Item, list[Indicador]]]:
    for linha in plano.linhas:
        yield (
            "linha",
            linha,
            [indicador for objetivo in linha.objetivos for indicador in objetivo.indicadores],
        )
        for objetivo in linha.objetivos:
            yield "objetivo", objetivo, objetivo.indicadores
            for indicador in objetivo.indicadores:
                yield "indicador", indicador, [indicador]
                for metrica in indicador.metricas:
                    yield "metrica", metrica, [indicador]


def achar(plano: Plano, tipo: str, identificador: int) -> tuple[Item, list[Indicador]]:
    """Um item do plano e os indicadores dele: o próprio, o da métrica ou os que estão abaixo."""
    return next(
        (item, indicadores)
        for nivel, item, indicadores in _itens(plano)
        if (nivel, item.id) == (tipo, identificador)
    )


def rotulo(tipo: str, item: Item, indicadores: list[Indicador]) -> str:
    """Como o item aparece no histórico. A métrica leva o nome do indicador dela."""
    if isinstance(item, Metrica):
        return f"métrica {item.id}, de {indicadores[0].nome}"
    return f"{tipo} {item.id}, {item.nome}"


def campos(tipo: str, item: Item) -> Campos:
    """Os campos do item que o histórico guarda."""
    valores = {campo: getattr(item, campo) for campo in CAMPOS_NO_HISTORICO[tipo]}
    return {campo: valor for campo, valor in valores.items() if valor is not None}


def pesos(plano: Plano) -> Campos:
    """O peso de cada linha, ou nada para a que ainda não tem, pelo ID dela."""
    return {str(linha.id): linha.peso for linha in plano.linhas}


def o_que_mudou(antes: Campos, depois: Campos, onde: str) -> tuple[Campos, Campos]:
    """Só os campos que mudaram, como eram e como ficaram."""
    mudados = [campo for campo in antes if antes[campo] != depois[campo]]
    if not mudados:
        raise ErroDoMapa(f"A correção não muda nada {onde}.", "Confira os valores.")
    return {campo: antes[campo] for campo in mudados}, {campo: depois[campo] for campo in mudados}


def exigir_removivel(plano: Plano, tipo: str) -> None:
    """Um plano que está valendo não se remove, nem a única linha dele."""
    if tipo == "plano":
        raise ErroDoMapa(
            f"O plano {plano.id} já foi concluído e não pode ser removido.",
            "Remova só os itens que não quer mais.",
        )
    if tipo == "linha" and len(plano.linhas) == 1:
        unica = plano.linhas[0]
        raise ErroDoMapa(
            f"A linha {unica.id}, {unica.nome}, é a única do plano e não pode ser removida.",
            "Crie outra linha antes.",
        )


def exigir_linhas_com_metrica(plano: Plano) -> None:
    """Os pesos só mudam quando toda linha tem alguma métrica."""
    for linha in plano.linhas:
        if not any(indicador.metricas for objetivo in linha.objetivos for indicador in objetivo.indicadores):
            raise ErroDoMapa(
                f"A linha {linha.id}, {linha.nome}, ainda não tem métrica.",
                "Complete ou remova a linha antes de definir os pesos.",
            )
