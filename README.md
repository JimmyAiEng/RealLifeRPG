# RealLifeRPG

Seu plano do ano como uma árvore de habilidades, atualizada por conversa com a IA que você já usa.

> **Estado:** em construção, já utilizável por conversa.
> Dá para montar o plano, registrar valores, fazer a revisão da semana e aplicar a prova de domínio.
> A árvore no navegador ainda não existe.
> Veja o que está pronto e o que falta em [Funcionalidades](#funcionalidades).

![Árvore circular de um plano fictício no meio do ano, com cinco linhas de desenvolvimento e um anel por trimestre](docs/arvore.svg)

*Imagem ilustrativa de como a árvore será, com dados fictícios.
Há um plano de exemplo em [`exemplos/plano-exemplo.json`](exemplos/plano-exemplo.json).*

## Descrição

O RealLifeRPG é um software local que guarda o plano anual de uma pessoa e o mostrará como uma árvore de habilidades.
Qualquer IA compatível com [MCP](https://modelcontextprotocol.io) pode se conectar a ele para montar o plano e registrar os avanços.
Os dados ficam no seu computador, e o software não chama nenhum modelo de IA por conta própria.

## Objetivo

Impedir que o plano do ano seja esquecido.
O projeto terá dado certo se, em dezembro, a pessoa ainda registrar toda semana e confiar no que a árvore mostra.

- **Conversar em vez de preencher:** você conta o que aconteceu, e a IA registra.
- **Uma revisão por semana:** a IA percorre cada linha do plano e pergunta o que avançou.
- **Avaliação neutra:** o atraso deve aparecer com clareza, sem elogio automático.

## Como o plano se organiza

| Conceito | O que é | Exemplo |
|---|---|---|
| Linha de Desenvolvimento | Agrupa objetivos e tem um peso no ano | Pessoal, com 30% |
| Objetivo | O que melhorar no ano | Melhorar o condicionamento |
| Indicador | O que se mede | Barras seguidas |
| Métrica | Valor a alcançar num período, com início e fim | 10 barras, de julho a dezembro |
| Registro | Valor, com data e as palavras da pessoa | 8 barras em 12 de junho |

O ano vale 100%, divididos entre as linhas conforme o peso que você der a cada uma.
O peso da linha se divide por igual entre os indicadores, e o do indicador, por igual entre as métricas.
Cada métrica rende por partes: metade do caminho até o alvo rende metade do peso dela.

## Funcionalidades

### Prontas

- [x] Montar o plano do ano por conversa: linhas com seus pesos, objetivos, indicadores e métricas.
- [x] Registrar valores de indicadores por conversa, sem duplicar, e ver o progresso de cada métrica.
- [x] Fazer a revisão da semana com a IA, linha por linha.
- [x] Comprovar o domínio de um assunto numa prova aplicada pela IA, com um roteiro do sistema.

### Em construção

- [ ] Mudar o plano durante o ano, com motivo e histórico.
- [ ] Acompanhar o ano, o mês e o trimestre: o que foi conquistado e o que está em atraso.
- [ ] Explorar o plano como árvore no navegador.
- [ ] Anular um registro pela IA e pela árvore.

Por enquanto, um plano concluído não pode ser alterado, e um registro gravado não pode ser corrigido nem anulado.
O comando `mapa web` já existe, mas só abre uma página com o nome do programa.

## Instalação

Você precisa do [uv](https://docs.astral.sh/uv/getting-started/installation/) e do Git.
O comando abaixo instala o `mapa` a partir da `main` deste repositório:

```bash
uv tool install --managed-python git+https://github.com/JimmyAiEng/RealLifeRPG
```

A opção `--managed-python` usa o Python do uv, que traz um SQLite atual.
O RealLifeRPG se recusa a abrir o banco com um SQLite anterior ao 3.51.3, comum no Python do sistema.
Se o terminal não encontrar o `mapa`, rode `uv tool update-shell` e abra outro terminal.

Até agora, só o Linux é conferido nos testes.

## Uso

### Conectar uma IA

A IA inicia o comando `mapa mcp` e conversa com ele pela entrada e saída padrão.
No Claude Code, por exemplo, conecte assim:

```bash
claude mcp add --scope user reallife-rpg -- mapa mcp
```

Em outra IA compatível com MCP, cadastre um servidor local (stdio) com o comando `mapa` e o argumento `mcp`.

### Primeira conversa

Comece contando o que você quer do ano:

> Quero montar o meu plano de 2027.
> A linha Pessoal vale 30%, e a linha Carreira, 70%.
> Em Pessoal, quero melhorar o condicionamento e chegar a 5 barras seguidas até junho e a 10 até dezembro.
> Em Carreira, quero aumentar o networking, com 12 cafés com pessoas de outras áreas em cada semestre.

A IA monta o plano com você e mostra o que falta.
Revise tudo antes de pedir para concluir, porque o plano concluído ainda não pode ser alterado.

Com o plano concluído, conte o que aconteceu:

> Hoje consegui fazer 4 barras seguidas.

Uma vez por semana, peça a revisão:

> Vamos fazer a revisão da semana.

### Onde ficam os dados

Tudo fica num banco SQLite, o `mapa.db`, na pasta de dados do seu usuário.
No Linux, ela é `~/.local/share/RealLifeRPG`.
Para usar outra pasta, defina a variável de ambiente `MAPA_DADOS`, também na configuração da IA que inicia o `mapa mcp`.
A pasta precisa estar em disco local, e não na rede.

Para saber onde está o banco e conferir se ele está íntegro, rode:

```bash
mapa verificar
```

O banco é criado na primeira vez que uma IA se conecta.
