# Requisitos não funcionais

Cada requisito tem um limite e uma forma de conferir.
Os limites valem para um computador pessoal comum, com um plano de 10.000 registros.

## Desempenho

| Id | Requisito | Conferido em |
|---|---|---|
| RNF-01 | Uma ferramenta MCP responde em até 500 ms | Estresse |
| RNF-02 | `mapa mcp` aceita a primeira chamada em até 3 s | Estresse |
| RNF-03 | A árvore abre em até 2 s | Estresse |
| RNF-04 | A árvore mostra em até 2 s o que uma IA gravou | E2e |

## Confiabilidade

| Id | Requisito | Conferido em |
|---|---|---|
| RNF-05 | Quatro processos MCP e a interface web, juntos, fazem 1.000 gravações sem perder nenhuma nem devolver erro de banco travado | Estresse |
| RNF-06 | Um processo encerrado à força no meio de uma gravação não corrompe o banco nem deixa gravação pela metade | Estresse |
| RNF-07 | Uma migração que falha deixa o banco como estava | Núcleo |
| RNF-08 | O software se recusa a abrir o banco com SQLite anterior ao 3.51.3 | E2e |
| RNF-09 | O software se recusa a abrir um banco criado por uma versão mais nova | E2e |

## Segurança e privacidade

| Id | Requisito | Conferido em |
|---|---|---|
| RNF-10 | A interface web escuta só em `127.0.0.1` | E2e |
| RNF-11 | Requisição com `Host` desconhecido e escrita com `Origin` de outro site são recusadas | E2e |
| RNF-12 | Texto vindo do banco nunca é interpretado como HTML | E2e |
| RNF-13 | A página não carrega nada de fora, e uma política de segurança de conteúdo garante isso | E2e |
| RNF-14 | A pasta de dados e o banco só podem ser lidos pelo próprio usuário do sistema, no Linux e no macOS | E2e |
| RNF-15 | Os logs não contêm textos nem valores dos registros | E2e |
| RNF-16 | O software não faz nenhuma conexão com a internet | Revisão da demanda |
| RNF-17 | Nenhuma biblioteca tem falha conhecida alta ou crítica | Checagem de bibliotecas |

## Uso

| Id | Requisito | Conferido em |
|---|---|---|
| RNF-18 | A interface funciona de 360 px a telas grandes, sem rolagem lateral nem texto sobreposto | E2e |
| RNF-19 | Tudo o que se faz com o mouse também se faz com o teclado | E2e |
| RNF-20 | O contraste dos textos atende ao nível AA da WCAG 2.2 | Revisão da demanda |
| RNF-21 | Todo erro diz o que faltou e como corrigir | E2e |

## Qualidade do código

| Id | Requisito | Conferido em |
|---|---|---|
| RNF-22 | Formato, lint, tipos e limites entre camadas passam sem aviso | Todo PR |
| RNF-23 | A cobertura de linhas e desvios é de pelo menos 90% | Todo PR |
| RNF-24 | Nenhum teste é repetido automaticamente até passar | Revisão da demanda |
| RNF-25 | O quality gate do SonarQube passa | Todo PR |

O Linux é o sistema conferido nos testes.
macOS e Windows são considerados no código, mas ainda não são conferidos.

## Periodicidade

| Verificação | Todo PR | Toda demanda | Toda semana |
|---|---|---|---|
| Formato, lint, tipos e camadas | Sim | Sim | Sim |
| Testes do núcleo e cobertura | Sim | Sim | Sim |
| Testes e2e completos | Sim | Sim | Sim |
| Regras de segurança do `ruff` | Sim | Sim | Sim |
| Checagem de bibliotecas | Sim | Sim | Sim |
| SonarQube | Sim | Sim | Não |
| Testes de estresse | Não | Sim | Sim |
| Análise de ameaças | Não | Sim | Não |

- **Todo PR** roda no GitHub Actions e na Fabriquinha.
  O SonarQube roda só na Fabriquinha, porque é local.
- **Toda demanda** é a revisão final da Fabriquinha, antes de entrar na `main`.
- **Toda semana** roda no GitHub Actions, às segundas-feiras, para achar falhas novas em bibliotecas que não mudaram.

## Como planejar os testes de uma demanda

1. **E2e:** cada critério de aceite tem pelo menos um cenário, e cada regra tem pelo menos um caso de erro.
2. **Estresse:** a demanda que muda gravação, leitura ou volume de dados diz quais requisitos RNF-01 a RNF-06 afeta e acrescenta o caso que falta.
   Se não afeta nenhum, diz por quê.
3. **Segurança:** a demanda lista as entradas novas, como ferramentas, rotas e textos guardados, e como cada uma é validada.

## Quando uma verificação falha

- Num PR ou numa demanda, a entrega para até a causa ser corrigida.
- Na execução semanal, a falha vira uma demanda do tipo problema.
