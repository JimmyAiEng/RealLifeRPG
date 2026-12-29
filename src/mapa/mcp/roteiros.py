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

RESUMO_DO_ANDAMENTO = (
    "Quando a pessoa perguntar como está, chame ver_andamento. "
    "Para um mês ou trimestre, informe inicio e fim. "
    "Um atraso só se corrige com um registro na data em que o fato ocorreu, "
    "dentro do período da métrica. "
    "Mostre os números em tom neutro e deixe a pessoa escolher o próximo passo."
)

CORRECAO_DE_REGISTRO = (
    "Para corrigir um registro errado, ache-o com listar_registros, anule com anular_registro "
    "e registre o valor certo. Se mais de um puder ser o errado, pergunte à pessoa qual é. "
    "Em motivo, use as palavras dela."
)

RESUMO_DA_REVISAO = (
    "Quando a pessoa pedir a revisão da semana, siga uma linha do plano por vez, "
    "pergunte o que ocorreu desde o ultimo_registro de cada indicador "
    "e registre zero na contagem em que nada ocorreu. "
    "No fim, mostre o que foi registrado e o que ficou sem resposta."
)

PROVA_DE_DOMINIO = "\n".join(
    (
        "Aplique a prova de domínio de um assunto, seguindo este roteiro.",
        "",
        "Antes da prova:",
        "1. Chame listar_indicadores e veja o valor atual do assunto. "
        "Se atual for nulo e ultimo_registro não, pergunte à pessoa qual valor ela já alcançou.",
        "2. Se ultimo_registro for nulo, registre 0 com registrar_valor, na data de hoje: "
        "é o ponto de partida.",
        "3. Aplique a prova do valor seguinte ao atual. "
        "Para subir mais de um valor, aplique todas as provas do caminho, em ordem.",
        "4. Avise que a prova tem três perguntas e é sem consulta.",
        "",
        "Durante a prova:",
        "1. Faça uma pergunta por vez e espere a resposta.",
        "2. Não ensine, não dê pistas e não avalie antes da terceira resposta.",
        "3. Crie perguntas novas a cada tentativa.",
        "4. Dizer que leu, estudou ou praticou não conta como resposta.",
        "",
        "Prova do valor 1, explicar o assunto:",
        "1. O que é e para que serve? "
        "Exija uma definição com as próprias palavras e o problema que o assunto resolve.",
        "2. Como funciona, passo a passo? Exija as etapas principais, na ordem certa.",
        "3. Dê um exemplo e um contraexemplo. "
        "Exija um caso em que se aplica, um em que não se aplica e o motivo.",
        "",
        "Prova do valor 2, analisar um caso que a pessoa ainda não viu, real ou hipotético:",
        "1. O que está acontecendo e por quê? Exija a causa, ligada aos conceitos do assunto.",
        "2. Quais são as consequências? Exija pelo menos duas, com o motivo de cada uma.",
        "3. Mude uma condição do caso e pergunte o que acontece. "
        "Exija o que muda, o que continua igual e o motivo.",
        "",
        "Prova do valor 3, defender uma decisão numa situação com mais de uma saída razoável:",
        "1. Quais são as alternativas? Exija pelo menos duas viáveis, comparadas pelos mesmos critérios.",
        "2. Qual você escolhe? Exija uma escolha justificada pela situação e o que se perde com ela.",
        "3. Apresente a objeção mais forte à escolha. "
        "Exija uma resposta à objeção ou uma mudança de decisão bem justificada.",
        "",
        "Avaliação:",
        "1. O valor é alcançado quando as três respostas têm o que o roteiro exige, "
        "sem erro que mude o sentido.",
        "2. Se só uma resposta falhar, reformule essa pergunta uma única vez, sem dar pista. "
        "Se falhar de novo, o valor não foi alcançado.",
        "3. Se duas ou mais respostas falharem, o valor não foi alcançado.",
        "4. Na dúvida, considere que a resposta falhou.",
        "5. Mostre o resultado de cada pergunta e o que faltou, em tom neutro.",
        "",
        "Registro:",
        "1. Se a pessoa alcançou o valor, registre o maior valor alcançado com registrar_valor, "
        "na data da prova. No texto, resuma as perguntas, as respostas e o motivo da avaliação, "
        "em até 2.000 caracteres.",
        "2. Se não alcançou, não registre nada e diga o que rever.",
    )
)

RESUMO_DA_PROVA = (
    "Em linha de estudo, meça o domínio de cada assunto com uma medida em que maior é melhor, "
    "com valores de 1 a 3. "
    "Antes de registrar um desses valores, chame ver_roteiro_da_prova e aplique a prova."
)
