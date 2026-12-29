# language: pt
Funcionalidade: Fazer a revisão da semana com a IA
  A IA percorre o plano com a pessoa, a partir da data do último registro de cada indicador.

  Regra: A lista mostra a data do último registro de cada indicador

    Cenário: Nenhum registro
      Dado o plano da história concluído
      E a data "2027-02-15"
      Quando a IA envia listar_indicadores()
      Então todos os indicadores mostram o último registro nulo

    Cenário: Depois de uma revisão que parou no meio
      Dado o plano da história concluído
      E a data "2027-02-15"
      E estes registros:
        | indicador | data       | valor | texto                       |
        | 1         | 2027-02-09 | 1     | Café com o Bruno            |
        | 5         | 2027-02-10 | 89    | Estou com 89 kg             |
        | 2         | 2027-02-10 | 1     | Fui a um evento na quarta   |
        | 3         | 2027-02-15 | 0     | Simulado, nada              |
        | 4         | 2027-02-15 | 0     | Certificação, nada          |
        | 1         | 2027-02-15 | 0     | Café, nada                  |
        | 7         | 2027-02-13 | 1     | Terminei um livro no sábado |
      E uma nova IA conectada
      E a data "2027-03-01"
      Quando a nova IA envia listar_indicadores()
      Então a lista mostra estes últimos registros:
        | indicador | último registro |
        | 1         | 2027-02-15      |
        | 2         | 2027-02-10      |
        | 3         | 2027-02-15      |
        | 4         | 2027-02-15      |
        | 5         | 2027-02-10      |
        | 6         | nulo            |
        | 7         | 2027-02-13      |
        | 8         | nulo            |

    Cenário: Vale a data do fato, e não a ordem dos envios
      Dado o plano da história concluído
      E a data "2027-06-12"
      E estes registros:
        | indicador | data       | valor | texto                              |
        | 5         | 2027-06-10 | 86    | Voltei para 86                     |
        | 5         | 2027-06-01 | 85.5  | Em 1º de junho, eu estava com 85,5 |
      Quando a IA envia listar_indicadores()
      Então o último registro do indicador 5 é "2027-06-10"

    Cenário: Registro de um período anterior
      Dado o plano da história concluído
      E a data "2027-08-15"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 1         | 2027-06-25 | 1     | Café com a Dani |
      Quando a IA envia listar_indicadores()
      Então o último registro do indicador 1 é "2027-06-25"

    Cenário: Medida anterior ao ano
      Dado o plano da história concluído
      E a data "2026-12-28"
      E estes registros:
        | indicador | data       | valor | texto           |
        | 5         | 2026-12-28 | 89    | Estou com 89 kg |
      E a data "2027-01-04"
      Quando a IA envia listar_indicadores()
      Então o último registro do indicador 5 é "2026-12-28"

    Cenário: Envio recusado não conta
      Dado o plano da história concluído
      E a data "2027-02-15"
      E a IA enviou registrar_valor(indicador=1, data="2027-02-16", valor=1, texto="Café marcado"), que foi recusado
      Quando a IA envia listar_indicadores()
      Então todos os indicadores mostram o último registro nulo

  Regra: O servidor entrega o roteiro da revisão à IA

    Cenário: Roteiro completo
      Dado o plano da história concluído
      Quando a IA pede o roteiro "revisao_semanal"
      Então o texto do roteiro é:
        """
        Faça a revisão da semana com a pessoa, seguindo estes passos:

        1. Chame listar_indicadores.
        2. Siga uma linha por vez, na ordem da lista. Se a revisão anterior parou no meio, comece pelas linhas que ficaram sem resposta. Em cada linha, comece pelo indicador há mais tempo sem registro.
        3. Pergunte o que ocorreu desde o último registro, mesmo que tenham passado várias semanas.
        4. Pule o indicador sem métrica no período atual.
        5. Registre cada fato com registrar_valor, na data em que ocorreu, sem pedir confirmação. Pergunte só se houver dúvida sobre o indicador, o valor ou a data.
        6. Se nada ocorreu numa contagem, registre zero com a data de hoje. Numa medida sem valor novo, não registre nada.
        7. Não estime, não elogie sem motivo e não insista se a pessoa quiser parar.
        8. No fim, mostre o que foi registrado e o que ficou sem resposta.
        """

    Cenário: Resumo nas instruções
      Dado o plano da história concluído
      Quando uma IA se conecta
      Então as instruções do servidor pedem listar_indicadores antes de registrar
      E as instruções do servidor contêm:
        """
        Quando a pessoa pedir a revisão da semana, siga uma linha do plano por vez, pergunte o que ocorreu desde o ultimo_registro de cada indicador e registre zero na contagem em que nada ocorreu. No fim, mostre o que foi registrado e o que ficou sem resposta.
        """

    Cenário: O roteiro só cita ferramentas que existem
      Dado o plano da história concluído
      Quando a IA pede o roteiro "revisao_semanal"
      Então o servidor oferece as ferramentas "listar_indicadores" e "registrar_valor", citadas no roteiro
