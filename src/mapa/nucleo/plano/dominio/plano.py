"""O plano e os itens, o estado dele e o que falta para concluir."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from fractions import Fraction

from mapa.nucleo.erros import ErroDoMapa

EM_MONTAGEM = "em montagem"
VALENDO = "valendo"
ENCERRADO = "encerrado"
TOTAL_DOS_PESOS = Decimal(100)


@dataclass(frozen=True)
class Metrica:
    """A meta de um período."""

    id: int
    inicio: date
    fim: date
    valor: Decimal
    peso: Fraction | None = None


@dataclass(frozen=True)
class Indicador:
    """O que se mede para um objetivo."""

    id: int
    nome: str
    descricao: str
    tipo: str
    unidade: str | None
    direcao: str | None
    metricas: list[Metrica] = field(default_factory=list)
    peso: Fraction | None = None


@dataclass(frozen=True)
class Objetivo:
    """O que se quer alcançar numa linha. Os intermediários são as etapas que levam a ele."""

    id: int
    nome: str
    descricao: str
    indicadores: list[Indicador] = field(default_factory=list)
    intermediarios: list["Objetivo"] = field(default_factory=list)


@dataclass(frozen=True)
class Linha:
    """Uma área da vida que o plano desenvolve."""

    id: int
    nome: str
    descricao: str
    objetivos: list[Objetivo] = field(default_factory=list)
    peso: Decimal | None = None


@dataclass(frozen=True)
class Plano:
    """O plano de um ano, com tudo o que está nele."""

    id: int
    ano: int
    linhas: list[Linha]


def com_intermediarios(objetivos: Iterable[Objetivo]) -> list[Objetivo]:
    """Os objetivos, cada um seguido dos intermediários que levam a ele, em todos os níveis."""
    encontrados = []
    pendentes = [*objetivos][::-1]
    while pendentes:
        objetivo = pendentes.pop()
        encontrados.append(objetivo)
        pendentes.extend(reversed(objetivo.intermediarios))
    return encontrados


def indicadores_dos(objetivos: Iterable[Objetivo]) -> list[Indicador]:
    """Os indicadores dos objetivos e dos intermediários deles."""
    return [indicador for objetivo in com_intermediarios(objetivos) for indicador in objetivo.indicadores]


def estado(ano: int, hoje: date, concluido: bool) -> str:
    """Em montagem ou valendo até o fim do ano do plano, e encerrado depois."""
    if ano < hoje.year:
        return ENCERRADO
    return VALENDO if concluido else EM_MONTAGEM


def exigir_aberto(plano: int, ano: int, hoje: date) -> None:
    """Recusa mudar um plano encerrado."""
    if estado(ano, hoje, concluido=False) == ENCERRADO:
        raise ErroDoMapa(
            f"O plano {plano}, de {ano}, foi encerrado no fim do ano e só pode ser consultado.",
            "Inicie um plano para o ano atual.",
        )


def exigir_montagem(plano: int, ano: int, hoje: date, concluido: bool) -> None:
    """Recusa mudar um plano encerrado ou concluído."""
    exigir_aberto(plano, ano, hoje)
    if estado(ano, hoje, concluido) == VALENDO:
        raise ErroDoMapa(
            f"O plano {plano} já foi concluído, e a montagem terminou.", "Use ver_plano para consultá-lo."
        )


def exigir_nenhum_valendo(plano: int, planos: list[tuple[int, int, bool]], hoje: date) -> None:
    """Recusa concluir um plano enquanto outro vale. Cada item de `planos` é ID, ano e concluído."""
    anos = {identificador: ano for identificador, ano, _ in planos}
    for outro, ano, concluido in planos:
        if estado(ano, hoje, concluido) == VALENDO:
            if anos[plano] < ano:
                raise ErroDoMapa(
                    f"O plano {plano}, de {anos[plano]}, não pode mais ser concluído, "
                    f"porque o plano {outro}, de {ano}, já vale.",
                    f"Remova o plano {plano}.",
                )
            raise ErroDoMapa(
                f"O plano {outro}, de {ano}, vale até 31/12/{ano}, e só um plano vale por vez.",
                f"Conclua o plano {plano} a partir de 01/01/{ano + 1}.",
            )


def metricas_encerradas(plano: Plano, hoje: date) -> list[int]:
    """Os IDs das métricas cujo período já terminou."""
    return sorted(
        metrica.id
        for linha in plano.linhas
        for indicador in indicadores_dos(linha.objetivos)
        for metrica in indicador.metricas
        if metrica.fim < hoje
    )


def _pesos_completos(linhas: list[Linha]) -> bool:
    pesos = [linha.peso for linha in linhas]
    return None not in pesos and sum(filter(None, pesos)) == TOTAL_DOS_PESOS


Falta = tuple[str, int, str]


def _itens_sem_item_abaixo(plano: Plano) -> list[Falta]:
    if not plano.linhas:
        return [("plano", plano.id, f"O plano {plano.id} não tem linha. Defina uma linha.")]
    objetivos = [objetivo for linha in plano.linhas for objetivo in com_intermediarios(linha.objetivos)]
    sem_objetivo = [
        (
            "linha",
            linha.id,
            f"A linha {linha.id}, {linha.nome}, não tem objetivo. Defina um objetivo ou remova a linha.",
        )
        for linha in plano.linhas
        if not linha.objetivos
    ]
    sem_indicador = [
        (
            "objetivo",
            objetivo.id,
            f"O objetivo {objetivo.id}, {objetivo.nome}, não tem indicador. "
            "Defina um indicador ou remova o objetivo.",
        )
        for objetivo in objetivos
        if not objetivo.indicadores
    ]
    sem_metrica = [
        (
            "indicador",
            indicador.id,
            f"O indicador {indicador.id}, {indicador.nome}, não tem métrica. "
            "Defina uma métrica ou remova o indicador.",
        )
        for objetivo in objetivos
        for indicador in objetivo.indicadores
        if not indicador.metricas
    ]
    return sem_objetivo + sem_indicador + sem_metrica


def faltas_por_item(plano: Plano) -> list[Falta]:
    """O tipo do item, o ID dele e a mensagem de cada coisa que falta, os pesos por último."""
    sem_pesos = (
        [] if _pesos_completos(plano.linhas) else [("plano", plano.id, "Definir os pesos das linhas.")]
    )
    return _itens_sem_item_abaixo(plano) + sem_pesos


def o_que_falta(plano: Plano) -> list[str]:
    """O que impede o plano de ser concluído: os itens primeiro, os pesos por último."""
    return [mensagem for *_, mensagem in faltas_por_item(plano)]
