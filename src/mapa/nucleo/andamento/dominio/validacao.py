"""Confere o ID do plano e as datas do período, e diz como corrigir."""

from datetime import date

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.validacao import MAIOR_ID, data_por_extenso
from mapa.nucleo.registro.dominio.validacao import data_informada


def identificador_do_plano(informado: object) -> int | None:
    """O ID do plano, que pode faltar."""
    if informado is None:
        return None
    if type(informado) is not int or not 1 <= informado <= MAIOR_ID:
        raise ErroDoMapa("O ID do plano precisa ser um número inteiro.", "Informe um ID existente.")
    return informado


def periodo_informado(inicio: object, fim: object, ano_do_plano: int, hoje: date) -> tuple[date, date] | None:
    """O início e o fim pedidos, dentro do ano do plano. Sem as duas datas, o pedido é do ano."""
    if inicio is None and fim is None:
        return None
    for informado, nome_do_campo in ((inicio, "início"), (fim, "fim")):
        if informado is None:
            raise ErroDoMapa(
                f"Falta o {nome_do_campo} do período.",
                "Informe o início e o fim, ou nenhum dos dois para ver o ano.",
            )
    primeiro_dia = data_informada(inicio, hoje)
    ultimo_dia = data_informada(fim, hoje)
    if ultimo_dia < primeiro_dia:
        raise ErroDoMapa(
            f"O fim, {data_por_extenso(ultimo_dia)}, é anterior ao início, {data_por_extenso(primeiro_dia)}.",
            "Corrija as datas.",
        )
    for nome_do_campo, data in (("início", primeiro_dia), ("fim", ultimo_dia)):
        if data.year != ano_do_plano:
            raise ErroDoMapa(
                f"O {nome_do_campo}, {data_por_extenso(data)}, está fora do ano do plano, {ano_do_plano}.",
                f"Use datas de 01/01/{ano_do_plano} a 31/12/{ano_do_plano}.",
            )
    if primeiro_dia > hoje:
        raise ErroDoMapa(
            f"O período ainda não começou: hoje é {data_por_extenso(hoje)}.",
            "Informe um período que já começou, ou nenhuma data para ver o ano.",
        )
    return primeiro_dia, ultimo_dia
