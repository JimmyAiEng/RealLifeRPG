# language: pt
Funcionalidade: Registrar valores por conversa
  A IA conectada consulta os indicadores do plano que está valendo e registra o que a pessoa conta.

  Regra: A IA descobre os indicadores antes de registrar

    Cenário: Orientação ao conectar
      Dado o plano da história concluído
      Quando uma IA se conecta
      Então as instruções do servidor pedem listar_indicadores antes de registrar

    Cenário: Listar os indicadores do plano que está valendo
      Dado o plano da história concluído
      E a data "2027-02-10"
      Quando a IA envia listar_indicadores()
      Então a resposta traz o plano 1, o ano 2027, hoje "2027-02-10" e os indicadores 1 a 8
      E cada indicador traz nome, descrição, linha, objetivo e tipo
      E estes indicadores mostram:
        | indicador | unidade | direcao | métrica | inicio     | fim        | atual | alvo | progresso |
        | 1         |         |         | 1       | 2027-01-01 | 2027-06-30 | 0     | 12   | 0%        |
        | 5         | kg      | menor   | 9       | 2027-01-01 | 2027-06-30 | nulo  | 85   | 0%        |

    Cenário: A lista acompanha a data e os registros
      Dado o plano da história concluído
      E a data "2027-08-15"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 5         | 2027-06-10 | 86    | Voltei para 86  |
        | 5         | 2027-08-15 | 83    | Estou com 83 kg |
      Quando a IA envia listar_indicadores()
      Então cada indicador mostra só a métrica de "2027-07-01" a "2027-12-31"
      E o indicador 5 mostra a métrica 10 com atual 83 e progresso "50%"

    Esquema do Cenário: Listar sem plano valendo
      Dado <situação>
      E a data "<data>"
      Quando a IA envia listar_indicadores()
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"

      Exemplos:
        | situação                                           | data       | mensagem                                                                                             |
        | um banco vazio                                     | 2027-02-10 | Nenhum plano está valendo. Monte um plano com iniciar_plano e conclua a montagem antes de registrar. |
        | o plano da história em montagem, com pesos 70 e 30 | 2027-02-10 | O plano de 2027 ainda está em montagem, com o ID 1. Conclua o plano antes de registrar.              |
        | o plano da história concluído                      | 2028-01-02 | Nenhum plano está valendo. Monte um plano com iniciar_plano e conclua a montagem antes de registrar. |

  Regra: Uma contagem soma o que ocorreu no período

    Cenário: Registrar contagens
      Dado o plano da história concluído
      E a data "2027-02-10"
      Quando a IA registra, em ordem:
        | indicador | data       | valor | texto                      |
        | 1         | 2027-02-09 | 1     | Café com o Bruno           |
        | 3         | 2027-02-09 | 1     | Fiz uma prova, um simulado |
        | 2         | 2027-02-10 | 0     | Nenhum evento até agora    |
        | 1         | 2027-02-10 | 5     | Cinco cafés no evento      |
      Então as respostas são:
        | id | métrica | antes | depois | alvo | progresso |
        | 1  | 1       | 0     | 1      | 12   | 8,33%     |
        | 2  | 5       | 0     | 1      | 3    | 33,33%    |
        | 3  | 3       | 0     | 0      | 2    | 0%        |
        | 4  | 1       | 1     | 6      | 12   | 50%       |

    Cenário: Passar do alvo não rende mais
      Dado o plano da história concluído
      E a data "2027-02-10"
      Quando a IA envia registrar_valor(indicador=3, data="2027-02-09", valor=5, texto="Cinco simulados")
      Então a métrica 5 passa de 0 para 5, com progresso "100%"

    Cenário: Quase chegar ao alvo não aparece como 100%
      Dado um plano concluído em que a métrica 1, de Cafés, vale 100000
      E a data "2027-02-10"
      Quando a IA envia registrar_valor(indicador=1, data="2027-02-09", valor=99999, texto="Muitos cafés")
      Então a métrica 1 passa de 0 para 99999, com progresso "99,99%"

    Cenário: Fato de um período que já terminou
      Dado o plano da história concluído
      E a data "2027-08-15"
      Quando a IA envia registrar_valor(indicador=1, data="2027-06-25", valor=1, texto="Café com a Dani")
      Então a métrica 1 passa de 0 para 1, com progresso "8,33%"
      E o listar_indicadores mostra a métrica 2 com atual 0

    Cenário: Períodos que se sobrepõem
      Dado um plano concluído em que Cafés também tem a métrica 17, de "2027-01-01" a "2027-12-31", com valor 20
      E a data "2027-02-10"
      Quando a IA envia registrar_valor(indicador=1, data="2027-02-09", valor=1, texto="Café com o Bruno")
      Então a resposta mostra estas métricas:
        | métrica | antes | depois | alvo | progresso |
        | 1       | 0     | 1      | 12   | 8,33%     |
        | 17      | 0     | 1      | 20   | 5%        |

  Regra: Uma medida usa o último valor do período e rende pelo caminho percorrido

    Cenário: Acompanhar o peso no primeiro semestre
      Dado o plano da história concluído
      E a data "2027-06-12"
      Quando a IA registra, em ordem:
        | indicador | data       | valor | texto                              |
        | 5         | 2027-02-10 | 89    | Estou com 89 kg                    |
        | 5         | 2027-04-20 | 87    | Hoje me pesei: 87 kg               |
        | 5         | 2027-05-20 | 84    | Cheguei a 84!                      |
        | 5         | 2027-06-10 | 86    | Voltei para 86                     |
        | 5         | 2027-06-01 | 85.5  | Em 1º de junho, eu estava com 85,5 |
      Então as respostas são:
        | id | métrica | antes | depois | alvo | progresso |
        | 1  | 9       | nulo  | 89     | 85   | 0%        |
        | 2  | 9       | 89    | 87     | 85   | 50%       |
        | 3  | 9       | 87    | 84     | 85   | 100%      |
        | 4  | 9       | 84    | 86     | 85   | 75%       |
        | 5  | 9       | 86    | 86     | 85   | 75%       |

    Cenário: Medida em que maior é melhor
      Dado o plano da história concluído
      E a data "2027-04-20"
      Quando a IA registra, em ordem:
        | indicador | data       | valor | texto        |
        | 6         | 2027-02-10 | 1     | Fiz 1 barra  |
        | 6         | 2027-04-20 | 3     | Fiz 3 barras |
      Então as respostas são:
        | id | métrica | antes | depois | alvo | progresso |
        | 1  | 11      | nulo  | 1      | 5    | 0%        |
        | 2  | 11      | 1     | 3      | 5    | 50%       |

    Esquema do Cenário: Limites do progresso
      Dado o plano da história concluído
      E a data "2027-04-20"
      E estes registros:
        | indicador | data       | valor      | texto            |
        | 5         | 2027-02-10 | <primeiro> | Primeira pesagem |
      Quando a IA envia registrar_valor(indicador=5, data="2027-04-20", valor=<segundo>, texto="Segunda pesagem")
      Então a métrica 9 passa de <primeiro> para <segundo>, com progresso "<progresso>"

      Exemplos:
        | primeiro | segundo | progresso |
        | 89       | 91      | 0%        |
        | 89       | 85      | 100%      |
        | 84       | 83      | 100%      |
        | 84       | 86      | 0%        |

    Cenário: A primeira medida já está no alvo
      Dado o plano da história concluído
      E a data "2027-02-10"
      Quando a IA envia registrar_valor(indicador=5, data="2027-02-10", valor=84, texto="Estou com 84 kg")
      Então a métrica 9 passa de nulo para 84, com progresso "100%"

    Cenário: Duas medidas na mesma data
      Dado o plano da história concluído
      E a data "2027-04-20"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 5         | 2027-02-10 | 89    | Estou com 89 kg |
        | 5         | 2027-04-20 | 86    | Pesei de manhã  |
      Quando a IA envia registrar_valor(indicador=5, data="2027-04-20", valor=87, texto="Pesei à noite")
      Então a métrica 9 passa de 86 para 87, com progresso "50%"

    Cenário: Uma medida mais antiga muda o ponto de partida
      Dado o plano da história concluído
      E a data "2027-04-20"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 5         | 2027-02-10 | 89    | Estou com 89 kg |
        | 5         | 2027-04-20 | 87    | Estou com 87 kg |
      Quando a IA envia registrar_valor(indicador=5, data="2027-01-05", valor=93, texto="Comecei o ano com 93 kg")
      Então a métrica 9 passa de 87 para 87, com progresso "75%"

    Cenário: Zero e negativos numa medida
      Dado um plano concluído com o indicador 9, "Variação do ritmo", medida em segundos, menor é melhor, e a métrica 17, de "2027-01-01" a "2027-12-31", com valor -10
      E a data "2027-02-10"
      Quando a IA registra, em ordem:
        | indicador | data       | valor | texto        |
        | 9         | 2027-02-09 | 0     | Sem variação |
        | 9         | 2027-02-10 | -2.5  | Baixei 2,5   |
      Então as respostas são:
        | id | métrica | antes | depois | alvo | progresso |
        | 1  | 17      | nulo  | 0      | -10  | 0%        |
        | 2  | 17      | 0     | -2.5   | -10  | 25%       |

  Regra: Cada período de medida parte do último valor anterior a ele

    Cenário: O segundo semestre parte do fim do primeiro
      Dado o plano da história concluído
      E a data "2027-08-15"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 5         | 2027-02-10 | 89    | Estou com 89 kg |
        | 5         | 2027-06-10 | 86    | Voltei para 86  |
      Quando a IA envia registrar_valor(indicador=5, data="2027-08-15", valor=83, texto="Hoje estou com 83 kg")
      Então a métrica 10 passa de nulo para 83, com progresso "50%"

    Cenário: Período sem nenhuma medida
      Dado o plano da história concluído
      E a data "2027-08-15"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 5         | 2027-06-10 | 79    | Estou com 79 kg |
      Quando a IA envia listar_indicadores()
      Então o indicador 5 mostra a métrica 10 com atual nulo e progresso "0%"

    Cenário: Medida anterior ao ano
      Dado o plano da história concluído
      E a data "2026-12-28"
      Quando a IA envia registrar_valor(indicador=5, data="2026-12-28", valor=89, texto="Estou com 89 kg")
      Então a resposta tem status "success", ID 1 e nenhuma métrica
      Quando a data passa a ser "2027-01-10"
      E a IA envia registrar_valor(indicador=5, data="2027-01-10", valor=86, texto="Estou com 86 kg")
      Então a métrica 9 passa de nulo para 86, com progresso "75%"

    Cenário: Medida antes da única métrica do indicador
      Dado um plano concluído em que Peso só tem a métrica 9, de "2027-07-01" a "2027-12-31", com valor 80
      E a data "2027-08-15"
      Quando a IA envia registrar_valor(indicador=5, data="2027-05-10", valor=86, texto="Estou com 86 kg")
      Então a resposta tem status "success", ID 1 e nenhuma métrica
      Quando a IA envia registrar_valor(indicador=5, data="2027-08-15", valor=83, texto="Hoje estou com 83 kg")
      Então a métrica 9 passa de nulo para 83, com progresso "50%"

  Regra: O mesmo envio não é gravado duas vezes

    Esquema do Cenário: Envio idêntico
      Dado o plano da história concluído
      E a data "2027-02-10"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
      Quando a IA envia registrar_valor(indicador=1, data="2027-02-09", valor=<valor>, texto="Café com o Bruno")
      Então a resposta tem status "error"
      E a mensagem é "Esse registro já existe, com o ID 1. Se for outro fato, mude o texto."
      E nada foi gravado

      Exemplos:
        | valor |
        | 1     |
        | 1.0   |

    Esquema do Cenário: Envio com um campo diferente
      Dado o plano da história concluído
      E a data "2027-02-10"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
      Quando a IA envia registrar_valor(<campos>)
      Então a resposta tem status "success" e ID 2, sem aviso

      Exemplos:
        | campos                                                            |
        | indicador=2, data="2027-02-09", valor=1, texto="Café com o Bruno" |
        | indicador=1, data="2027-02-10", valor=1, texto="Café com o Bruno" |
        | indicador=1, data="2027-02-09", valor=2, texto="Café com o Bruno" |
        | indicador=1, data="2027-02-09", valor=1, texto="Café com a Carla" |

    Cenário: Duas IAs enviam o mesmo registro ao mesmo tempo
      Dado o plano da história concluído
      E a data "2027-02-10"
      E uma nova IA conectada
      Quando as duas IAs enviam registrar_valor(indicador=1, data="2027-02-09", valor=1, texto="Café com o Bruno") ao mesmo tempo
      Então uma resposta tem status "success" e a outra tem status "error"
      E o listar_indicadores mostra a métrica 1 com atual 1

  Regra: Um registro recusado não grava nada e diz como corrigir

    Esquema do Cenário: Registro recusado
      Dado o plano da história concluído
      E a data "2027-04-20"
      Quando a IA envia registrar_valor(<campos>)
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"
      E nada foi gravado

      Exemplos: Indicador e data
        | campos                                                      | mensagem                                                                                 |
        | indicador=1, data="2027-04-21", valor=1, texto="Café"       | A data 21/04/2027 ainda não chegou. Registre o que ocorreu até hoje, 20/04/2027.         |
        | indicador=1, data="20/04/2027", valor=1, texto="Café"       | A data 20/04/2027 não está no formato esperado. Use AAAA-MM-DD, como 2027-04-20.         |
        | indicador=99, data="2027-04-20", valor=1, texto="Café"      | O indicador 99 não existe. Use listar_indicadores para ver os IDs.                       |
        | indicador="Cafés", data="2027-04-20", valor=1, texto="Café" | O ID do indicador precisa ser um número inteiro. Use listar_indicadores para ver os IDs. |

      Exemplos: Valor e texto
        | campos                                                               | mensagem                                                                                                                                                  |
        | indicador=1, data="2027-04-20", valor=1.5, texto="Café"              | Uma contagem precisa de um número inteiro a partir de zero. O valor informado foi 1,5.                                                                    |
        | indicador=1, data="2027-04-20", valor=-1, texto="Contei a mais"      | Uma contagem precisa de um número inteiro a partir de zero. O valor informado foi -1. Se um registro anterior está errado, é ele que precisa ser anulado. |
        | indicador=5, data="2027-04-20", valor="oitenta", texto="Peso"        | O valor precisa ser um número. O valor informado foi oitenta.                                                                                             |
        | indicador=1, data="2027-04-20", valor=1000000000000000, texto="Café" | O valor tem 16 algarismos, e o limite é 15. Confira o valor.                                                                                              |
        | indicador=1, data="2027-04-20", valor=1, texto=<2001 letras>         | O texto tem 2.001 caracteres, e o limite é 2.000. Use um texto mais curto.                                                                                |

    Esquema do Cenário: Campos que faltam
      Dado o plano da história concluído
      E a data "2027-04-20"
      Quando a IA envia registrar_valor(<campos>)
      Então a mensagem é "O registro está incompleto. Informe o que falta e envie de novo."
      E o que falta é "<falta>"
      E nada foi gravado

      Exemplos:
        | campos                                              | falta                                                                        |
        | indicador=1, valor=1                                | Informe a data. Informe o texto.                                             |
        | indicador=1, data="2027-04-20", valor=1, texto="  " | Informe o texto.                                                             |
        |                                                     | Informe o ID do indicador. Informe a data. Informe o valor. Informe o texto. |

    Cenário: Contagem antes do ano
      Dado o plano da história concluído
      E a data "2026-12-28"
      Quando a IA envia registrar_valor(indicador=1, data="2026-12-28", valor=1, texto="Café com o Bruno")
      Então a mensagem é "O indicador 1, Cafés, não tem métrica em 28/12/2026, e o registro não contaria. Confira a data ou escolha outro indicador."
      E nada foi gravado

    Cenário: Contagem fora dos períodos do indicador
      Dado um plano concluído em que Livros lidos só tem a métrica 13, de "2027-07-01" a "2027-12-31", com valor 6
      E a data "2027-05-10"
      Quando a IA envia registrar_valor(indicador=7, data="2027-05-10", valor=1, texto="Terminei um romance")
      Então a mensagem é "O indicador 7, Livros lidos, não tem métrica em 10/05/2027, e o registro não contaria. Confira a data ou escolha outro indicador."
      E nada foi gravado

    Cenário: Medida depois da última métrica do indicador
      Dado um plano concluído em que Peso só tem a métrica 9, de "2027-01-01" a "2027-06-30", com valor 85
      E a data "2027-08-10"
      Quando a IA envia registrar_valor(indicador=5, data="2027-08-10", valor=84, texto="Estou com 84 kg")
      Então a mensagem é "O indicador 5, Peso, não tem métrica em 10/08/2027 nem depois, e o registro não contaria. Confira a data ou escolha outro indicador."
      E nada foi gravado

  Regra: Só o plano que está valendo recebe registros

    Cenário: Plano em montagem
      Dado o plano da história em montagem, com pesos 70 e 30
      E a data "2027-02-10"
      Quando a IA envia registrar_valor(indicador=1, data="2027-02-09", valor=1, texto="Café com o Bruno")
      Então a mensagem é "O plano de 2027 ainda está em montagem, com o ID 1. Conclua o plano antes de registrar."
      E nada foi gravado

    Cenário: Fato de dezembro lembrado em janeiro
      Dado o plano da história concluído
      E a data "2028-01-02"
      Quando a IA envia registrar_valor(indicador=1, data="2027-12-30", valor=1, texto="Café com a Carla")
      Então a mensagem é "O plano 1, de 2027, foi encerrado no fim do ano e não recebe mais registros. Use ver_plano para consultá-lo."
      E nada foi gravado

    Cenário: Último dia do ano
      Dado o plano da história concluído
      E a data "2027-12-31"
      Quando a IA envia registrar_valor(indicador=1, data="2027-12-30", valor=1, texto="Café com a Carla")
      Então a métrica 2 passa de 0 para 1, com progresso "8,33%"
