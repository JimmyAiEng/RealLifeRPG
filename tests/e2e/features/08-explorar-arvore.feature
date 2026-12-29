# language: pt
Funcionalidade: Explorar o plano como árvore no navegador
  A pessoa abre mapa web e vê o plano, o andamento, os atrasos e os registros, sem gravar nada.

  Contexto:
    Dado o plano da história concluído
    E a data "2027-07-10"
    E estes registros:
      | indicador | data       | valor | texto                   |
      | 1         | 2027-06-15 | 12    | Doze cafés no semestre  |
      | 2         | 2027-05-10 | 1     | Fui a um evento         |
      | 3         | 2027-06-20 | 3     | Três simulados          |
      | 5         | 2027-02-10 | 89    | Estou com 89 kg         |
      | 5         | 2027-06-10 | 87    | Estou com 87 kg         |
      | 6         | 2027-06-10 | 5     | Fiz 5 barras            |
      | 7         | 2027-06-25 | 3     | Três livros no semestre |
      | 8         | 2027-04-10 | 1     | Fim de semana na praia  |

  Regra: A árvore mostra um nível do plano em cada anel

    Cenário: Os quatro anéis
      Quando a pessoa abre a árvore
      Então os anéis, do centro para fora, mostram 2 linhas, 4 objetivos, 8 indicadores e 16 métricas
      E cada item está ligado ao item acima dele
      E "Carreira" e "Pessoal" têm cores diferentes

    Cenário: Progresso e atraso de cada métrica
      Quando a pessoa abre a árvore
      Então a árvore mostra estas métricas:
        | métrica | progresso | marca de atraso |
        | 1       | 100%      | não             |
        | 3       | 50%       | sim             |
        | 7       | 0%        | sim             |
        | 8       | 0%        | não             |

    Cenário: Item sem métrica
      Dado o indicador 9, "Palestras", criado com motivo e sem nenhuma métrica
      Quando a pessoa abre a árvore
      E clica no indicador "Palestras"
      Então o item tem contorno tracejado
      E o painel mostra "O indicador 9, Palestras, não tem métrica. Defina uma métrica ou remova o indicador."

  Regra: A árvore ocupa a janela toda, e o painel só aparece ao clicar num item

    Cenário: Abrir a árvore
      Quando a pessoa abre a árvore
      Então a árvore ocupa a janela toda
      E o painel não aparece

    Cenário: Clicar num item aproxima a árvore dele
      Quando a pessoa abre a árvore
      E clica no indicador "Peso"
      Então o painel mostra os dados de "Peso"
      E "Peso" e as métricas dele ficam maiores e visíveis fora do painel

    Esquema do Cenário: Fechar o painel
      Quando a pessoa abre a árvore
      E clica no indicador "Peso"
      E fecha o painel <como>
      Então o painel não aparece
      E a árvore volta a aparecer inteira, sem item escolhido

      Exemplos:
        | como                      |
        | pelo botão "Fechar"       |
        | clicando no fundo da tela |

  Regra: Ao clicar no ano, o painel mostra o resumo

    Cenário: Resumo com atrasos
      Quando a pessoa abre a árvore
      E clica no ano
      Então o painel mostra "Plano de 2027", "valendo", "33,12% de 50%" em já encerrado e "0% de 50%" em andamento
      E o painel mostra estes atrasos, em ordem:
        | nome          | prazo      | progresso |
        | Certificações | 30/06/2027 | 0%        |
        | Eventos       | 30/06/2027 | 50%       |
        | Peso          | 30/06/2027 | 50%       |
        | Livros lidos  | 30/06/2027 | 50%       |

    Cenário: Os números são os mesmos da IA
      Quando a pessoa abre a árvore
      E clica no ano
      E a IA envia ver_andamento()
      Então o resumo da tela e a resposta da IA mostram os mesmos números e os mesmos atrasos

    Cenário: Nenhum atraso
      Dado a data "2027-06-30"
      Quando a pessoa abre a árvore
      E clica no ano
      Então o painel mostra "Nenhum atraso."

    Cenário: Seguir um atraso
      Quando a pessoa abre a árvore
      E clica no ano
      E clica no atraso "Peso"
      Então a métrica 9 fica destacada na árvore e visível na tela
      E o painel mostra os dados da métrica 9

  Regra: O painel mostra os dados do item escolhido

    Esquema do Cenário: Escolher um item
      Quando a pessoa abre a árvore
      E clica no item <item>
      Então o painel mostra o caminho "<caminho>" e o título "<título>"
      E o painel mostra <dados>

      Exemplos:
        | item        | caminho                                     | título                     | dados                                                                                                      |
        | linha 1     |                                             | Carreira                   | "Desenvolvimento da carreira", "Vale 70% do ano" e "Conquistado 21,87%"                                    |
        | objetivo 3  | Pessoal                                     | Melhorar o condicionamento | "Ter mais força e menos peso", "Vale 15% do ano" e "Conquistado 5,62%"                                     |
        | indicador 1 | Carreira › Aumentar networking              | Cafés                      | "Cafés com pessoas de outras áreas", "Contagem", "Vale 17,5% do ano" e "Conquistado 8,75%"                 |
        | indicador 5 | Pessoal › Melhorar o condicionamento        | Peso                       | "Peso corporal", "Medida em kg, menor é melhor", "Vale 7,5% do ano" e "Conquistado 1,87%"                  |
        | métrica 9   | Pessoal › Melhorar o condicionamento › Peso | 01/01/2027 a 30/06/2027    | "Atrasada", "Alvo 85 kg", "Atual 87 kg", "Progresso 50%", "Vale 3,75% do ano" e "Conquistado 1,87%"        |
        | métrica 1   | Carreira › Aumentar networking › Cafés      | 01/01/2027 a 30/06/2027    | "Alcançada", "Alvo 12", "Atual 12", "Progresso 100%", "Vale 8,75% do ano" e "Conquistado 8,75%"            |
        | métrica 10  | Pessoal › Melhorar o condicionamento › Peso | 01/07/2027 a 31/12/2027    | "Em andamento", "Alvo 80 kg", "Atual sem registro", "Progresso 0%", "Vale 3,75% do ano" e "Conquistado 0%" |

    Cenário: Métrica que ainda não começou
      Dado a data "2027-06-30"
      Quando a pessoa abre a árvore
      E clica no item métrica 2
      Então o painel mostra "Ainda não começou"

    Cenário: Registros de um indicador
      Quando a pessoa abre a árvore
      E clica no indicador "Peso"
      Então o painel mostra estes registros, em ordem:
        | data       | valor | texto           |
        | 10/06/2027 | 87 kg | Estou com 87 kg |
        | 10/02/2027 | 89 kg | Estou com 89 kg |

    Cenário: Indicador sem registros
      Quando a pessoa abre a árvore
      E clica no indicador "Certificações"
      Então o painel mostra "Nenhum registro ainda."

    Cenário: Voltar pelo caminho
      Quando a pessoa abre a árvore
      E clica no item métrica 9
      E clica em "Peso" no caminho do painel
      Então o indicador "Peso" fica destacado na árvore, e o painel mostra os dados dele

    Cenário: Texto com marcação
      Dado a IA registrou "<b>Café</b><script>document.title='x'</script>" no indicador 1, em "2027-07-05", com valor 1
      Quando a pessoa abre a árvore
      E clica no indicador "Cafés"
      Então o texto aparece no painel exatamente como foi enviado
      E o título da página continua "RealLifeRPG"

  Regra: A tela escolhe o plano pelo estado

    Cenário: Nenhum plano
      Dado um banco vazio
      Quando a pessoa abre a árvore
      Então a tela mostra "Nenhum plano ainda. Peça à sua IA para montar o plano do ano."
      Quando a IA envia iniciar_plano(ano=2027)
      Então em até 2 segundos a tela mostra "Plano de 2027" e "em montagem"

    Cenário: Plano em montagem
      Dado um banco só com o plano da história em montagem, sem pesos
      Quando a pessoa abre a árvore
      E clica no ano
      Então o painel mostra "Plano de 2027", "em montagem" e "Definir os pesos das linhas."
      E a árvore mostra 16 métricas

    Cenário: Plano encerrado
      Dado a data "2028-01-05"
      Quando a pessoa abre a árvore
      E clica no ano
      Então o painel mostra "Plano de 2027", "encerrado", "33,12% de 100%" em já encerrado e "0% de 0%" em andamento

    Cenário: Plano encerrado sem ser concluído
      Dado um banco só com o plano da história em montagem, com pesos 70 e 30
      E a data "2028-01-05"
      Quando a pessoa abre a árvore
      E clica no ano
      Então o painel mostra "Plano de 2027", "encerrado" e "Este plano foi encerrado sem ser concluído e não tem andamento."

    Cenário: Escolher outro plano
      Dado a data "2027-12-01"
      E o plano 2, de 2028, em montagem, com a linha "Estudos"
      Quando a pessoa abre a árvore
      Então a tela mostra o plano de 2027
      E o seletor oferece "2027, valendo" e "2028, em montagem"
      Quando a pessoa escolhe "2028, em montagem"
      Então a tela mostra a linha "Estudos"

    Cenário: Um plano só
      Quando a pessoa abre a árvore
      Então o seletor de plano não aparece

  Regra: A tela acompanha o que a IA grava

    Cenário: Registro com a tela aberta
      Quando a pessoa abre a árvore
      E clica no indicador "Peso"
      E aproxima e arrasta a árvore
      E a IA envia registrar_valor(indicador=5, data="2027-07-10", valor=83.5, texto="Estou com 83,5 kg")
      Então em até 2 segundos o primeiro registro do painel é "Estou com 83,5 kg"
      E a métrica 10 mostra progresso "50%"
      E "Peso" continua escolhido, com a árvore na mesma posição e aproximação

    Cenário: O item aberto sai do plano
      Quando a pessoa abre a árvore
      E clica no indicador "Viagens curtas"
      E a IA envia remover_item(tipo="indicador", id=8, motivo="Desisti das viagens curtas")
      Então em até 2 segundos o painel mostra o resumo do ano e o aviso "Viagens curtas saiu do plano."

    Cenário: O programa foi encerrado
      Quando a pessoa abre a árvore
      E mapa web é encerrado
      Então a tela mostra "Sem conexão com o RealLifeRPG. Os dados podem estar desatualizados. Rode mapa web de novo."
      E a árvore continua visível

  Regra: A árvore pode ser percorrida com mouse e com teclado

    Cenário: Aproximar, arrastar e ver tudo
      Quando a pessoa abre a árvore
      E usa o botão "Aproximar"
      Então os itens ficam maiores
      Quando a pessoa arrasta a árvore
      Então os itens mudam de lugar na tela
      Quando a pessoa usa o botão "Ver tudo"
      Então todos os itens voltam a caber na área da árvore

    Cenário: Percorrer pelo teclado
      Quando a pessoa abre a árvore
      E chega à árvore com Tab
      Então as teclas levam a estes itens:
        | tecla    | item em foco |
        | Direita  | linha 1      |
        | Baixo    | linha 2      |
        | Direita  | objetivo 3   |
        | Direita  | indicador 5  |
        | Baixo    | indicador 6  |
        | Cima     | indicador 5  |
        | Direita  | métrica 9    |
        | Esquerda | indicador 5  |
      E o item em foco tem um contorno visível

    Cenário: Abrir e fechar pelo teclado
      Quando a pessoa abre a árvore
      E leva o foco ao indicador 5 pelo teclado
      E aperta Enter
      Então o painel mostra os dados de "Peso"
      Quando a pessoa aperta Esc
      Então o painel não aparece

    Cenário: Nome lido por leitor de tela
      Quando a pessoa abre a árvore
      Então a métrica 9 se anuncia como "Peso, métrica de 01/01/2027 a 30/06/2027, 50%, atrasada"

    Cenário: Muitos itens
      Dado um plano concluído com 10 linhas, 2 objetivos por linha, 4 indicadores por objetivo e 6 métricas por indicador
      Quando a pessoa abre a árvore
      Então nenhum nome visível se sobrepõe a outro
      Quando a pessoa aproxima a árvore até um indicador
      Então o nome desse indicador fica visível

    Esquema do Cenário: Tamanhos de tela
      Quando a pessoa abre a árvore numa janela de <largura> px
      Então a árvore ocupa a janela toda
      E a página não tem rolagem lateral
      E nenhum nome visível se sobrepõe a outro
      Quando a pessoa clica no indicador "Peso"
      Então o painel fica <lugar>
      E "Peso" e as métricas dele ficam maiores e visíveis fora do painel

      Exemplos:
        | largura | lugar     |
        | 360     | embaixo   |
        | 768     | embaixo   |
        | 1280    | à direita |
        | 1920    | à direita |
