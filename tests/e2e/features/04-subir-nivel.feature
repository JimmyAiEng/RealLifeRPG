# language: pt
Funcionalidade: Comprovar o domínio de um assunto
  O sistema entrega à IA um roteiro de prova, a IA avalia, e o sistema só registra o valor alcançado: 1, 2 ou 3.

  O plano com a linha Estudos é o da história 01 com pesos 50, 30 e 20 e mais estes itens:
  a linha 3, "Estudos", o objetivo 5, "Entender redes de computadores", e o indicador 9, "Domínio de redes",
  medida em nível, em que maior é melhor, com a métrica 17, de "2027-01-01" a "2027-06-30", com valor 2,
  e a métrica 18, de "2027-07-01" a "2027-12-31", com valor 3.

  Regra: O servidor entrega o roteiro da prova à IA

    Cenário: Roteiro completo
      Dado o plano com a linha Estudos concluído
      Quando a IA envia ver_roteiro_da_prova()
      Então a resposta tem status "success"
      E o roteiro da resposta é:
        """
        Aplique a prova de domínio de um assunto, seguindo este roteiro.

        Antes da prova:
        1. Chame listar_indicadores e veja o valor atual do assunto. Se atual for nulo e ultimo_registro não, pergunte à pessoa qual valor ela já alcançou.
        2. Se ultimo_registro for nulo, registre 0 com registrar_valor, na data de hoje: é o ponto de partida.
        3. Aplique a prova do valor seguinte ao atual. Para subir mais de um valor, aplique todas as provas do caminho, em ordem.
        4. Avise que a prova tem três perguntas e é sem consulta.

        Durante a prova:
        1. Faça uma pergunta por vez e espere a resposta.
        2. Não ensine, não dê pistas e não avalie antes da terceira resposta.
        3. Crie perguntas novas a cada tentativa.
        4. Dizer que leu, estudou ou praticou não conta como resposta.

        Prova do valor 1, explicar o assunto:
        1. O que é e para que serve? Exija uma definição com as próprias palavras e o problema que o assunto resolve.
        2. Como funciona, passo a passo? Exija as etapas principais, na ordem certa.
        3. Dê um exemplo e um contraexemplo. Exija um caso em que se aplica, um em que não se aplica e o motivo.

        Prova do valor 2, analisar um caso que a pessoa ainda não viu, real ou hipotético:
        1. O que está acontecendo e por quê? Exija a causa, ligada aos conceitos do assunto.
        2. Quais são as consequências? Exija pelo menos duas, com o motivo de cada uma.
        3. Mude uma condição do caso e pergunte o que acontece. Exija o que muda, o que continua igual e o motivo.

        Prova do valor 3, defender uma decisão numa situação com mais de uma saída razoável:
        1. Quais são as alternativas? Exija pelo menos duas viáveis, comparadas pelos mesmos critérios.
        2. Qual você escolhe? Exija uma escolha justificada pela situação e o que se perde com ela.
        3. Apresente a objeção mais forte à escolha. Exija uma resposta à objeção ou uma mudança de decisão bem justificada.

        Avaliação:
        1. O valor é alcançado quando as três respostas têm o que o roteiro exige, sem erro que mude o sentido.
        2. Se só uma resposta falhar, reformule essa pergunta uma única vez, sem dar pista. Se falhar de novo, o valor não foi alcançado.
        3. Se duas ou mais respostas falharem, o valor não foi alcançado.
        4. Na dúvida, considere que a resposta falhou.
        5. Mostre o resultado de cada pergunta e o que faltou, em tom neutro.

        Registro:
        1. Se a pessoa alcançou o valor, registre o maior valor alcançado com registrar_valor, na data da prova. No texto, resuma as perguntas, as respostas e o motivo da avaliação, em até 2.000 caracteres.
        2. Se não alcançou, não registre nada e diga o que rever.
        """

    Esquema do Cenário: O roteiro não depende de um plano valendo
      Dado <situação>
      E a data "<data>"
      Quando a IA envia ver_roteiro_da_prova()
      Então a resposta tem status "success" e o mesmo roteiro

      Exemplos:
        | situação                                    | data       |
        | um banco vazio                              | 2026-12-28 |
        | o plano com a linha Estudos em montagem     | 2027-02-10 |
        | o plano com a linha Estudos concluído       | 2028-01-02 |

    Cenário: Pedir o roteiro não grava nada
      Dado o plano com a linha Estudos concluído
      E a data "2027-02-10"
      Quando a IA envia ver_roteiro_da_prova()
      Então o listar_indicadores mostra o indicador 9 com atual nulo e último registro nulo

    Cenário: O roteiro só cita ferramentas que existem
      Dado o plano com a linha Estudos concluído
      Quando a IA envia ver_roteiro_da_prova()
      Então o servidor oferece as ferramentas "listar_indicadores" e "registrar_valor", citadas no roteiro

    Cenário: Resumo nas instruções
      Dado um banco vazio
      Quando uma IA se conecta
      Então o servidor oferece a ferramenta "ver_roteiro_da_prova"
      E as instruções do servidor contêm:
        """
        Em linha de estudo, meça o domínio de cada assunto com uma medida em que maior é melhor, com valores de 1 a 3. Antes de registrar um desses valores, chame ver_roteiro_da_prova e aplique a prova.
        """

  Regra: O domínio de um assunto é registrado como qualquer medida

    Cenário: Provas do primeiro semestre
      Dado o plano com a linha Estudos concluído
      E a data "2027-04-20"
      Quando a IA registra, em ordem:
        | indicador | data       | valor | texto                                       |
        | 9         | 2027-02-10 | 0     | Ainda sem prova                             |
        | 9         | 2027-02-10 | 1     | Explicou endereços, rotas e entrega         |
        | 9         | 2027-04-20 | 2     | Analisou um caso de lentidão numa rede      |
      Então as respostas são:
        | id | métrica | antes | depois | alvo | progresso |
        | 1  | 17      | nulo  | 0      | 2    | 0%        |
        | 2  | 17      | 0     | 1      | 2    | 50%       |
        | 3  | 17      | 1     | 2      | 2    | 100%      |

    Cenário: O segundo semestre parte do valor já alcançado
      Dado o plano com a linha Estudos concluído
      E a data "2027-11-10"
      E estes registros:
        | indicador | data       | valor | texto                                  |
        | 9         | 2027-02-10 | 0     | Ainda sem prova                        |
        | 9         | 2027-04-20 | 2     | Analisou um caso de lentidão numa rede |
      Quando a IA envia registrar_valor(indicador=9, data="2027-11-10", valor=3, texto="Defendeu a troca de um equipamento")
      Então a métrica 18 passa de nulo para 3, com progresso "100%"

    Cenário: Primeiro registro sem o zero
      Dado o plano com a linha Estudos concluído
      E a data "2027-02-10"
      Quando a IA envia registrar_valor(indicador=9, data="2027-02-10", valor=1, texto="Explicou endereços, rotas e entrega")
      Então a métrica 17 passa de nulo para 1, com progresso "0%"

    Esquema do Cenário: O sistema não confere a prova
      Dado o plano com a linha Estudos concluído
      E a data "2027-04-20"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 9         | 2027-02-10 | 0     | Ainda sem prova |
      Quando a IA envia registrar_valor(indicador=9, data="2027-04-20", valor=<valor>, texto="Sem prova")
      Então a métrica 17 passa de 0 para <valor>, com progresso "100%"

      Exemplos:
        | valor |
        | 3     |
        | 7     |
