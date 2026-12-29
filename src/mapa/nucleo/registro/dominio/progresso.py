"""O valor atual e o progresso de uma métrica, calculados dos registros."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction

from mapa.nucleo.plano.dominio.plano import Metrica
from mapa.nucleo.plano.dominio.validacao import CONTAGEM


@dataclass(frozen=True)
class Registro:
    """Um valor que a pessoa informou."""

    id: int
    data: date
    valor: Decimal


@dataclass(frozen=True)
class Progresso:
    """O valor atual de uma métrica e a fração cumprida, de 0 a 1."""

    atual: Decimal | None
    progresso: Fraction


def _ordem(registro: Registro) -> tuple[date, int]:
    return registro.data, registro.id


def _fracao_entre_zero_e_um(fracao: Fraction) -> Fraction:
    return min(max(fracao, Fraction(0)), Fraction(1))


def _alcancou(valor: Decimal, alvo: Decimal, direcao: str | None) -> bool:
    return valor >= alvo if direcao == "maior" else valor <= alvo


def calcular(registros: Sequence[Registro], metrica: Metrica, tipo: str, direcao: str | None) -> Progresso:
    """O progresso da métrica, dados todos os registros do indicador, de qualquer data."""
    no_periodo = [registro for registro in registros if metrica.inicio <= registro.data <= metrica.fim]
    if tipo == CONTAGEM:
        soma = sum((registro.valor for registro in no_periodo), Decimal(0))
        return Progresso(soma, _fracao_entre_zero_e_um(Fraction(soma) / Fraction(metrica.valor)))
    if not no_periodo:
        return Progresso(None, Fraction(0))
    atual = max(no_periodo, key=_ordem).valor
    if _alcancou(atual, metrica.valor, direcao):
        return Progresso(atual, Fraction(1))
    anteriores = [registro for registro in registros if registro.data < metrica.inicio]
    partida = max(anteriores, key=_ordem) if anteriores else min(no_periodo, key=_ordem)
    if _alcancou(partida.valor, metrica.valor, direcao):
        return Progresso(atual, Fraction(0))
    inicio = Fraction(partida.valor)
    percorrido = (Fraction(atual) - inicio) / (Fraction(metrica.valor) - inicio)
    return Progresso(atual, _fracao_entre_zero_e_um(percorrido))


def texto_do_progresso(progresso: Fraction) -> str:
    """O progresso em porcentagem, com duas casas cortadas em direção ao zero: o quase não vira 100%."""
    em_centesimos = int(progresso * 10_000)
    sinal = "-" if em_centesimos < 0 else ""
    inteiro, centesimos = divmod(abs(em_centesimos), 100)
    return sinal + f"{inteiro},{centesimos:02}".rstrip("0").rstrip(",") + "%"
