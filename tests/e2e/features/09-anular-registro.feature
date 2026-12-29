# language: pt
Funcionalidade: Anular um registro errado
  A IA encontra o registro, anula com um motivo, e ele deixa de contar sem ser apagado.

  Regra: A IA encontra os registros de um indicador

    Cenário: Listar os registros
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-15 | 10    | Café com a Dani  |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
        | 1         | 2027-02-09 | 1     | Café com a Carla |
        | 2         | 2027-02-10 | 1     | Fui a um evento  |
      Quando a IA envia listar_registros(indicador=1)
      Então a resposta mostra o indicador 1, "Cafés", e estes registros, em ordem:
        | id | data       | valor | texto            |
        | 1  | 2027-02-15 | 10    | Café com a Dani  |
        | 3  | 2027-02-09 | 1     | Café com a Carla |
        | 2  | 2027-02-09 | 1     | Café com o Bruno |
      E a lista de anulados está vazia

    Cenário: Indicador sem registros
      Dado o plano da história concluído
      E a data "2027-02-16"
      Quando a IA envia listar_registros(indicador=1)
      Então a lista de registros e a de anulados estão vazias

    Esquema do Cenário: Lista recusada
      Dado o plano da história concluído
      E a data "2027-02-16"
      Quando a IA envia <comando>
      Então a mensagem é "<mensagem>"

      Exemplos:
        | comando                        | mensagem                                                           |
        | listar_registros(indicador=99) | O indicador 99 não existe. Use listar_indicadores para ver os IDs. |
        | listar_registros()             | Falta o ID do indicador. Use listar_indicadores para ver os IDs.   |

  Regra: O registro anulado não conta e continua guardado

    Cenário: Corrigir uma contagem
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
        | 1         | 2027-02-09 | 1     | Café com a Carla |
        | 1         | 2027-02-15 | 10    | Café com a Dani  |
      Quando a IA envia anular_registro(id=3, motivo="O café foi um só, e não dez")
      Então a métrica 1 passa de 12 para 2, com progresso "16,66%"
      Quando a IA envia registrar_valor(indicador=1, data="2027-02-15", valor=1, texto="Café com a Dani")
      Então a métrica 1 passa de 2 para 3, com progresso "25%"
      E o listar_registros do indicador 1 mostra os registros 4, 2 e 1, em ordem
      E a lista de anulados mostra o registro 3, com data "2027-02-15", valor 10, texto "Café com a Dani", anulado em "2027-02-16" e motivo "O café foi um só, e não dez"

    Esquema do Cenário: Corrigir uma medida
      Dado o plano da história concluído
      E a data "2027-05-20"
      E estes registros:
        | indicador | data       | valor | texto                |
        | 5         | 2027-02-10 | 89    | Estou com 89 kg      |
        | 5         | 2027-04-20 | 87    | Hoje me pesei: 87 kg |
        | 5         | 2027-05-20 | 68    | Pesei hoje           |
      Quando a IA envia anular_registro(id=<id>, motivo="Valor errado")
      Então a métrica 9 passa de 68 para <depois>, com progresso "<progresso>"

      Exemplos:
        | id | depois | progresso |
        | 3  | 87     | 50%       |
        | 2  | 68     | 100%      |

    Cenário: Anular o ponto de partida de uma medida
      Dado o plano da história concluído
      E a data "2027-04-20"
      E estes registros:
        | indicador | data       | valor | texto                |
        | 5         | 2027-02-10 | 89    | Estou com 89 kg      |
        | 5         | 2027-04-20 | 87    | Hoje me pesei: 87 kg |
      Quando a IA envia anular_registro(id=1, motivo="A balança estava descalibrada")
      Então a métrica 9 passa de 87 para 87, com progresso "0%"

    Esquema do Cenário: Anular o único registro
      Dado o plano da história concluído
      E a data "2027-02-10"
      E estes registros:
        | indicador   | data       | valor   | texto           |
        | <indicador> | 2027-02-10 | <valor> | Registro errado |
      Quando a IA envia anular_registro(id=1, motivo="Engano")
      Então a métrica <métrica> passa de <valor> para <depois>, com progresso "0%"
      E o último registro do indicador <indicador> no listar_indicadores é nulo

      Exemplos:
        | indicador | valor | métrica | depois |
        | 1         | 1     | 1       | 0      |
        | 5         | 89    | 9       | nulo   |

    Cenário: Anular uma medida anterior ao ano
      Dado o plano da história concluído
      E a data "2026-12-28"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 5         | 2026-12-28 | 89    | Estou com 89 kg |
      Quando a IA envia anular_registro(id=1, motivo="Engano")
      Então a resposta tem status "success", ID 1 e nenhuma métrica

    Cenário: Uma métrica encerrada volta aos atrasos
      Dado o plano da história concluído
      E a data "2027-07-10"
      E estes registros:
        | indicador | data       | valor | texto                  |
        | 1         | 2027-06-15 | 12    | Doze cafés no semestre |
      Quando a IA envia anular_registro(id=1, motivo="Contei cafés do ano passado")
      Então o ver_andamento mostra "0%" conquistado, e Cafés está nos atrasos com progresso "0%"

    Cenário: O registro some da tela
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
        | 1         | 2027-02-15 | 10    | Café com a Dani  |
      E a pessoa está com o indicador "Cafés" aberto na árvore
      Quando a IA envia anular_registro(id=2, motivo="O café foi um só, e não dez")
      Então em até 2 segundos o painel mostra só o registro "Café com o Bruno"
      E a métrica 1 mostra progresso "8,33%"

  Regra: Um registro anulado pode ser enviado de novo

    Cenário: Envio igual ao anulado
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
      E o registro 1 anulado
      Quando a IA envia registrar_valor(indicador=1, data="2027-02-09", valor=1, texto="Café com o Bruno")
      Então a resposta tem status "success" e ID 2
      E a métrica 1 passa de 0 para 1, com progresso "8,33%"

  Regra: Uma anulação recusada não muda nada

    Esquema do Cenário: Anulação recusada
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
      Quando a IA envia <comando>
      Então a resposta tem status "error"
      E a mensagem é "<mensagem>"
      E o registro 1 continua contando

      Exemplos:
        | comando                                     | mensagem                                                                              |
        | anular_registro(id=1)                       | A anulação está incompleta. Informe o que falta e envie de novo.                      |
        | anular_registro(id=1, motivo="  ")          | A anulação está incompleta. Informe o que falta e envie de novo.                      |
        | anular_registro(id=1, motivo=<1001 letras>) | O motivo tem 1.001 caracteres, e o limite é 1.000. Use um motivo mais curto.          |
        | anular_registro(id=99, motivo="Engano")     | O registro 99 não existe. Use listar_registros para ver os IDs.                       |
        | anular_registro(id="café", motivo="Engano") | O ID do registro precisa ser um número inteiro. Use listar_registros para ver os IDs. |

    Cenário: Todos os campos que faltam
      Dado o plano da história concluído
      Quando a IA envia anular_registro()
      Então a mensagem é "A anulação está incompleta. Informe o que falta e envie de novo."
      E o que falta é "Informe o ID do registro. Informe o motivo."

    Cenário: Anular duas vezes
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
      E o registro 1 anulado
      E a data "2027-02-20"
      Quando a IA envia anular_registro(id=1, motivo="Engano")
      Então a mensagem é "O registro 1 já foi anulado em 16/02/2027. Se o fato ocorreu, registre de novo."

    Cenário: Duas IAs anulam o mesmo registro ao mesmo tempo
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
      E uma nova IA conectada
      Quando as duas IAs enviam anular_registro(id=1, motivo="Engano") ao mesmo tempo
      Então uma resposta tem status "success" e a outra tem status "error"

    Cenário: Registro de um indicador removido
      Dado o plano da história concluído
      E a data "2027-07-20"
      E estes registros:
        | indicador | data       | valor | texto                  |
        | 8         | 2027-04-10 | 1     | Fim de semana na praia |
      E o indicador 8, Viagens curtas, removido com motivo
      Quando a IA envia anular_registro(id=1, motivo="Engano")
      Então a mensagem é "O registro 1 é de um indicador que saiu do plano e já não conta. Não é preciso anular."

    Cenário: Plano encerrado
      Dado o plano da história concluído
      E a data "2027-02-16"
      E estes registros:
        | indicador | data       | valor | texto            |
        | 1         | 2027-02-09 | 1     | Café com o Bruno |
      E a data "2028-01-05"
      Quando a IA envia anular_registro(id=1, motivo="Engano")
      Então a mensagem é "O plano 1, de 2027, foi encerrado no fim do ano, e os registros dele não mudam mais. Use listar_registros para consultá-los."
      E o listar_registros do indicador 1 mostra o registro 1

  Regra: O servidor orienta a IA a corrigir registros

    Cenário: Orientação nas instruções
      Dado o plano da história concluído
      Quando uma IA se conecta
      Então as instruções do servidor contêm:
        """
        Para corrigir um registro errado, ache-o com listar_registros, anule com anular_registro e registre o valor certo. Se mais de um puder ser o errado, pergunte à pessoa qual é. Em motivo, use as palavras dela.
        """
