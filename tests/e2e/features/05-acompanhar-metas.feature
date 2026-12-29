# language: pt
Funcionalidade: Acompanhar métricas
  A pessoa pergunta como está no ano, no mês ou no trimestre, e a IA mostra o que foi conquistado e o que ficou para trás.

  Os registros do primeiro semestre são estes, nesta ordem:
    indicador 1, Cafés: 9 em 2027-03-15 e 3 em 2027-06-20
    indicador 2, Eventos: 1 em 2027-05-10
    indicador 3, Simulados: 3 em 2027-05-20
    indicador 5, Peso: 89 em 2027-02-10 e 87 em 2027-06-10
    indicador 6, Barras seguidas: 1 em 2027-02-10 e 5 em 2027-05-15
    indicador 7, Livros lidos: 3 em 2027-06-05
    indicador 8, Viagens curtas: 1 em 2027-04-10
  Os registros de agosto são estes:
    indicador 1, Cafés: 3 em 2027-08-12
    indicador 5, Peso: 83.5 em 2027-08-20

  Regra: O andamento do ano separa o que encerrou do que está em andamento

    Cenário: Andamento em agosto
      Dado o plano da história concluído
      E a data "2027-08-31"
      E os registros do primeiro semestre
      E os registros de agosto
      Quando a IA envia ver_andamento()
      Então a resposta traz o plano 1, o ano 2027, o estado "valendo" e hoje "2027-08-31"
      E as métricas encerradas valem "50%", com "33,12%" conquistado
      E as métricas em andamento valem "50%", com "4,06%" conquistado
      E o conquistado é:
        | item     | total  | encerradas | em andamento |
        | plano    | 37,18% | 33,12%     | 4,06%        |
        | Carreira | 24,06% | 21,87%     | 2,18%        |
        | Pessoal  | 13,12% | 11,25%     | 1,87%        |
      E cada linha tem metade do peso dela em encerradas e metade em andamento

    Esquema do Cenário: A métrica encerra no dia seguinte ao fim dela
      Dado o plano da história concluído
      E a data "<data>"
      E os registros do primeiro semestre
      Quando a IA envia ver_andamento()
      Então as métricas encerradas valem "<peso>", com "<conquistado>" conquistado
      E as métricas em atraso são "<atrasos>"

      Exemplos:
        | data       | peso | conquistado | atrasos     |
        | 2027-06-30 | 0%   | 0%          |             |
        | 2027-07-01 | 50%  | 33,12%      | 7, 3, 9, 13 |

    Cenário: Antes de o ano começar
      Dado o plano da história concluído
      E a data "2026-12-28"
      Quando a IA envia ver_andamento()
      Então o plano tem "0%" conquistado, "0%" encerrado e "0%" em andamento
      E não há atrasos

  Regra: Atraso é uma métrica encerrada com menos de 100%

    Cenário: O que ficou para trás
      Dado o plano da história concluído
      E a data "2027-07-10"
      E os registros do primeiro semestre
      Quando a IA envia ver_andamento()
      Então os atrasos são, em ordem:
        | métrica | indicador | nome          | inicio     | fim        | atual | alvo | progresso | faltou |
        | 7       | 4         | Certificações | 2027-01-01 | 2027-06-30 | 0     | 1    | 0%        | 8,75%  |
        | 3       | 2         | Eventos       | 2027-01-01 | 2027-06-30 | 1     | 2    | 50%       | 4,37%  |
        | 9       | 5         | Peso          | 2027-01-01 | 2027-06-30 | 87    | 85   | 50%       | 1,87%  |
        | 13      | 7         | Livros lidos  | 2027-01-01 | 2027-06-30 | 3     | 6    | 50%       | 1,87%  |

    Cenário: Semestre sem nenhum registro
      Dado o plano da história concluído
      E a data "2027-07-01"
      Quando a IA envia ver_andamento()
      Então as métricas em atraso são "1, 3, 5, 7, 9, 11, 13, 15"
      E a métrica 9 aparece com atual nulo e progresso "0%"

    Cenário: Um fato lembrado depois corrige o atraso
      Dado o plano da história concluído
      E a data "2027-07-10"
      E os registros do primeiro semestre
      Quando a IA envia registrar_valor(indicador=4, data="2027-06-15", valor=1, texto="Passei na prova")
      E a IA envia ver_andamento()
      Então as métricas encerradas valem "50%", com "41,87%" conquistado
      E as métricas em atraso são "3, 9, 13"

    Cenário: Um fato de depois do prazo não corrige o atraso
      Dado o plano da história concluído
      E a data "2027-07-10"
      E os registros do primeiro semestre
      Quando a IA envia registrar_valor(indicador=2, data="2027-07-08", valor=1, texto="Fui a um evento")
      E a IA envia ver_andamento()
      Então as métricas em andamento valem "50%", com "4,37%" conquistado
      E as métricas em atraso são "7, 3, 9, 13"

    Cenário: Um registro de zero não corrige o atraso
      Dado o plano da história concluído
      E a data "2027-07-10"
      E os registros do primeiro semestre
      Quando a IA envia registrar_valor(indicador=4, data="2027-06-30", valor=0, texto="Nenhuma certificação")
      E a IA envia ver_andamento()
      Então as métricas em atraso são "7, 3, 9, 13"

    Cenário: Uma medida lembrada depois muda também o período seguinte
      Dado o plano da história concluído
      E a data "2027-08-31"
      E os registros do primeiro semestre
      E os registros de agosto
      Quando a IA envia registrar_valor(indicador=5, data="2027-06-25", valor=85, texto="Em 25 de junho, eu estava com 85")
      E a IA envia ver_andamento()
      Então as métricas em andamento valem "50%", com "3,31%" conquistado
      E as métricas em atraso são "7, 3, 13"

  Regra: Um período mostra o avanço entre duas datas

    Esquema do Cenário: Avanço no período
      Dado o plano da história concluído
      E a data "2027-08-31"
      E os registros do primeiro semestre
      E os registros de agosto
      Quando a IA envia ver_andamento(inicio="<inicio>", fim="<fim>")
      Então a resposta traz o início "<inicio>" e o fim "<fim>"
      E o avanço é "<plano>" no plano, "<carreira>" em Carreira e "<pessoal>" em Pessoal

      Exemplos:
        | inicio     | fim        | plano  | carreira | pessoal |
        | 2027-06-01 | 2027-06-30 | 5,93%  | 2,18%    | 3,75%   |
        | 2027-04-01 | 2027-06-30 | 26,56% | 15,31%   | 11,25%  |
        | 2027-07-01 | 2027-07-31 | 0%     | 0%       | 0%      |
        | 2027-08-01 | 2027-08-31 | 4,06%  | 2,18%    | 1,87%   |
        | 2027-01-01 | 2027-12-31 | 37,18% | 24,06%   | 13,12%  |

    Esquema do Cenário: Métricas que terminam no período
      Dado o plano da história concluído
      E a data "2027-08-31"
      E os registros do primeiro semestre
      E os registros de agosto
      Quando a IA envia ver_andamento(inicio="<inicio>", fim="<fim>")
      Então as métricas encerradas valem "<peso>", com "<conquistado>" conquistado
      E as métricas em atraso são "<atrasos>"

      Exemplos:
        | inicio     | fim        | peso | conquistado | atrasos     |
        | 2027-06-01 | 2027-06-30 | 50%  | 33,12%      | 7, 3, 9, 13 |
        | 2027-08-01 | 2027-08-31 | 0%   | 0%          |             |

    Cenário: Mês que ainda não terminou
      Dado o plano da história concluído
      E a data "2027-08-15"
      E os registros do primeiro semestre
      E estes registros:
        | indicador | data       | valor | texto                |
        | 1         | 2027-08-12 | 3     | Três cafés em agosto |
      Quando a IA envia ver_andamento(inicio="2027-08-01", fim="2027-08-31")
      Então o avanço é "2,18%" no plano, "2,18%" em Carreira e "0%" em Pessoal

    Cenário: Uma medida que piora dá avanço negativo
      Dado o plano da história concluído
      E a data "2027-09-30"
      E os registros do primeiro semestre
      E os registros de agosto
      E estes registros:
        | indicador | data       | valor | texto              |
        | 5         | 2027-09-15 | 85.25 | Estou com 85,25 kg |
      Quando a IA envia ver_andamento(inicio="2027-09-01", fim="2027-09-30")
      Então o avanço é "-0,93%" no plano, "0%" em Carreira e "-0,93%" em Pessoal

  Regra: O andamento usa o plano como ele está hoje

    Cenário: Métrica encerrada que muda
      Dado o plano da história concluído
      E a data "2027-07-10"
      E os registros do primeiro semestre
      Quando a IA envia corrigir_item(tipo="metrica", id=3, valor=1, motivo="Só houve um evento no semestre")
      E a IA envia ver_andamento()
      Então as métricas encerradas valem "50%", com "37,5%" conquistado
      E as métricas em atraso são "7, 9, 13"

    Cenário: Itens que ainda não contam
      Dado o plano da história concluído
      E a data "2027-07-10"
      E os registros do primeiro semestre
      E o indicador "Palestras" criado em Carreira, sem métrica
      E a linha "Estudos" criada, completa e sem peso
      Quando a IA envia ver_andamento()
      Então as métricas encerradas valem "50%", com "33,12%" conquistado
      E a resposta mostra só as linhas "Carreira" e "Pessoal"
      E as métricas em atraso são "7, 3, 9, 13"

  Regra: O resultado continua disponível depois do fim do ano

    Cenário: Resultado do ano
      Dado o plano da história concluído
      E a data "2027-12-31"
      E os registros do primeiro semestre
      E os registros de agosto
      Quando a data passa a ser "2028-01-05"
      E a IA envia ver_andamento(plano=1)
      Então o estado é "encerrado"
      E as métricas encerradas valem "100%", com "37,18%" conquistado
      E as métricas em andamento valem "0%", com "0%" conquistado
      E as métricas em atraso são "7, 4, 6, 8, 2, 3, 12, 14, 16, 9, 13, 10"

    Cenário: Um mês de um plano encerrado
      Dado o plano da história concluído
      E a data "2027-12-31"
      E os registros do primeiro semestre
      E os registros de agosto
      Quando a data passa a ser "2028-01-05"
      E a IA envia ver_andamento(plano=1, inicio="2027-08-01", fim="2027-08-31")
      Então o avanço é "4,06%" no plano, "2,18%" em Carreira e "1,87%" em Pessoal

  Regra: Um pedido recusado diz como corrigir

    Esquema do Cenário: Pedido recusado
      Dado o plano da história concluído
      E a data "2027-08-31"
      Quando a IA envia ver_andamento(<campos>)
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"

      Exemplos:
        | campos                                 | mensagem                                                                                                               |
        | inicio="2027-08-01"                    | Falta o fim do período. Informe o início e o fim, ou nenhum dos dois para ver o ano.                                   |
        | fim="2027-08-31"                       | Falta o início do período. Informe o início e o fim, ou nenhum dos dois para ver o ano.                                |
        | inicio="08/2027", fim="2027-08-31"     | A data 08/2027 não está no formato esperado. Use AAAA-MM-DD, como 2027-08-31.                                          |
        | inicio="2027-08-31", fim="2027-08-01"  | O fim, 01/08/2027, é anterior ao início, 31/08/2027. Corrija as datas.                                                 |
        | inicio="2027-12-01", fim="2028-01-31"  | O fim, 31/01/2028, está fora do ano do plano, 2027. Use datas de 01/01/2027 a 31/12/2027.                              |
        | inicio="2026-12-01", fim="2027-01-31"  | O início, 01/12/2026, está fora do ano do plano, 2027. Use datas de 01/01/2027 a 31/12/2027.                           |
        | inicio="2027-09-01", fim="2027-09-30"  | O período ainda não começou: hoje é 31/08/2027. Informe um período que já começou, ou nenhuma data para ver o ano.     |
        | plano=9                                | O plano 9 não existe. Crie o plano ou informe um ID existente.                                                         |
        | plano="Carreira"                       | O ID do plano precisa ser um número inteiro. Informe um ID existente.                                                  |

    Esquema do Cenário: Nenhum plano com andamento
      Dado <situação>
      E a data "<data>"
      Quando a IA envia ver_andamento(<campos>)
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"

      Exemplos:
        | situação                                                | data       | campos  | mensagem                                                                                                         |
        | um banco vazio                                          | 2027-02-10 |         | Nenhum plano está valendo. Monte um plano com iniciar_plano e conclua a montagem.                                |
        | o plano da história em montagem, com pesos 70 e 30      | 2027-02-10 |         | O plano de 2027 ainda está em montagem, com o ID 1. Conclua o plano antes de ver o andamento.                    |
        | o plano da história em montagem, com pesos 70 e 30      | 2027-02-10 | plano=1 | O plano de 2027 ainda está em montagem, com o ID 1. Conclua o plano antes de ver o andamento.                    |
        | o plano da história concluído                           | 2028-01-05 |         | Nenhum plano está valendo. O plano de 2027 foi encerrado: para ver o resultado dele, informe plano=1.            |
        | o plano da história em montagem, com pesos 70 e 30      | 2028-01-05 | plano=1 | O plano 1, de 2027, foi encerrado sem ser concluído e não tem andamento. Use ver_plano para consultá-lo.         |

  Regra: A IA é orientada ao conectar

    Cenário: Orientação nas instruções
      Dado o plano da história concluído
      Quando uma IA se conecta
      Então as instruções do servidor contêm:
        """
        Quando a pessoa perguntar como está, chame ver_andamento. Para um mês ou trimestre, informe inicio e fim. Um atraso só se corrige com um registro na data em que o fato ocorreu, dentro do período da métrica. Mostre os números em tom neutro e deixe a pessoa escolher o próximo passo.
        """

