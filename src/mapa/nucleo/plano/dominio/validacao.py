"""Confere os campos que a IA envia e diz como corrigir."""

import re
from datetime import date
from decimal import Decimal
from typing import cast

from mapa.nucleo.erros import ErroDoMapa

MAIOR_ID = 2**63 - 1
MAIOR_ANO = date.max.year
LIMITE_DO_NOME = 100
LIMITE_DA_DESCRICAO = 1000
LIMITE_DO_MOTIVO = 1000
ALGARISMOS_DO_VALOR = 15
CONTAGEM = "contagem"
MEDIDA = "medida"
TIPOS = (CONTAGEM, MEDIDA)
DIRECOES = ("maior", "menor")
FORMATO_DA_DATA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ITENS = {
    "plano": "do plano",
    "linha": "da linha",
    "objetivo": "do objetivo",
    "indicador": "do indicador",
    "metrica": "da métrica",
}
CAMPOS_DO_ITEM = {
    "linha": ("nome", "descricao"),
    "objetivo": ("nome", "descricao"),
    "indicador": ("nome", "descricao", "unidade", "direcao"),
    "metrica": ("inicio", "fim", "valor"),
}
SUJEITOS = {
    "linha": "A linha",
    "objetivo": "O objetivo",
    "indicador": "O indicador",
    "metrica": "A métrica",
}
ITENS_CORRIGIVEIS = tuple(CAMPOS_DO_ITEM)
ITENS_REMOVIVEIS = ("plano", *ITENS_CORRIGIVEIS)


def identificador(valor: object, item: str, campo: str | None = None) -> int:
    """O ID de um item, que é um inteiro positivo. O campo, quando não informado, tem o nome do item."""
    campo = campo or item
    if valor is None:
        raise ErroDoMapa(f"Falta o ID {ITENS[item]}.", f"Informe o campo {campo}.")
    if type(valor) is not int or not 1 <= valor <= MAIOR_ID:
        raise ErroDoMapa(
            f"O ID {ITENS[item]} precisa ser um número inteiro positivo.", f"Informe o ID no campo {campo}."
        )
    return valor


def exigir_linha_ou_objetivo(linha: object, leva_a: object) -> None:
    """Um objetivo novo fica direto numa linha ou leva a outro objetivo."""
    if linha is None and leva_a is None:
        raise ErroDoMapa(
            "Falta o ID da linha ou do objetivo a que este leva.", "Informe o campo linha ou o campo leva_a."
        )
    if linha is not None and leva_a is not None:
        raise ErroDoMapa(
            "Um objetivo fica numa linha ou leva a outro objetivo.",
            "Informe só o campo linha ou só o campo leva_a.",
        )


def _alternativas(opcoes: tuple[str, ...]) -> str:
    return f"{', '.join(opcoes[:-1])} ou {opcoes[-1]}"


def tipo_de_item(valor: object, aceitos: tuple[str, ...]) -> str:
    """O tipo do item que se quer corrigir ou remover."""
    if valor is None:
        raise ErroDoMapa("Falta o tipo.", f"Informe {_alternativas(aceitos)}.")
    if not isinstance(valor, str) or valor not in aceitos:
        raise ErroDoMapa(f"O tipo {valor} não vale aqui.", f"Use {_alternativas(aceitos)}.")
    return valor


def campos_da_correcao(item: str, informados: dict[str, object]) -> dict[str, object]:
    """Os campos enviados numa correção, todos do item e pelo menos um."""
    enviados = {campo: valor for campo, valor in informados.items() if valor is not None}
    aceitos = CAMPOS_DO_ITEM[item]
    for campo in enviados:
        if campo not in aceitos:
            raise ErroDoMapa(
                f"{SUJEITOS[item]} não tem o campo {campo}.", f"Informe só {_alternativas(aceitos)}."
            )
    if not enviados:
        raise ErroDoMapa("Falta o que corrigir.", f"Informe {_alternativas(aceitos)}.")
    return enviados


def ano(valor: object, ano_atual: int) -> int:
    """O ano do plano, do ano atual em diante."""
    if valor is None:
        raise ErroDoMapa("Falta o ano.", "Informe o campo ano.")
    if type(valor) is not int or valor > MAIOR_ANO:
        raise ErroDoMapa(
            f"O ano precisa ser um número inteiro até {MAIOR_ANO}.",
            f"Informe {ano_atual} ou um ano seguinte.",
        )
    if valor < ano_atual:
        raise ErroDoMapa(f"O ano de {valor} já terminou.", f"Informe {ano_atual} ou um ano seguinte.")
    return valor


def milhar(numero: int) -> str:
    """O número com ponto a cada três algarismos."""
    return f"{numero:,}".replace(",", ".")


def _texto(valor: object, campo: str, o_campo: str, um_campo_menor: str, limite: int) -> str:
    falta = ErroDoMapa(f"Falta {o_campo}.", f"Informe o campo {campo}.")
    if valor is None:
        raise falta
    if not isinstance(valor, str):
        raise ErroDoMapa(
            f"{o_campo.capitalize()} precisa ser um texto.", f"Informe o campo {campo} como texto."
        )
    texto = valor.strip()
    if not texto:
        raise falta
    if len(texto) > limite:
        raise ErroDoMapa(
            f"{o_campo.capitalize()} tem {milhar(len(texto))} caracteres, e o limite é {milhar(limite)}.",
            f"Use {um_campo_menor}.",
        )
    return texto


