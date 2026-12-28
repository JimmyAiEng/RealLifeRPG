"""O erro que a pessoa vê."""


class ErroDoMapa(Exception):
    """Diz o que faltou e como corrigir."""

    def __init__(self, o_que_faltou: str, como_corrigir: str) -> None:
        super().__init__(f"{o_que_faltou}\nComo corrigir: {como_corrigir}")
        self.o_que_faltou = o_que_faltou
        self.como_corrigir = como_corrigir
