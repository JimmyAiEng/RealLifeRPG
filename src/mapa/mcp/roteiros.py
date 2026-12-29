"""Os textos que o servidor entrega à IA para conduzir conversas com a pessoa."""

REVISAO_SEMANAL = "\n".join(
    (
        "Faça a revisão da semana com a pessoa, seguindo estes passos:",
        "",
        "1. Chame listar_indicadores.",
        "2. Siga uma linha por vez, na ordem da lista. Se a revisão anterior parou no meio, "
        "comece pelas linhas que ficaram sem resposta. Em cada linha, comece pelo indicador "
        "há mais tempo sem registro.",
        "3. Pergunte o que ocorreu desde o último registro, mesmo que tenham passado várias semanas.",
        "4. Pule o indicador sem métrica no período atual.",
        "5. Registre cada fato com registrar_valor, na data em que ocorreu, sem pedir confirmação. "
        "Pergunte só se houver dúvida sobre o indicador, o valor ou a data.",
        "6. Se nada ocorreu numa contagem, registre zero com a data de hoje. "
        "Numa medida sem valor novo, não registre nada.",
        "7. Não estime, não elogie sem motivo e não insista se a pessoa quiser parar.",
        "8. No fim, mostre o que foi registrado e o que ficou sem resposta.",
    )
)

SIM_ANTES_DE_MUDAR = (
    "Quando o plano já estiver valendo, mostre à pessoa o que vai mudar e peça o sim "
    "antes de enviar corrigir_item, remover_item ou um comando definir. "
    "Em motivo, use as palavras da pessoa."
)

RESUMO_DA_REVISAO = (
    "Quando a pessoa pedir a revisão da semana, siga uma linha do plano por vez, "
    "pergunte o que ocorreu desde o ultimo_registro de cada indicador "
    "e registre zero na contagem em que nada ocorreu. "
    "No fim, mostre o que foi registrado e o que ficou sem resposta."
)
