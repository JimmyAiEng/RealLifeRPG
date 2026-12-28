"""O plano e os itens, o estado dele e o que falta para concluir."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from fractions import Fraction

EM_MONTAGEM = "em montagem"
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
    """O que se quer alcançar numa linha."""

    id: int
    nome: str
    descricao: str
    indicadores: list[Indicador] = field(default_factory=list)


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


def estado(ano: int, hoje: date) -> str:
    """Em montagem até o fim do ano do plano, e encerrado depois."""
    return ENCERRADO if ano < hoje.year else EM_MONTAGEM


def _pesos_completos(linhas: list[Linha]) -> bool:
    pesos = [linha.peso for linha in linhas]
    return None not in pesos and sum(filter(None, pesos)) == TOTAL_DOS_PESOS


def o_que_falta(plano: Plano) -> list[str]:
    """O que impede o plano de ser concluído."""
    sem_metrica = [
        f"O indicador {indicador.id}, {indicador.nome}, não tem métrica. "
        "Defina uma métrica ou remova o indicador."
        for linha in plano.linhas
        for objetivo in linha.objetivos
        for indicador in objetivo.indicadores
        if not indicador.metricas
    ]
    sem_pesos = [] if _pesos_completos(plano.linhas) else ["Definir os pesos das linhas."]
    return sem_metrica + sem_pesos
