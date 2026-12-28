# language: pt
Funcionalidade: Base do RealLifeRPG
  O comando mapa abre os servidores e protege o banco, antes de existir qualquer plano.

  Regra: O banco fica na pasta de dados e é criado no primeiro uso

    Cenário: Primeiro uso
      Dado uma pasta de dados vazia
      Quando uma IA se conecta por "mapa mcp"
      Então a conexão é aceita
      E a pasta de dados passa a ter o banco
      E só o usuário do sistema pode ler a pasta e o banco

    Cenário: Duas IAs abrem o software pela primeira vez ao mesmo tempo
      Dado uma pasta de dados vazia
      Quando duas IAs se conectam ao mesmo tempo por "mapa mcp"
      Então as duas conexões são aceitas
      E "mapa verificar" informa que o banco está íntegro

  Regra: A saída padrão do servidor MCP só leva o protocolo

    Cenário: Aviso durante a conexão
      Dado o nível de log mais detalhado
      Quando uma IA se conecta por "mapa mcp"
      Então toda linha da saída padrão é uma mensagem do protocolo
      E os logs aparecem na saída de erro

  Regra: O software não abre um banco que possa estragar

    Cenário: SQLite com defeito conhecido
      Dado um Python com SQLite anterior ao 3.51.3
      Quando a pessoa roda "mapa verificar"
      Então o comando falha sem criar o banco
      E a mensagem diz a versão encontrada, a versão mínima e como corrigir

    Cenário: Banco criado por uma versão mais nova
      Dado um banco criado por uma versão mais nova do software
      Quando a pessoa roda "mapa verificar"
      Então o comando falha sem alterar o banco
      E a mensagem pede para atualizar o software

  Regra: O comando verificar confere o banco

    Cenário: Banco íntegro
      Dado uma pasta de dados com um banco recém-criado
      Quando a pessoa roda "mapa verificar"
      Então o comando termina com sucesso
      E a mensagem diz que o banco está íntegro

    Cenário: Banco danificado
      Dado uma pasta de dados com um banco danificado
      Quando a pessoa roda "mapa verificar"
      Então o comando falha sem alterar o banco
      E a mensagem diz que o banco está danificado e onde ele está

  Regra: A interface web só atende o próprio computador

    Cenário: Abrir a interface
      Dado a interface aberta por "mapa web"
      Quando a pessoa abre o endereço mostrado pelo comando
      Então a página do RealLifeRPG aparece
      E nenhum recurso é carregado de fora do computador

    Cenário: Host desconhecido
      Dado a interface aberta por "mapa web"
      Quando chega uma requisição com o Host "exemplo.com"
      Então a requisição é recusada

    Cenário: Acesso pela rede
      Dado a interface aberta por "mapa web"
      Quando outro endereço da máquina recebe uma conexão na mesma porta
      Então a conexão é recusada
