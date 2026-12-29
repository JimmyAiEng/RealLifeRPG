# language: pt
Funcionalidade: Mudar um plano que está valendo
  Os comandos da montagem funcionam no plano que está valendo, com um motivo, e cada mudança fica no histórico.

  Regra: Uma correção mostra o antes e o depois

    Cenário: Reduzir uma métrica
      Dado o plano da história concluído
      E a data "2027-07-20"
      E estes registros:
        | indicador | data       | valor | texto               |
        | 1         | 2027-07-15 | 2     | Dois cafés em julho |
      Quando a IA envia corrigir_item(tipo="metrica", id=2, valor=8, motivo="Doze cafés neste semestre é demais")
      Então a resposta mostra antes {valor: 12, progresso: "16,66%"} e depois {valor: 8, progresso: "25%"}
      E o ver_plano mostra a métrica 2 com valor 8

    Cenário: Mudar uma métrica que já terminou
      Dado o plano da história concluído
      E a data "2027-07-20"
      E estes registros:
        | indicador | data       | valor | texto                  |
        | 1         | 2027-06-25 | 9     | Nove cafés no semestre |
      Quando a IA envia corrigir_item(tipo="metrica", id=1, valor=9, motivo="Doze cafés eram demais")
      Então a resposta mostra antes {valor: 12, progresso: "75%"} e depois {valor: 9, progresso: "100%"}

    Cenário: Mudar o período de uma métrica
      Dado o plano da história concluído
      E a data "2027-07-20"
      E estes registros:
        | indicador | data       | valor | texto               |
        | 1         | 2027-06-25 | 3     | Três cafés em junho |
      Quando a IA envia corrigir_item(tipo="metrica", id=2, inicio="2027-06-01", motivo="O semestre começou antes")
      Então a resposta mostra antes {inicio: "2027-07-01", progresso: "0%"} e depois {inicio: "2027-06-01", progresso: "25%"}

    Cenário: Corrigir um nome
      Dado o plano da história concluído
      E a data "2027-07-20"
      Quando a IA envia corrigir_item(tipo="indicador", id=1, nome="Cafés com colegas", motivo="O nome fica mais claro")
      Então a resposta mostra antes {nome: "Cafés"} e depois {nome: "Cafés com colegas"}

    Cenário: Mudar antes de o ano começar
      Dado o plano da história concluído
      E a data "2026-12-30"
      Quando a IA envia corrigir_item(tipo="metrica", id=1, valor=10, motivo="Doze cafés eram demais")
      Então a resposta mostra antes {valor: 12, progresso: "0%"} e depois {valor: 10, progresso: "0%"}

  Regra: Um item sem métrica não conta até ficar completo

    Cenário: Criar um indicador
      Dado o plano da história concluído
      E a data "2027-07-20"
      Quando a IA envia definir_indicador(objetivo=1, nome="Palestras", descricao="Palestras dadas", tipo="contagem", motivo="Quero dar palestras")
      Então a resposta tem status "success" e ID 9
      E o que falta no ver_plano é "O indicador 9, Palestras, não tem métrica. Defina uma métrica ou remova o indicador."
      E o ver_plano mostra estes pesos:
        | item        | peso |
        | indicador 1 | 17,5 |
        | métrica 1   | 8,75 |
        | indicador 9 | nulo |
      Quando a IA envia definir_metrica(indicador=9, inicio="2027-07-20", fim="2027-12-31", valor=2, motivo="Quero dar palestras")
      Então a resposta tem status "success" e ID 17
      E não falta nada no ver_plano
      E o ver_plano mostra estes pesos:
        | item        | peso  |
        | indicador 1 | 11,67 |
        | métrica 1   | 5,83  |
        | indicador 9 | 11,67 |
        | métrica 17  | 11,67 |

    Cenário: Criar uma linha
      Dado o plano da história concluído
      E a data "2027-07-20"
      Quando a IA cria a linha 3, "Estudos", com o objetivo 5, o indicador 9, "Aulas", e a métrica 17, com motivo
      Então o que falta no ver_plano é "Definir os pesos das linhas."
      E o ver_plano mostra estes pesos:
        | item    | peso |
        | linha 1 | 70   |
        | linha 2 | 30   |
        | linha 3 | nulo |
      Quando a IA envia definir_pesos(plano=1, pesos={1: 50, 2: 25, 3: 25}, motivo="Estudos passa a ter um quarto do ano")
      Então a resposta mostra antes {1: 70, 2: 30, 3: nulo} e depois {1: 50, 2: 25, 3: 25}
      E não falta nada no ver_plano
      E o ver_plano mostra estes pesos:
        | item        | peso |
        | indicador 1 | 12,5 |
        | indicador 5 | 6,25 |
        | métrica 17  | 25   |

    Cenário: Remover a última métrica de um indicador
      Dado o plano da história concluído
      E a data "2027-07-20"
      Quando a IA remove as métricas 15 e 16, de Viagens curtas, com motivo
      Então o que falta no ver_plano é "O indicador 8, Viagens curtas, não tem métrica. Defina uma métrica ou remova o indicador."
      E o ver_plano mostra estes pesos:
        | item        | peso |
        | indicador 5 | 7,5  |
        | indicador 8 | nulo |

  Regra: Remover tira o item do plano e guarda os registros

    Cenário: Remover um indicador com registros
      Dado o plano da história concluído
      E a data "2027-07-20"
      E estes registros:
        | indicador | data       | valor | texto                  |
        | 8         | 2027-04-10 | 1     | Fim de semana na praia |
      Quando a IA envia remover_item(tipo="indicador", id=8, motivo="Desisti das viagens curtas")
      Então a resposta conta 1 indicador e 2 métricas removidos, com 1 registro
      E o ver_plano e o listar_indicadores não mostram o indicador 8
      E o ver_plano mostra estes pesos:
        | item        | peso |
        | indicador 5 | 7,5  |
        | métrica 9   | 3,75 |

    Cenário: Remover uma métrica mantém os registros do indicador
      Dado o plano da história concluído
      E a data "2027-07-20"
      E estes registros:
        | indicador | data       | valor | texto               |
        | 1         | 2027-07-15 | 2     | Dois cafés em julho |
      Quando a IA envia remover_item(tipo="metrica", id=2, motivo="Vou medir por trimestre")
      Então a resposta conta 1 métrica removida, com 0 registros
      Quando a IA envia definir_metrica(indicador=1, inicio="2027-07-01", fim="2027-09-30", valor=4, motivo="Vou medir por trimestre")
      Então o listar_indicadores mostra a métrica 17 com atual 2 e progresso "50%"

    Cenário: Remover uma linha
      Dado o plano da história concluído
      E a data "2027-07-20"
      Quando a IA envia remover_item(tipo="linha", id=2, motivo="Vou me dedicar só à carreira")
      Então a resposta conta 1 linha, 2 objetivos, 4 indicadores e 8 métricas removidos, com 0 registros
      E o que falta no ver_plano é "Definir os pesos das linhas."
      Quando a IA envia definir_pesos(plano=1, pesos={1: 100}, motivo="Só ficou a linha Carreira")
      Então a resposta mostra antes {1: 70} e depois {1: 100}
      E não falta nada no ver_plano

    Cenário: Criar de novo um item removido
      Dado o plano da história concluído
      E a data "2027-07-20"
      E estes registros:
        | indicador | data       | valor | texto                  |
        | 8         | 2027-07-10 | 1     | Fim de semana na praia |
      E o indicador 8, Viagens curtas, removido com motivo
      Quando a IA cria no objetivo 4 o indicador "Viagens curtas", com uma métrica de "2027-07-01" a "2027-12-31" e valor 1, com motivo
      Então o indicador novo recebe o ID 9
      E o listar_indicadores mostra a métrica 17 com atual 0 e progresso "0%"

    Cenário: Registrar num indicador removido
      Dado o plano da história concluído
      E a data "2027-07-20"
      E o indicador 8, Viagens curtas, removido com motivo
      Quando a IA envia registrar_valor(indicador=8, data="2027-07-20", valor=1, texto="Fui à praia")
      Então a mensagem é "O indicador 8 não existe. Use listar_indicadores para ver os IDs."

  Regra: Cada mudança fica no histórico

    Cenário: Ver as mudanças em ordem
      Dado o plano da história concluído
      E a data "2027-07-20"
      Quando a IA envia corrigir_item(tipo="metrica", id=2, valor=8, motivo="Doze cafés neste semestre é demais")
      E a IA envia definir_metrica(indicador=1, inicio="2027-01-01", fim="2027-12-31", valor=20, motivo="Quero ver o ano todo")
      E a data passa a ser "2027-08-02"
      E a IA envia remover_item(tipo="indicador", id=8, motivo="Desisti das viagens curtas")
      E a IA envia definir_pesos(plano=1, pesos={1: 60.5, 2: 39.5}, motivo="Mais tempo para a linha Pessoal")
      Então o ver_mudancas do plano 1 mostra:
        | data       | comando         | item                        | antes                                                                             | depois                                               | motivo                             |
        | 2027-07-20 | corrigir_item   | métrica 2, de Cafés         | {valor: 12}                                                                       | {valor: 8}                                           | Doze cafés neste semestre é demais |
        | 2027-07-20 | definir_metrica | métrica 17, de Cafés        | nulo                                                                              | {inicio: "2027-01-01", fim: "2027-12-31", valor: 20} | Quero ver o ano todo               |
        | 2027-08-02 | remover_item    | indicador 8, Viagens curtas | {nome: "Viagens curtas", descricao: "Viagens de até três dias", tipo: "contagem"} | nulo                                                 | Desisti das viagens curtas         |
        | 2027-08-02 | definir_pesos   | pesos das linhas            | {1: 70, 2: 30}                                                                    | {1: 60.5, 2: 39.5}                                   | Mais tempo para a linha Pessoal    |

    Cenário: A montagem não entra no histórico
      Dado o plano da história em montagem, com pesos 70 e 30
      Quando a IA envia corrigir_item(tipo="metrica", id=1, valor=10)
      E a IA envia concluir_plano(plano=1)
      Então o ver_mudancas do plano 1 não mostra nenhuma mudança

    Cenário: Histórico de um plano que não existe
      Dado o plano da história concluído
      Quando a IA envia ver_mudancas(plano=9)
      Então a mensagem é "O plano 9 não existe. Crie o plano ou informe um ID existente."

  Regra: Uma mudança recusada não altera o plano nem o histórico

    Esquema do Cenário: Mudança recusada
      Dado o plano da história concluído
      E a data "2027-07-20"
      Quando a IA envia <comando>
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"
      E o plano e o histórico continuam como estavam

      Exemplos: Motivo
        | comando                                                                   | mensagem                                                                             |
        | corrigir_item(tipo="metrica", id=2, valor=8)                              | O plano 1 está valendo, e toda mudança precisa de um motivo. Informe o campo motivo. |
        | definir_linha(plano=1, nome="Estudos", descricao="Aprender coisas novas") | O plano 1 está valendo, e toda mudança precisa de um motivo. Informe o campo motivo. |
        | remover_item(tipo="indicador", id=8, motivo="  ")                         | O plano 1 está valendo, e toda mudança precisa de um motivo. Informe o campo motivo. |
        | definir_pesos(plano=1, pesos={1: 60.5, 2: 39.5})                          | O plano 1 está valendo, e toda mudança precisa de um motivo. Informe o campo motivo. |
        | corrigir_item(tipo="metrica", id=2, valor=8, motivo=<1001 letras>)        | O motivo tem 1.001 caracteres, e o limite é 1.000. Use um motivo mais curto.         |

      Exemplos: Regras do plano
        | comando                                                              | mensagem                                                                                  |
        | corrigir_item(tipo="metrica", id=2, valor=12, motivo="Conferência")  | A correção não muda nada na métrica 2. Confira os valores.                                |
        | corrigir_item(tipo="metrica", id=2, valor=2.5, motivo="Menos cafés") | Uma contagem precisa de um número inteiro a partir de 1. O valor informado foi 2,5.       |
        | definir_pesos(plano=1, pesos={1: 70, 2: 25}, motivo="Menos peso")    | Os pesos somam 95%. Faltam 5% para chegar a 100%.                                         |
        | remover_item(tipo="plano", id=1, motivo="Quero recomeçar")           | O plano 1 já foi concluído e não pode ser removido. Remova só os itens que não quer mais. |

    Cenário: Definir pesos com uma linha incompleta
      Dado o plano da história concluído
      E a data "2027-07-20"
      E a linha 3, "Estudos", criada com motivo e sem nenhuma métrica
      Quando a IA envia definir_pesos(plano=1, pesos={1: 50, 2: 25, 3: 25}, motivo="Dar espaço a Estudos")
      Então a mensagem é "A linha 3, Estudos, ainda não tem métrica. Complete ou remova a linha antes de definir os pesos."
      E o plano e o histórico continuam como estavam

    Cenário: Remover a única linha
      Dado o plano da história concluído
      E a data "2027-07-20"
      E a linha 2, Pessoal, removida com motivo
      Quando a IA envia remover_item(tipo="linha", id=1, motivo="Mudei de ideia")
      Então a mensagem é "A linha 1, Carreira, é a única do plano e não pode ser removida. Crie outra linha antes."
      E o plano e o histórico continuam como estavam

    Cenário: Corrigir um item removido
      Dado o plano da história concluído
      E a data "2027-07-20"
      E o indicador 8, Viagens curtas, removido com motivo
      Quando a IA envia corrigir_item(tipo="indicador", id=8, nome="Viagens", motivo="Nome curto")
      Então a mensagem é "O indicador 8 não existe. Crie o indicador ou informe um ID existente."
      E o plano e o histórico continuam como estavam

  Regra: O estado do plano define se a mudança é aceita

    Cenário: Montar o plano do próximo ano continua sem motivo
      Dado o plano da história concluído
      E a data "2027-12-01"
      E o plano 2, de 2028, em montagem
      Quando a IA envia definir_linha(plano=2, nome="Carreira", descricao="Desenvolvimento da carreira")
      Então a resposta tem status "success" e ID 3
      E o ver_mudancas do plano 2 não mostra nenhuma mudança

    Cenário: Plano encerrado
      Dado o plano da história concluído
      E a data "2027-07-20"
      E a métrica 2 corrigida para 8, com motivo
      E a data "2028-01-05"
      Quando a IA envia corrigir_item(tipo="metrica", id=2, valor=6, motivo="Oito cafés eram demais")
      Então a mensagem é "O plano 1, de 2027, foi encerrado no fim do ano e só pode ser consultado. Inicie um plano para o ano atual."
      E o ver_mudancas do plano 1 mostra 1 mudança

  Regra: O servidor orienta a IA a pedir o sim antes de mudar

    Cenário: Orientação nas instruções
      Dado o plano da história concluído
      Quando uma IA se conecta
      Então as instruções do servidor contêm:
        """
        Quando o plano já estiver valendo, mostre à pessoa o que vai mudar e peça o sim antes de enviar corrigir_item, remover_item ou um comando definir. Em motivo, use as palavras da pessoa.
        """
