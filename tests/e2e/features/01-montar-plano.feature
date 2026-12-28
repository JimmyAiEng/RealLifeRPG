# language: pt
Funcionalidade: Montar o plano do ano por conversa
  A IA conectada registra linhas, objetivos, indicadores e métricas, e a pessoa informa os pesos no fim.

  Regra: Cada item exige o ID do item acima e devolve o próprio ID

    Cenário: Montar um ramo completo
      Dado um banco vazio em "2026-12-28"
      Quando a IA envia, em ordem:
        | comando                                                                                                                       | id |
        | iniciar_plano(ano=2027)                                                                                                       | 1  |
        | definir_linha(plano=1, nome="Carreira", descricao="Desenvolvimento da carreira")                                              | 1  |
        | definir_objetivo(linha=1, nome="Aumentar networking", descricao="Conhecer mais pessoas de outras áreas")                      | 1  |
        | definir_indicador(objetivo=1, nome="Cafés", descricao="Cafés com pessoas de outras áreas", tipo="contagem")                   | 1  |
        | definir_metrica(indicador=1, inicio="2027-01-01", fim="2027-06-30", valor=12)                                                 | 1  |
        | definir_metrica(indicador=1, inicio="2027-07-01", fim="2027-12-31", valor=12)                                                 | 2  |
        | definir_indicador(objetivo=1, nome="Peso", descricao="Peso corporal", tipo="medida", unidade="kg", direcao="menor")           | 2  |
        | definir_metrica(indicador=2, inicio="2027-01-01", fim="2027-06-30", valor=84.5)                                               | 3  |
      Então cada resposta tem status "success" e o ID da tabela
      E o ver_plano do plano 1 mostra os itens com os valores enviados

    Cenário: Período que se sobrepõe a outro
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia definir_metrica(indicador=1, inicio="2027-01-01", fim="2027-12-31", valor=22)
      Então a resposta tem status "success"

    Cenário: ID de item removido
      Dado o plano da história em montagem, sem pesos
      Quando a IA remove a linha 2 e cria a linha "Estudos"
      Então a linha "Estudos" recebe o ID 3

  Regra: Um comando recusado não grava nada e diz como corrigir

    Esquema do Cenário: Comando recusado
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia <comando>
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"
      E o plano continua como estava

      Exemplos: Item acima
        | comando                                                                    | mensagem                                                                |
        | definir_objetivo(linha=9, nome="Viajar", descricao="Conhecer lugares")     | A linha 9 não existe. Crie a linha ou informe um ID existente.          |
        | definir_indicador(nome="Cafés", descricao="Cafés tomados", tipo="contagem") | Falta o ID do objetivo. Informe o campo objetivo.                       |
        | definir_metrica(indicador=99, inicio="2027-01-01", fim="2027-06-30", valor=12) | O indicador 99 não existe. Crie o indicador ou informe um ID existente. |

      Exemplos: Nomes e textos
        | comando                                                             | mensagem                                                                                 |
        | definir_linha(plano=1, nome="Carreira", descricao="Outra")          | O plano 1 já tem a linha Carreira, com o ID 1. Use outro nome ou corrija a linha 1.      |
        | definir_linha(plano=1, nome="", descricao="Teste")                  | Falta o nome. Informe o campo nome.                                                      |
        | definir_linha(plano=1, nome=<101 letras>, descricao="Teste")        | O nome tem 101 caracteres, e o limite é 100. Use um nome mais curto.                     |
        | definir_linha(plano=1, nome="Casa", descricao=<1001 letras>)        | A descrição tem 1.001 caracteres, e o limite é 1.000. Use uma descrição mais curta.      |

      Exemplos: Indicadores
        | comando                                                                                                | mensagem                                              |
        | definir_indicador(objetivo=3, nome="Corrida", descricao="Maior distância", tipo="medida", unidade="km") | Falta a direção. Informe maior ou menor.              |
        | definir_indicador(objetivo=3, nome="Sono", descricao="Horas de sono", tipo="nota")                     | O tipo nota não existe. Use contagem ou medida.       |

      Exemplos: Métricas
        | comando                                                                         | mensagem                                                                                                         |
        | definir_metrica(indicador=1, inicio="2027-01-01", fim="2027-06-30", valor=15)   | O indicador 1 já tem uma métrica de 01/01/2027 a 30/06/2027, com o ID 1. Corrija a métrica 1 ou use outro período. |
        | definir_metrica(indicador=1, inicio="2027-06-30", fim="2027-01-01", valor=5)    | O fim, 01/01/2027, é anterior ao início, 30/06/2027. Corrija as datas.                                           |
        | definir_metrica(indicador=1, inicio="2027-10-01", fim="2028-01-31", valor=5)    | O fim, 31/01/2028, está fora do ano do plano, 2027. Use datas de 01/01/2027 a 31/12/2027.                        |
        | definir_metrica(indicador=1, inicio="2027-01-01", fim="2027-03-31", valor=2.5)  | Uma contagem precisa de um número inteiro a partir de 1. O valor informado foi 2,5.                              |

      Exemplos: Planos
        | comando                 | mensagem                                                                                                    |
        | iniciar_plano(ano=2025) | O ano de 2025 já terminou. Informe 2026 ou um ano seguinte.                                                 |
        | iniciar_plano(ano=2028) | O plano de 2027 já está em montagem, com o ID 1. Conclua ou remova esse plano antes de iniciar outro.       |

  Regra: Itens em montagem podem ser corrigidos e removidos

    Cenário: Corrigir o valor de uma métrica
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia corrigir_item(tipo="metrica", id=1, valor=10)
      Então o ver_plano mostra a métrica 1 com valor 10

    Cenário: Correção que quebra uma regra
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia corrigir_item(tipo="metrica", id=1, valor=2.5)
      Então a resposta tem status "error"
      E a mensagem é "Uma contagem precisa de um número inteiro a partir de 1. O valor informado foi 2,5."
      E o plano continua como estava

    Cenário: Remover uma linha remove o que está abaixo dela
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia remover_item(tipo="linha", id=1)
      Então a resposta conta 1 linha, 2 objetivos, 4 indicadores e 8 métricas removidos
      E o ver_plano mostra só a linha "Pessoal"

    Cenário: Abandonar o plano
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia remover_item(tipo="plano", id=1)
      E a IA envia iniciar_plano(ano=2027)
      Então o plano novo recebe o ID 2 e não tem nenhuma linha

  Regra: O que foi registrado numa conversa continua em outra

    Cenário: Outra IA continua a montagem
      Dado o plano da história em montagem, sem pesos
      E uma nova IA conectada
      Quando a nova IA envia iniciar_plano(ano=2027)
      Então a mensagem é "O plano de 2027 já está em montagem, com o ID 1. Use ver_plano para continuar."
      E o ver_plano do plano 1 mostra 2 linhas, 4 objetivos, 8 indicadores e 16 métricas, com os IDs
      E o que falta é "Definir os pesos das linhas."

    Cenário: Duas IAs montam o plano ao mesmo tempo
      Dado o plano da história em montagem, sem pesos
      E uma nova IA conectada
      Quando cada IA cria 20 linhas com nomes diferentes ao mesmo tempo
      Então as 40 linhas aparecem no ver_plano com IDs diferentes

  Regra: Os pesos das linhas somam 100% e se dividem por igual

    Cenário: Divisão do peso
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia definir_pesos(plano=1, pesos={1: 70, 2: 30})
      Então o ver_plano mostra estes pesos:
        | linha    | cada indicador | cada métrica |
        | Carreira | 17,5           | 8,75         |
        | Pessoal  | 7,5            | 3,75         |

    Esquema do Cenário: Pesos recusados
      Dado o plano da história em montagem, sem pesos
      Quando a IA envia definir_pesos(plano=1, pesos=<pesos>)
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"
      E nenhuma linha tem peso

      Exemplos:
        | pesos                | mensagem                                                                                          |
        | {1: 70, 2: 25}       | Os pesos somam 95%. Faltam 5% para chegar a 100%.                                                 |
        | {1: 70, 2: 32.5}     | Os pesos somam 102,5%. Sobram 2,5% acima de 100%.                                                 |
        | {1: 100}             | Falta o peso da linha 2, Pessoal. Informe o peso de todas as linhas.                              |
        | {1: 100, 2: 0}       | O peso da linha 2, Pessoal, precisa ser maior que zero. Informe outro peso ou remova a linha.     |
        | {1: 70.25, 2: 29.75} | O peso aceita até uma casa decimal. Corrija os pesos das linhas 1 e 2.                            |

  Regra: O plano só é concluído quando está completo

    Cenário: Concluir antes do ano
      Dado o plano da história em montagem, com pesos 70 e 30
      Quando a IA envia concluir_plano(plano=1)
      Então a resposta tem status "success" e nenhuma métrica encerrada
      E o ver_plano mostra o estado "valendo"

    Cenário: Concluir com itens faltando
      Dado o plano da história em montagem, sem pesos
      E uma linha "Estudos" com o objetivo "Aprender um idioma" e o indicador "Aulas", sem métrica
      Quando a IA envia concluir_plano(plano=1)
      Então a resposta tem status "error"
      E a mensagem é "O plano 1 ainda não pode ser concluído. Resolva o que falta e tente de novo."
      E o que falta é:
        | O indicador 9, Aulas, não tem métrica. Defina uma métrica ou remova o indicador. |
        | Definir os pesos das linhas.                                                     |

    Cenário: Linha nova depois dos pesos
      Dado o plano da história em montagem, com pesos 70 e 30
      E uma linha "Estudos" completa, sem peso
      Quando a IA envia concluir_plano(plano=1)
      Então a resposta tem status "error"
      E o que falta é "Definir os pesos das linhas."

    Cenário: Concluir com o ano em andamento
      Dado o plano da história em montagem, com pesos 70 e 30
      E a data "2027-07-10"
      Quando a IA envia concluir_plano(plano=1)
      Então a resposta tem status "success" e as métricas encerradas 1, 3, 5, 7, 9, 11, 13 e 15

    Esquema do Cenário: Montar depois de concluir
      Dado o plano da história concluído
      Quando a IA envia <comando>
      Então a mensagem é "O plano 1 já foi concluído, e a montagem terminou. Use ver_plano para consultá-lo."
      E o plano continua como estava

      Exemplos:
        | comando                                                                    |
        | definir_linha(plano=1, nome="Estudos", descricao="Aprender coisas novas")  |
        | corrigir_item(tipo="metrica", id=1, valor=10)                              |
        | remover_item(tipo="plano", id=1)                                           |
        | definir_pesos(plano=1, pesos={1: 60.5, 2: 39.5})                           |

  Regra: O plano é encerrado sozinho no fim do ano

    Esquema do Cenário: Virada do ano
      Dado o plano da história <situação>
      E a data "<data>"
      Quando a IA envia ver_plano(plano=1)
      Então o estado é "<estado>"

      Exemplos:
        | situação                       | data       | estado      |
        | concluído                      | 2027-12-31 | valendo     |
        | concluído                      | 2028-01-01 | encerrado   |
        | em montagem, com pesos 70 e 30 | 2027-12-31 | em montagem |
        | em montagem, com pesos 70 e 30 | 2028-01-01 | encerrado   |

    Cenário: Concluir um plano encerrado
      Dado o plano da história em montagem, com pesos 70 e 30
      E a data "2028-01-05"
      Quando a IA envia concluir_plano(plano=1)
      Então a mensagem é "O plano 1, de 2027, foi encerrado no fim do ano e só pode ser consultado. Inicie um plano para o ano atual."

    Cenário: Próximo ano com um plano valendo
      Dado o plano da história concluído
      E a data "2027-12-01"
      E um plano de 2028 completo, com o ID 2
      Quando a IA envia concluir_plano(plano=2)
      Então a mensagem é "O plano 1, de 2027, vale até 31/12/2027, e só um plano vale por vez. Conclua o plano 2 a partir de 01/01/2028."

    Cenário: Próximo ano depois da virada
      Dado o plano da história concluído
      E um plano de 2028 completo, com o ID 2
      E a data "2028-01-01"
      Quando a IA envia concluir_plano(plano=2)
      Então a resposta tem status "success" e nenhuma métrica encerrada
