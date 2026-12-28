# Planejamento técnico

Este documento descreve como o RealLifeRPG é construído.
A base, com banco, servidores e testes, está pronta.
O comportamento de cada funcionalidade será definido em cenários, antes da implementação.
Os exemplos usam o plano fictício de [`exemplos/plano-exemplo.json`](../exemplos/plano-exemplo.json).

## Camadas

```mermaid
flowchart TD
    IA[Cliente de IA] -->|stdio| MCP
    Navegador -->|HTTP local| Web
    MCP --> Nucleo[Núcleo]
    Web --> Nucleo
    Nucleo --> Banco[(SQLite)]
```

| Camada | Responsabilidade | Não faz |
|---|---|---|
| Núcleo | Regras, cálculo de pontos, transações e acesso ao banco | Não conhece MCP nem HTTP |
| MCP | Traduz cada ferramenta em uma chamada ao núcleo | Não calcula nem consulta o banco |
| Web | Mostra a árvore e anula registros | Não tem regra própria |

No núcleo, o cálculo é separado do banco.
Ele recebe o plano, os registros e a data de hoje, e devolve valores, pontos, conquistas e atrasos.
Assim, a resposta de uma ferramenta e a árvore sempre usam a mesma conta.

O pacote fica em `src/mapa/` e expõe um só comando, `mapa`.

```text
src/mapa/
  nucleo/
    plano/
      dominio/          regras, sem banco
      infraestrutura/   todo o SQL
      aplicacao/        casos de uso e transações
  mcp/
  web/
```

- Cada assunto novo do núcleo segue a mesma divisão de `plano/`.
- A aplicação usa a infraestrutura, que usa o domínio, nunca o contrário.
- O que é comum a todos, como banco, migrações, relógio e erros, fica direto em `nucleo/`.
- O pacote `mapa` fica entre `src` e os demais porque um pacote `mcp` direto em `src` esconderia a biblioteca `mcp`.

## Modelo do plano

| Item | Fica dentro de | Guarda |
|---|---|---|
| Plano | Nenhum | Ano |
| Linha | Plano | Nome, descrição e peso |
| Objetivo | Linha | Nome e descrição |
| Indicador | Objetivo | Nome, descrição e tipo |
| Métrica | Indicador | Início, fim e valor a alcançar |

- **Tipos de indicador.**
  `contagem` soma o que aconteceu no período.
  `medida` usa o último valor do período e tem unidade e direção.
- **Período.**
  A métrica conta só o que aconteceu entre o início e o fim dela.
- **Pesos.**
  Os pesos das linhas somam 100%.
  O peso da linha é dividido por igual entre os indicadores, e o do indicador, por igual entre as métricas.
- **Estados do plano.**
  O plano está em montagem, valendo ou encerrado.
  Ele é encerrado sozinho no fim do ano.

## Tecnologias

As versões são as consultadas em 28/12/2026.
O `uv.lock` fixará as versões exatas.

