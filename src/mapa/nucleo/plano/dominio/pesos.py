"""Confere os pesos das linhas e os divide por igual entre o que está abaixo delas."""

import re
from decimal import Decimal
from fractions import Fraction
from typing import cast

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.plano import (
    TOTAL_DOS_PESOS,
    Indicador,
    Linha,
    Metrica,
    Objetivo,
    Plano,
)

CHAVE_DE_LINHA = re.compile(r"[0-9]{1,19}")


def _linha_da_chave(chave: str, plano: int, linhas: dict[int, str]) -> int:
    if not CHAVE_DE_LINHA.fullmatch(chave):
        raise ErroDoMapa(
            f"A chave {chave} não é um ID de linha.", "Use o ID de cada linha como chave dos pesos."
        )
    linha = int(chave)
    if linha not in linhas:
        raise ErroDoMapa(f"A linha {linha} não é do plano {plano}.", "Informe só linhas desse plano.")
    return linha


def _por_linha(informados: object, plano: int, linhas: dict[int, str]) -> dict[int, object]:
    if informados is None:
        raise ErroDoMapa("Faltam os pesos.", "Informe o campo pesos com o peso de cada linha.")
    if not isinstance(informados, dict):
        raise ErroDoMapa(
            "Os pesos precisam ser pares de linha e peso.", "Informe o ID de cada linha e o peso dela."
        )
    por_linha: dict[int, object] = {}
    for chave, peso in cast("dict[str, object]", informados).items():
        linha = _linha_da_chave(chave, plano, linhas)
        if linha in por_linha:
            raise ErroDoMapa(
                f"A linha {linha} aparece mais de uma vez nos pesos.", "Informe um peso por linha."
            )
        por_linha[linha] = peso
    for linha, nome in sorted(linhas.items()):
        if linha not in por_linha:
            raise ErroDoMapa(f"Falta o peso da linha {linha}, {nome}.", "Informe o peso de todas as linhas.")
    return dict(sorted(por_linha.items()))


def _peso(informado: object, linha: int, nome: str) -> Decimal:
    o_peso = f"O peso da linha {linha}, {nome},"
    nao_e_numero = ErroDoMapa(f"{o_peso} precisa ser um número.", "Informe o peso como número.")
    if isinstance(informado, bool) or not isinstance(informado, int | float):
        raise nao_e_numero
    exato = Decimal(str(informado))
    if not exato.is_finite():
        raise nao_e_numero
    if exato <= 0:
        raise ErroDoMapa(f"{o_peso} precisa ser maior que zero.", "Informe outro peso ou remova a linha.")
    return exato


def _tem_mais_de_uma_casa(peso: Decimal) -> bool:
    return cast("int", peso.normalize().as_tuple().exponent) < -1


def _quais_linhas(linhas: list[int]) -> str:
    if len(linhas) == 1:
        return f"o peso da linha {linhas[0]}"
    return f"os pesos das linhas {', '.join(map(str, linhas[:-1]))} e {linhas[-1]}"


def _porcento(numero: Decimal) -> str:
    return f"{numero.normalize():f}%".replace(".", ",")


def conferir(informados: object, plano: int, linhas: dict[int, str]) -> dict[int, Decimal]:
    """O peso de cada linha do plano, a partir das chaves em texto que a IA envia."""
    conferidos = {
        linha: _peso(informado, linha, linhas[linha])
        for linha, informado in _por_linha(informados, plano, linhas).items()
    }
    com_casas_demais = [linha for linha, peso in conferidos.items() if _tem_mais_de_uma_casa(peso)]
    if com_casas_demais:
        raise ErroDoMapa("O peso aceita até uma casa decimal.", f"Corrija {_quais_linhas(com_casas_demais)}.")
    total = sum(conferidos.values(), Decimal())
    if total != TOTAL_DOS_PESOS:
        diferenca = (
            f"Faltam {_porcento(TOTAL_DOS_PESOS - total)} para chegar a 100%."
            if total < TOTAL_DOS_PESOS
            else f"Sobram {_porcento(total - TOTAL_DOS_PESOS)} acima de 100%."
        )
        raise ErroDoMapa(f"Os pesos somam {_porcento(total)}.", diferenca)
    return conferidos


def _indicador_dividido(indicador: Indicador, peso: Fraction) -> Indicador:
    if not indicador.metricas:
        return indicador
    metricas = [
        Metrica(metrica.id, metrica.inicio, metrica.fim, metrica.valor, peso / len(indicador.metricas))
        for metrica in indicador.metricas
    ]
    return Indicador(
        indicador.id,
        indicador.nome,
        indicador.descricao,
        indicador.tipo,
        indicador.unidade,
        indicador.direcao,
        metricas,
        peso,
    )


def _linha_dividida(linha: Linha) -> Linha:
    quantos_indicadores = sum(
        bool(indicador.metricas) for objetivo in linha.objetivos for indicador in objetivo.indicadores
    )
    if linha.peso is None or not quantos_indicadores:
        return linha
    de_cada_um = Fraction(linha.peso) / quantos_indicadores
    objetivos = [
        Objetivo(
            objetivo.id,
            objetivo.nome,
            objetivo.descricao,
            [_indicador_dividido(indicador, de_cada_um) for indicador in objetivo.indicadores],
        )
        for objetivo in linha.objetivos
    ]
    return Linha(linha.id, linha.nome, linha.descricao, objetivos, linha.peso)


def dividir(plano: Plano) -> Plano:
    """Dá aos indicadores com métrica partes iguais do peso da linha, e às métricas, do peso do indicador."""
    return Plano(plano.id, plano.ano, [_linha_dividida(linha) for linha in plano.linhas])
