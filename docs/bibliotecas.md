# Bibliotecas

## Como uma biblioteca entra

Toda dependência direta nova, de uso ou de desenvolvimento, precisa da aprovação da pessoa responsável pelo projeto antes de ser instalada.
O pedido fica na demanda e responde:

1. Que problema ela resolve, e por que a biblioteca padrão ou uma já aprovada não resolve?
2. A licença é MIT, BSD, Apache 2.0, ISC, PSF ou MPL 2.0?
3. Houve versão publicada nos últimos 12 meses?
4. Existe falha de segurança conhecida sem correção?
5. Quantas dependências indiretas ela traz?
6. Funciona no Python mínimo do projeto?

Uma resposta desfavorável não proíbe a biblioteca, mas precisa aparecer no pedido.

## Regras

- O `uv.lock` é versionado e fixa todas as versões, inclusive as indiretas.
- O `pyproject.toml` declara só dependências diretas, com versão mínima e limite na próxima versão maior.
- Atualizar uma biblioteca aprovada não pede nova aprovação, se todas as verificações passarem.
  Mudança de versão maior ou de licença pede.
- Falha conhecida de severidade alta ou crítica é corrigida antes de qualquer outra entrega.
- Biblioteca sem uso é removida.
- A interface web não carrega nada de fora do computador.
- As ações do GitHub são fixadas pelo hash do commit.

## Aprovadas

Versões e licenças conferidas em 28/12/2026.

| Biblioteca | Versão | Licença | Uso |
|---|---|---|---|
| `mcp` | 2.4 | MIT | Servidor MCP e cliente dos testes |
| `starlette` | 1.11 | BSD-3-Clause | Interface web |
| `uvicorn` | 0.58 | BSD-3-Clause | Servidor da interface web |
| `platformdirs` | 4.16 | MIT | Pasta de dados de cada sistema operacional |
| `pydantic` | 2.14 | MIT | Tipos dos campos que as ferramentas MCP mostram à IA |
| `pytest` | 9.2 | MIT | Testes |
| `pytest-bdd` | 9.0 | MIT | Cenários em Gherkin |
| `playwright` | 1.66 | Apache-2.0 | Navegador nos testes, em Python e em npm |
| `pytest-playwright` | 0.10 | Apache-2.0 | Navegador integrado ao pytest |
| `pytest-cov` | 7.1 | MIT | Cobertura |
| `ruff` | 0.17 | MIT | Formato, lint e regras de segurança |
| `mypy` | 2.5 | MIT | Tipos |
| `import-linter` | 2.18 | BSD | Limites entre as camadas |
| `actions/checkout` | 7.0 | MIT | Verificações no GitHub |
| `astral-sh/setup-uv` | 10.4 | MIT | Verificações no GitHub |

O pacote npm do `playwright` serve só para instalar o navegador no ambiente da Fabriquinha.
Ele não faz parte do software.
