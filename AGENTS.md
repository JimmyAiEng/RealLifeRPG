# Instruções para agentes

O RealLifeRPG é um software local que guarda o plano anual de uma pessoa, mostra esse plano como árvore e recebe registros por MCP.

## Leia antes de mudar algo

- [`docs/planejamento.md`](docs/planejamento.md): camadas, banco, testes e ordem de entrega.
- [`docs/requisitos.md`](docs/requisitos.md): requisitos não funcionais e periodicidade das verificações.
- [`docs/bibliotecas.md`](docs/bibliotecas.md): bibliotecas aprovadas e como pedir uma nova.
- `tests/e2e/features/`: o comportamento aprovado, em Gherkin.

## Comandos

| Para | Comando |
|---|---|
| Preparar o ambiente | `uv sync` |
| Conferir formato e lint | `uv run ruff format --check` e `uv run ruff check` |
| Conferir tipos | `uv run mypy` |
| Conferir as camadas | `uv run lint-imports` |
| Rodar testes do núcleo e e2e | `uv run pytest --cov` |
| Rodar testes de estresse | `uv run pytest tests/estresse` |
| Procurar falhas em bibliotecas | `uv audit` |

## Comportamento

- O `.feature` aprovado define o comportamento.
  Não mude um cenário para fazer o teste passar: se ele parecer errado, pare e pergunte.
- Faça só o que a demanda pede.
  Se faltar algo, aponte e pergunte, sem acrescentar por conta própria.
- Ao corrigir um defeito, reproduza-o primeiro com um teste que falha.
- Lint, teste quebrado ou teste instável é corrigido quando aparece, mesmo que a causa seja anterior.

## Código

- Nomes em português, que digam para que servem.
- Não escreva comentários.
  Docstrings são permitidas, e diretivas como `noqa` só com o código da regra.
  Se um trecho precisa de explicação, renomeie ou extraia uma função.
- Regras de negócio ficam no núcleo.
  `mapa.mcp` e `mapa.web` só traduzem a entrada e a saída.
- `mapa.nucleo` não importa `mapa.mcp`, `mapa.web`, `mcp` nem `starlette`.
- Só `mapa.nucleo` acessa o banco, e toda escrita usa a transação de escrita de `mapa.nucleo.banco`.
- Valores são decimais exatos ou frações.
  Não use `float` em valor, ponto ou comparação de meta.
- A data de hoje vem de `mapa.nucleo.relogio`, nunca direto do sistema.
- Todo erro mostrado à pessoa diz o que faltou e como corrigir.
- No servidor MCP, nada além do protocolo vai para a saída padrão.
- Migração publicada não é alterada: crie outra.

## Privacidade

- O repositório é público.
- Código, testes, commits e PRs usam só dados fictícios, de `exemplos/plano-exemplo.json`.
- Nunca leia nem copie o banco real da pessoa.
  Testes sempre definem `MAPA_DADOS` com uma pasta temporária.