| Peça | Escolha | Motivo |
|---|---|---|
| Linguagem | Python 3.12 ou mais novo, instalado pelo `uv` | O Python do `uv` traz um SQLite atual |
| Banco | SQLite 3.51.3 ou mais novo, pelo módulo `sqlite3` | Local e sem servidor |
| MCP | `mcp` 2.4 | SDK oficial, com servidor e cliente por stdio |
| Web | Starlette 1.11 com Uvicorn | Já são dependências do `mcp`, e a interface tem poucas rotas |
| Frontend | HTML, CSS, JavaScript e SVG | Sem etapa de build e sem nada carregado de fora |
| Cenários | `pytest-bdd` 9.0 | Explicado em [Testes](#testes) |
| Navegador nos testes | Playwright 1.66, com `pytest-playwright` | Navegador real, integrado ao pytest |

**Versão do SQLite.**
A documentação do [modo WAL](https://www.sqlite.org/wal.html) descreve um defeito raro que pode corromper o banco quando duas conexões gravam ao mesmo tempo.
Ele foi corrigido na versão 3.51.3.
Como cada IA abre um processo próprio, o RealLifeRPG se recusará a abrir o banco com uma versão anterior e dirá como corrigir.

## Banco

O banco é um arquivo único na pasta de dados do sistema operacional, ou na pasta indicada por `MAPA_DADOS`.

| Tabela | Guarda |
|---|---|
| `revisao` | Número que aumenta a cada escrita |
| `plano` | Ano e data da conclusão |
| `linha` | Plano, nome, descrição e peso percentual |
| `objetivo` | Linha, nome e descrição |
| `indicador` | Objetivo, nome, descrição, tipo, unidade e direção |
| `metrica` | Indicador, início, fim e valor |
| `registro` | Valor, data do fato, data da gravação, texto original, evidência, cliente, números usados no cálculo e anulação |
| `operacao` | Chave da operação e resposta devolvida |
| `proposta` | Código, mudança, revisão do plano e validade |
| `alteracao` | Valor antigo, valor novo, motivo e data |

- **Registros são a fonte da verdade.**
  Valor atual, pontos, conquistas e atrasos são calculados a cada leitura e nunca gravados como estado.
- **Números exatos.**
  Valores são guardados como texto decimal e calculados como fração.
  Isso evita que um arredondamento decida se uma métrica foi alcançada.
- **Anulação sem apagar.**
  O registro anulado continua no banco, com data e motivo.
- **Repetição segura.**
  A chave da operação e o registro são gravados na mesma transação.
- **Um plano valendo por vez.**
  O estado é calculado da data da conclusão, do ano do plano e da data de hoje.
  A regra é conferida dentro da transação de escrita.
- **Ids nunca reaproveitados.**
  O id de um item removido não volta a ser usado.
- **Esquema versionado.**
  `PRAGMA user_version` indica quais migrações faltam.

### Vários processos

- O banco usa WAL, `busy_timeout` e chaves estrangeiras ativas em toda conexão.
- Cada escrita começa com `BEGIN IMMEDIATE`, lê o estado, valida, grava e termina.
  Reservar a escrita antes de ler impede que dois processos decidam sobre o mesmo estado antigo.
- Nenhum processo guarda o plano em memória entre chamadas.
- O arquivo precisa estar em disco local, porque WAL não funciona em pasta de rede.

## Interface web

- O servidor escuta só em `127.0.0.1`.
- Toda requisição tem o `Host` validado, e toda escrita também exige `Origin` da própria interface e um token da página.
- O navegador consulta a revisão a cada segundo e só busca a árvore quando ela muda.
  Toda escrita aumenta a revisão, inclusive registros e anulações.
- Os textos do banco são inseridos como texto, nunca como HTML.
- `mapa demo` usa um banco temporário com o plano de exemplo.

## Testes

### Ferramenta que executa o Gherkin

A escolha é o [`pytest-bdd`](https://github.com/pytest-dev/pytest-bdd).

| Critério | `pytest-bdd` 9.0 | `behave` 1.3 |
|---|---|---|
| Gherkin em português | Sim | Sim |
| `Regra` e `Contexto` | Sim | Sim |
| Executor | O próprio pytest | Executor separado |
| Navegador | Fixtures do `pytest-playwright` | Integração escrita à mão |
| Testes do núcleo | Mesmo comando e mesmo relatório | Exige outra ferramenta |

O `pytest-bdd` não executa passos assíncronos, e o cliente MCP é assíncrono.
Um portal do AnyIO, em outra thread, resolve isso sem mudar os cenários.

A combinação foi testada em um protótipo descartável.
Um cenário em português chamou um servidor MCP real por stdio e conferiu o resultado em um navegador real.
Um passo sem implementação fez o teste falhar, como esperado.

### Organização

- `tests/e2e/features/` guarda um arquivo `.feature` por entrega.
- `tests/e2e/` guarda os passos em Python.
- `tests/unitario/src/` espelha `src/` e guarda os testes de regra, sem banco nem disco.
- `tests/integracao/` guarda os testes que usam o banco ou o disco.
- `tests/estresse/` guarda os testes de volume, concorrência e falhas.

Os cenários usam o sistema por fora, com cliente MCP por stdio e navegador em 1440, 720 e 375 px.
Um arquivo `.feature` aprovado só passa a ser executado quando a implementação da sua funcionalidade começa.

Para que os cenários sejam repetíveis:

- Cada cenário usa uma pasta própria em `MAPA_DADOS`.
- `MAPA_AGORA` fixa a data e a hora do processo, só para testes.
  Sem isso, cenários com atraso ou data futura dependeriam do dia da execução.
- `mapa web --porta` permite usar uma porta livre.

## Ordem de entrega

| Nº | Entrega | Depende de | Arquivo de cenários |
|---|---|---|---|
| 0 | Base | Nenhuma | `00-base.feature` |
| 1 | Montar o plano do ano por conversa | 0 | `01-montar-plano.feature` |
| 2 | Registrar valores sem duplicar | 1 | `02-registrar-valores.feature` |
| 3 | Calcular indicadores a partir de outros registros | 2 | `03-calcular-indicadores.feature` |
| 4 | Subir o nível com evidência | 2 | `04-subir-nivel.feature` |
| 5 | Acompanhar métricas, pontos e atrasos | 2, 3 e 4 | `05-acompanhar-metas.feature` |
| 6 | Fazer a revisão periódica com a IA | 5 | `06-revisao-periodica.feature` |
| 7 | Propor e confirmar mudanças no plano | 5 | `07-mudar-plano.feature` |
| 8 | Explorar o plano como árvore | 5 | `08-explorar-arvore.feature` |
| 9 | Anular um registro pela IA e pela árvore | 2 e 8 | `09-anular-registro.feature` |

- **A base traz o que todas usam:** pacote, banco, migrações, servidor MCP, servidor web e estrutura de testes.
- **A funcionalidade 2 traz o cálculo de pontos**, porque a resposta de um registro mostra os pontos antes e depois.
  As funcionalidades 3 e 4 acrescentam seus tipos de indicador.
- **A funcionalidade 5 traz o que depende do calendário:** atrasos, pontos esperados, "falta medir" e "falta informar".
- **As funcionalidades 6, 7 e 8 são independentes entre si** e podem mudar de ordem.
- **A anulação pela IA** só depende da funcionalidade 2.
  A anulação pela árvore espera a 8.
- **`mapa verificar`** nasce com a base e ganha conferências a cada entrega.

## Quando uma funcionalidade está pronta

1. Os cenários foram aprovados antes da implementação.
2. Todos os cenários passam, inclusive os das funcionalidades anteriores.
3. Lint, tipos, testes e análise de qualidade passam.
4. Nenhum dado pessoal entrou no repositório.

Os comportamentos ainda em aberto são decididos nos cenários de cada entrega.
