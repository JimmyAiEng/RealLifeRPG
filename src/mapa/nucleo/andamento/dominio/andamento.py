"""O que foi conquistado no ano e num período, e as métricas em atraso.

Os planos recebidos aqui já passaram por `pesos.dividir`, e os registros vêm agrupados por indicador.
Métrica sem peso não conta, e linha sem métrica com peso não aparece.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction
from typing import Any

from mapa.nucleo.plano.dominio.plano import Indicador, Linha, Metrica, Plano
from mapa.nucleo.registro.dominio.progresso import Progresso, Registro, calcular, texto_do_progresso

Registros = Mapping[int, Sequence[Registro]]


@dataclass(frozen=True)
class _Meta:
    indicador: Indicador
    metrica: Metrica
    peso: Fraction


def _metas(indicadores: Sequence[Indicador]) -> list[_Meta]:
    return [
        _Meta(indicador, metrica, metrica.peso)
        for indicador in indicadores
        for metrica in indicador.metricas
        if metrica.peso is not None
    ]


def _metas_da_linha(linha: Linha) -> list[_Meta]:
    return _metas([indicador for objetivo in linha.objetivos for indicador in objetivo.indicadores])


def _metas_por_linha(plano: Plano) -> list[tuple[Linha, list[_Meta]]]:
    por_linha = [(linha, _metas_da_linha(linha)) for linha in sorted(plano.linhas, key=lambda cada: cada.id)]
    return [(linha, metas) for linha, metas in por_linha if metas]


def _progresso(indicador: Indicador, metrica: Metrica, registros: Registros, data: date) -> Progresso:
    ate_a_data = [registro for registro in registros.get(indicador.id, ()) if registro.data <= data]
    return calcular(ate_a_data, metrica, indicador.tipo, indicador.direcao)


def _conquistado(metas: list[_Meta], registros: Registros, data: date) -> Fraction:
    return sum(
        (meta.peso * _progresso(meta.indicador, meta.metrica, registros, data).progresso for meta in metas),
        Fraction(0),
    )


def _peso(metas: list[_Meta]) -> Fraction:
    return sum((meta.peso for meta in metas), Fraction(0))


def _em_texto(pontos: Fraction) -> str:
    return texto_do_progresso(pontos / 100)


def _grupo(metas: list[_Meta], registros: Registros, hoje: date) -> dict[str, str]:
    return {"peso": _em_texto(_peso(metas)), "conquistado": _em_texto(_conquistado(metas, registros, hoje))}


def _atrasos(encerradas: list[_Meta], registros: Registros, hoje: date) -> list[dict[str, Any]]:
    calculadas = [(meta, _progresso(meta.indicador, meta.metrica, registros, hoje)) for meta in encerradas]
    atrasadas = sorted(
        (
            (meta.peso * (1 - calculado.progresso), meta, calculado)
            for meta, calculado in calculadas
            if calculado.progresso < 1
        ),
        key=lambda atrasada: (-atrasada[0], atrasada[1].metrica.fim, atrasada[1].metrica.id),
    )
    return [
        {
            "metrica": meta.metrica.id,
            "indicador": meta.indicador.id,
            "nome": meta.indicador.nome,
            "inicio": meta.metrica.inicio,
            "fim": meta.metrica.fim,
            "atual": calculado.atual,
            "alvo": meta.metrica.valor,
            "progresso": texto_do_progresso(calculado.progresso),
            "faltou": _em_texto(faltou),
        }
        for faltou, meta, calculado in atrasadas
    ]


def _encerradas(metas: list[_Meta], hoje: date) -> list[_Meta]:
    return [meta for meta in metas if meta.metrica.fim < hoje]


def _visao_do_ano(metas: list[_Meta], registros: Registros, hoje: date) -> dict[str, Any]:
    encerradas = _encerradas(metas, hoje)
    em_andamento = [meta for meta in metas if meta.metrica.inicio <= hoje <= meta.metrica.fim]
    return _grupo(encerradas + em_andamento, registros, hoje) | {
        "encerradas": _grupo(encerradas, registros, hoje),
        "em_andamento": _grupo(em_andamento, registros, hoje),
    }


def situacao(metrica: Metrica, progresso: Fraction, hoje: date) -> str:
    """Se a métrica ainda não começou, foi alcançada, está atrasada ou em andamento."""
    if metrica.inicio > hoje:
        return "ainda não começou"
    if progresso == 1:
        return "alcançada"
    return "atrasada" if metrica.fim < hoje else "em andamento"


def dos_indicadores(
    indicadores: Sequence[Indicador], registros: Registros | None, hoje: date
) -> dict[str, str | None]:
    """O peso e o conquistado das métricas abaixo de um item. Sem registros, o plano não tem andamento."""
    metas = _metas(indicadores)
    if not metas:
        return {"peso": None, "conquistado": None}
    conquistado = None if registros is None else _em_texto(_conquistado(metas, registros, hoje))
    return {"peso": _em_texto(_peso(metas)), "conquistado": conquistado}


def da_metrica(
    indicador: Indicador, metrica: Metrica, registros: Registros | None, hoje: date
) -> dict[str, Any]:
    """O atual, o progresso, a situação, o peso e o conquistado de uma métrica."""
    peso = None if metrica.peso is None else _em_texto(metrica.peso)
    if registros is None:
        return {"atual": None, "progresso": None, "situacao": None, "peso": peso, "conquistado": None}
    calculado = _progresso(indicador, metrica, registros, hoje)
    return {
        "atual": calculado.atual,
        "progresso": texto_do_progresso(calculado.progresso),
        "situacao": situacao(metrica, calculado.progresso, hoje),
        "peso": peso,
        "conquistado": None if metrica.peso is None else _em_texto(metrica.peso * calculado.progresso),
    }


def ano(plano: Plano, registros: Registros, hoje: date) -> dict[str, Any]:
    """O que encerrou e o que está em andamento, no plano e em cada linha. O que não começou não entra."""
    por_linha = _metas_por_linha(plano)
    todas = [meta for _, metas in por_linha for meta in metas]
    linhas = [
        {"id": linha.id, "nome": linha.nome} | _visao_do_ano(metas, registros, hoje)
        for linha, metas in por_linha
    ]
    return _visao_do_ano(todas, registros, hoje) | {
        "linhas": linhas,
        "atrasos": _atrasos(_encerradas(todas, hoje), registros, hoje),
    }


def periodo(plano: Plano, registros: Registros, inicio: date, fim: date, hoje: date) -> dict[str, Any]:
    """O avanço entre duas datas, até hoje, e as métricas que terminaram entre elas."""
    vespera = inicio - timedelta(days=1)

    def avanco(metas: list[_Meta]) -> str:
        no_fim = _conquistado(metas, registros, min(fim, hoje))
        return _em_texto(no_fim - _conquistado(metas, registros, vespera))

    def terminadas(metas: list[_Meta]) -> list[_Meta]:
        return [meta for meta in _encerradas(metas, hoje) if inicio <= meta.metrica.fim <= fim]

    por_linha = _metas_por_linha(plano)
    todas = [meta for _, metas in por_linha for meta in metas]
    linhas = [
        {
            "id": linha.id,
            "nome": linha.nome,
            "peso": _em_texto(_peso(metas)),
            "avanco": avanco(metas),
            "encerradas": _grupo(terminadas(metas), registros, hoje),
        }
        for linha, metas in por_linha
    ]
    return {
        "avanco": avanco(todas),
        "encerradas": _grupo(terminadas(todas), registros, hoje),
        "linhas": linhas,
        "atrasos": _atrasos(terminadas(todas), registros, hoje),
    }
