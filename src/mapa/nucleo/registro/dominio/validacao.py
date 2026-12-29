"""Confere os campos de um registro e diz como corrigir."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from mapa.nucleo.erros import ErroDoMapa
from mapa.nucleo.plano.dominio.validacao import (
    ALGARISMOS_DO_VALOR,
    CONTAGEM,
    FORMATO_DA_DATA,
    LIMITE_DO_MOTIVO,
    algarismos,
    data_por_extenso,
    milhar,
)

LIMITE_DO_TEXTO = 2000
VER_OS_IDS = "Use listar_indicadores para ver os IDs."
VER_OS_IDS_DOS_REGISTROS = "Use listar_registros para ver os IDs."


@dataclass(frozen=True)
class Envio:
    """Os quatro campos de um registro, já no formato certo."""

    indicador: int
    data: date
    valor: Decimal
    texto: str


def campos_que_faltam(indicador: object, data: object, valor: object, texto: object) -> list[str]:
    """O pedido de cada campo ausente. Um texto só com espaços também falta."""
    pedidos = (
        (indicador is None, "Informe o ID do indicador."),
        (data is None, "Informe a data."),
        (valor is None, "Informe o valor."),
        (_em_branco(texto), "Informe o texto."),
    )
    return [pedido for falta, pedido in pedidos if falta]


def _em_branco(informado: object) -> bool:
    return informado is None or (isinstance(informado, str) and not informado.strip())


def campos_da_anulacao_que_faltam(identificador: object, motivo: object) -> list[str]:
    """O pedido de cada campo ausente. Um motivo só com espaços também falta."""
    pedidos = (
        (identificador is None, "Informe o ID do registro."),
        (_em_branco(motivo), "Informe o motivo."),
    )
    return [pedido for falta, pedido in pedidos if falta]


def conferir_anulacao(identificador: object, motivo: object) -> tuple[int, str]:
    """O ID do registro e o motivo, sem espaços nas pontas, dos campos já presentes."""
    if type(identificador) is not int:
        raise ErroDoMapa("O ID do registro precisa ser um número inteiro.", VER_OS_IDS_DOS_REGISTROS)
    if not isinstance(motivo, str):
        raise ErroDoMapa("O motivo precisa ser um texto.", "Informe o campo motivo como texto.")
    texto = motivo.strip()
    if len(texto) > LIMITE_DO_MOTIVO:
        raise ErroDoMapa(
            f"O motivo tem {milhar(len(texto))} caracteres, e o limite é {milhar(LIMITE_DO_MOTIVO)}.",
            "Use um motivo mais curto.",
        )
    return identificador, texto


def registro_inexistente(identificador: int) -> ErroDoMapa:
    """A recusa de um ID que não é de nenhum registro."""
    return ErroDoMapa(f"O registro {identificador} não existe.", VER_OS_IDS_DOS_REGISTROS)


def _identificador(informado: object) -> int:
    if type(informado) is not int:
        raise ErroDoMapa("O ID do indicador precisa ser um número inteiro.", VER_OS_IDS)
    return informado


def identificador_a_listar(informado: object) -> int:
    """O ID do indicador cujos registros foram pedidos."""
    if informado is None:
        raise ErroDoMapa("Falta o ID do indicador.", VER_OS_IDS)
    return _identificador(informado)


def indicador_inexistente(indicador: int) -> ErroDoMapa:
    """A recusa de um ID que não é de nenhum indicador."""
    return ErroDoMapa(f"O indicador {indicador} não existe.", VER_OS_IDS)


def data_informada(informado: object, hoje: date) -> date:
    """A data escrita como AAAA-MM-DD. A recusa usa hoje como exemplo."""
    como_corrigir = f"Use AAAA-MM-DD, como {hoje.isoformat()}."
    if not isinstance(informado, str) or not FORMATO_DA_DATA.fullmatch(informado):
        raise ErroDoMapa(f"A data {informado} não está no formato esperado.", como_corrigir)
    try:
        return date.fromisoformat(informado)
    except ValueError:
        raise ErroDoMapa(f"A data {informado} não existe.", como_corrigir) from None


def _valor(informado: object) -> Decimal:
    recusa = ErroDoMapa("O valor precisa ser um número.", f"O valor informado foi {informado}.")
    if isinstance(informado, bool) or not isinstance(informado, int | float):
        raise recusa
    exato = Decimal(str(informado)) if isinstance(informado, float) else Decimal(informado)
    if not exato.is_finite():
        raise recusa
    quantos = algarismos(exato.normalize())
    if quantos > ALGARISMOS_DO_VALOR:
        raise ErroDoMapa(
            f"O valor tem {milhar(quantos)} algarismos, e o limite é {ALGARISMOS_DO_VALOR}.",
            "Confira o valor.",
        )
    return exato.normalize() or Decimal(0)


def _texto(informado: object) -> str:
    if not isinstance(informado, str):
        raise ErroDoMapa("O texto precisa ser um texto.", "Informe o campo texto como texto.")
    if len(informado) > LIMITE_DO_TEXTO:
        raise ErroDoMapa(
            f"O texto tem {milhar(len(informado))} caracteres, e o limite é {milhar(LIMITE_DO_TEXTO)}.",
            "Use um texto mais curto.",
        )
    return informado


def conferir_formato(indicador: object, data: object, valor: object, texto: object, hoje: date) -> Envio:
    """O envio com todos os campos presentes, conferidos na ordem em que são pedidos."""
    return Envio(_identificador(indicador), data_informada(data, hoje), _valor(valor), _texto(texto))


def texto_do_valor(valor: Decimal) -> str:
    """O valor sem notação científica, como é guardado e comparado."""
    return format(valor, "f")


def valor_do_tipo(valor: Decimal, tipo_do_indicador: str) -> None:
    """Uma contagem só aceita inteiro a partir de zero. Uma medida aceita qualquer número."""
    if tipo_do_indicador != CONTAGEM or (valor >= 0 and valor == valor.to_integral_value()):
        return
    informado = f"O valor informado foi {texto_do_valor(valor).replace('.', ',')}."
    if valor < 0:
        informado += " Se um registro anterior está errado, é ele que precisa ser anulado."
    raise ErroDoMapa("Uma contagem precisa de um número inteiro a partir de zero.", informado)


def recusar_data_futura(data: date, hoje: date) -> None:
    """Só se registra o que já ocorreu."""
    if data > hoje:
        raise ErroDoMapa(
            f"A data {data_por_extenso(data)} ainda não chegou.",
            f"Registre o que ocorreu até hoje, {data_por_extenso(hoje)}.",
        )