def nome(valor: object) -> str:
    """O nome de um item, sem espaços nas pontas."""
    return _texto(valor, "nome", "o nome", "um nome mais curto", LIMITE_DO_NOME)


def descricao(valor: object) -> str:
    """A descrição de um item, sem espaços nas pontas."""
    return _texto(valor, "descricao", "a descrição", "uma descrição mais curta", LIMITE_DA_DESCRICAO)


def unidade(valor: object) -> str:
    """A unidade de uma medida."""
    return _texto(valor, "unidade", "a unidade", "uma unidade mais curta", LIMITE_DO_NOME)


def tipo(valor: object) -> str:
    """O tipo de um indicador."""
    aceitos = " ou ".join(TIPOS)
    if valor is None:
        raise ErroDoMapa("Falta o tipo.", f"Informe {aceitos}.")
    if not isinstance(valor, str) or valor not in TIPOS:
        raise ErroDoMapa(f"O tipo {valor} não existe.", f"Use {aceitos}.")
    return valor


def direcao(valor: object) -> str:
    """Se numa medida o melhor é o maior ou o menor valor."""
    aceitas = " ou ".join(DIRECOES)
    if valor is None:
        raise ErroDoMapa("Falta a direção.", f"Informe {aceitas}.")
    if not isinstance(valor, str) or valor not in DIRECOES:
        raise ErroDoMapa(f"A direção {valor} não existe.", f"Use {aceitas}.")
    return valor


def recusar_campo_de_medida(valor: object, campo: str, o_campo: str) -> None:
    """Uma contagem não tem os campos de uma medida."""
    if valor is not None:
        raise ErroDoMapa(
            f"Uma contagem não tem {o_campo}.", f"Remova o campo {campo} ou use o tipo {MEDIDA}."
        )


def _data(valor: object, campo: str, nome_do_campo: str) -> date:
    if valor is None:
        raise ErroDoMapa(f"Falta o {nome_do_campo}.", f"Informe o campo {campo}.")
    if isinstance(valor, str) and FORMATO_DA_DATA.fullmatch(valor):
        try:
            return date.fromisoformat(valor)
        except ValueError:
            pass
    raise ErroDoMapa(f"O {nome_do_campo} {valor} não é uma data.", "Use o formato AAAA-MM-DD.")


def data_por_extenso(data: date) -> str:
    """A data como a pessoa a escreve."""
    return f"{data.day:02}/{data.month:02}/{data.year}"


def periodo(inicio: object, fim: object, ano_do_plano: int) -> tuple[date, date]:
    """O início e o fim de uma métrica, dentro do ano do plano."""
    primeiro_dia = _data(inicio, "inicio", "início")
    ultimo_dia = _data(fim, "fim", "fim")
    for nome_do_campo, data in (("início", primeiro_dia), ("fim", ultimo_dia)):
        if data.year != ano_do_plano:
            raise ErroDoMapa(
                f"O {nome_do_campo}, {data_por_extenso(data)}, está fora do ano do plano, {ano_do_plano}.",
                f"Use datas de 01/01/{ano_do_plano} a 31/12/{ano_do_plano}.",
            )
    if ultimo_dia < primeiro_dia:
        raise ErroDoMapa(
            f"O fim, {data_por_extenso(ultimo_dia)}, é anterior ao início, {data_por_extenso(primeiro_dia)}.",
            "Corrija as datas.",
        )
    return primeiro_dia, ultimo_dia


def algarismos(numero: Decimal) -> int:
    """Quantos algarismos o número tem quando escrito por extenso, antes e depois da vírgula."""
    expoente = cast("int", numero.as_tuple().exponent)
    return max(numero.adjusted() + 1, 0) + max(-expoente, 0)


def valor(informado: object, tipo_do_indicador: str) -> Decimal:
    """A meta de uma métrica, como decimal exato."""
    if informado is None:
        raise ErroDoMapa("Falta o valor.", "Informe o campo valor.")
    if isinstance(informado, bool) or not isinstance(informado, int | float):
        raise ErroDoMapa("O valor precisa ser um número.", "Informe o campo valor como número.")
    exato = Decimal(str(informado)) if isinstance(informado, float) else Decimal(informado)
    if not exato.is_finite() or algarismos(exato.normalize()) > ALGARISMOS_DO_VALOR:
        raise ErroDoMapa(
            f"O valor precisa ser um número de até {ALGARISMOS_DO_VALOR} algarismos.", "Informe outro valor."
        )
    exato = exato.normalize()
    if tipo_do_indicador == CONTAGEM and (exato < 1 or exato != exato.to_integral_value()):
        raise ErroDoMapa(
            "Uma contagem precisa de um número inteiro a partir de 1.",
            f"O valor informado foi {format(exato, 'f').replace('.', ',')}.",
        )
    return exato
