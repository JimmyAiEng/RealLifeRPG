# language: pt
Funcionalidade: Ligar objetivos intermediários a um objetivo final
  Um objetivo intermediário é uma etapa que leva a outro objetivo, e os dois têm indicadores e métricas próprios.

  O intermediário da história é o objetivo 5, "Correr 5 km", que leva ao objetivo 3, "Melhorar o condicionamento".
  Ele tem o indicador 9, "Distância corrida", medida em km, maior é melhor, com a métrica 17, de 2027-01-01 a 2027-03-31, valor 5.

  Regra: Um intermediário leva a um objetivo e fica na mesma linha dele

    Cenário: Criar um intermediário
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia definir_objetivo(leva_a=3, nome="Correr 5 km", descricao="Correr sem parar")
      Então a resposta tem status "success" e ID 5
      E o ver_plano mostra o objetivo 5 nos intermediários do objetivo 3

    Cenário: Um intermediário leva a outro
      Dado o plano da história em montagem, com o intermediário da história
      Quando a IA envia definir_objetivo(leva_a=5, nome="Caminhar 30 minutos", descricao="Caminhar sem pausa")
      Então a resposta tem status "success" e ID 6
      E o ver_plano mostra o objetivo 6 nos intermediários do objetivo 5

    Esquema do Cenário: Intermediário recusado
      Dado o plano da história em montagem, com o intermediário da história
      Quando a IA envia <comando>
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"
      E o plano continua como estava

      Exemplos:
        | comando                                                                  | mensagem                                                                                                   |
        | definir_objetivo(leva_a=99, nome="Nadar", descricao="Nadar 1 km")        | O objetivo 99 não existe. Crie o objetivo ou informe um ID existente.                                      |
        | definir_objetivo(linha=2, leva_a=3, nome="Nadar", descricao="Nadar 1 km") | Um objetivo fica numa linha ou leva a outro objetivo. Informe só o campo linha ou só o campo leva_a.        |
        | definir_objetivo(nome="Nadar", descricao="Nadar 1 km")                   | Falta o ID da linha ou do objetivo a que este leva. Informe o campo linha ou o campo leva_a.               |
        | definir_objetivo(leva_a=3, nome="Ter mais lazer", descricao="Descansar") | A linha 2 já tem o objetivo Ter mais lazer, com o ID 4. Use outro nome ou corrija o objetivo 4.            |

    Cenário: Remover um objetivo remove os intermediários dele
      Dado o plano da história em montagem, com o intermediário da história
      Quando a IA envia remover_item(tipo="objetivo", id=3)
      Então a resposta conta 2 objetivos, 3 indicadores e 5 métricas removidos

  Regra: O plano só é concluído quando todo objetivo tem indicador e todo indicador tem métrica

    Cenário: Intermediário incompleto
      Dado o plano da história em montagem, com pesos 70 e 30
      E o objetivo 5, "Correr 5 km", que leva ao objetivo 3, sem indicador
      Quando a IA envia concluir_plano(plano=1)
      Então a resposta tem status "error"
      E o que falta é "O objetivo 5, Correr 5 km, não tem indicador. Defina um indicador ou remova o objetivo."

    Cenário: Indicador de intermediário sem métrica
      Dado o plano da história em montagem, com pesos 70 e 30
      E o objetivo 5, "Correr 5 km", que leva ao objetivo 3, com o indicador 9, "Distância corrida", sem métrica
      Quando a IA envia concluir_plano(plano=1)
      Então a resposta tem status "error"
      E o que falta é "O indicador 9, Distância corrida, não tem métrica. Defina uma métrica ou remova o indicador."

    Cenário: O indicador do intermediário não serve ao final
      Dado o plano da história em montagem, com pesos 70 e 30
      E o objetivo 5, "Dormir melhor", na linha 2, sem indicador
      E um intermediário completo que leva ao objetivo 5
      Quando a IA envia concluir_plano(plano=1)
      Então a resposta tem status "error"
      E o que falta é "O objetivo 5, Dormir melhor, não tem indicador. Defina um indicador ou remova o objetivo."

  Regra: O peso da linha se divide entre os objetivos finais, e cada parte, entre os indicadores do final e dos intermediários

    Cenário: Um intermediário não muda o peso dos outros objetivos
      Dado o plano da história concluído, com o intermediário da história
      Então o ver_plano mostra estes pesos:
        | item        | peso |
        | indicador 5 | 5    |
        | indicador 6 | 5    |
        | indicador 9 | 5    |
        | métrica 9   | 2,5  |
        | métrica 17  | 5    |
        | indicador 7 | 7,5  |

    Cenário: Intermediários em cadeia
      Dado o plano da história concluído, com o intermediário da história
      E o objetivo 6, que leva ao objetivo 5, completo, com o indicador 10
      Então o ver_plano mostra estes pesos:
        | item         | peso |
        | indicador 5  | 3,75 |
        | indicador 9  | 3,75 |
        | indicador 10 | 3,75 |
        | indicador 7  | 7,5  |

    Cenário: Intermediário em atraso
      Dado o plano da história concluído, com o intermediário da história
      E a data "2027-04-01"
      Quando a IA envia ver_andamento()
      Então as métricas em atraso são "17"
      E faltou "5%" na métrica 17

  Regra: A árvore mostra os intermediários num anel próprio

    Cenário: Um anel a mais
      Dado o plano da história concluído, com o intermediário da história
      Quando a pessoa abre a árvore
      Então os anéis, do centro para fora, mostram 2 linhas, 4 objetivos, 1 intermediário, 9 indicadores e 17 métricas
      E "Correr 5 km" está ligado a "Melhorar o condicionamento"

    Cenário: Um anel para cada nível da cadeia
      Dado o plano da história concluído, com o intermediário da história
      E o objetivo 6, que leva ao objetivo 5, completo, com o indicador 10
      Quando a pessoa abre a árvore
      Então há dois anéis de intermediários entre os objetivos e os indicadores

    Cenário: Plano sem intermediários
      Dado o plano da história concluído
      Quando a pessoa abre a árvore
      Então os anéis, do centro para fora, mostram 2 linhas, 4 objetivos, 8 indicadores e 16 métricas

    Cenário: Painel de um intermediário
      Dado o plano da história concluído, com o intermediário da história
      Quando a pessoa abre a árvore
      E clica no item objetivo 5
      Então o painel mostra o caminho "Pessoal › Melhorar o condicionamento" e o título "Correr 5 km"
      E o painel mostra "Objetivo intermediário" e "Vale 5% do ano"
