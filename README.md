# RealLifeRPG

Seu plano do ano como uma árvore de habilidades, atualizada por conversa com a IA que você já usa.

> **Estado:** em planejamento.
> Ainda não há versão para instalar, e tudo o que está descrito aqui é o que será construído.

![Árvore circular de um plano fictício no meio do ano, com cinco linhas de desenvolvimento e um anel por trimestre](docs/arvore.svg)

*Imagem ilustrativa, com dados fictícios.
Há um plano de exemplo em [`exemplos/plano-exemplo.json`](exemplos/plano-exemplo.json).*

## Descrição

O RealLifeRPG é um software local que guarda o plano anual de uma pessoa e o mostra como uma árvore de habilidades.
Qualquer IA compatível com [MCP](https://modelcontextprotocol.io) poderá se conectar a ele para montar o plano e registrar os avanços.
Os dados ficam no seu computador, e o software não chama nenhum modelo de IA por conta própria.

## Objetivo

Impedir que o plano do ano seja esquecido.
O projeto terá dado certo se, em dezembro, a pessoa ainda registrar toda semana e confiar no que a árvore mostra.

- **Conversar em vez de preencher:** você conta o que aconteceu, e a IA registra.
- **Uma revisão por semana:** a IA percorre cada linha do plano e pergunta o que avançou.
- **Avaliação neutra:** o atraso aparece com clareza, sem elogio automático.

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

## Funcionalidades planejadas

Nenhuma está pronta ainda.

- [ ] Montar o plano do ano por conversa: linhas com seus pesos, objetivos, indicadores e métricas.
- [ ] Registrar valores de indicadores por conversa, sem duplicar.
- [ ] Fazer a revisão da semana com a IA, linha por linha.
- [ ] Comprovar o domínio de um assunto numa prova aplicada pela IA, com um roteiro do sistema.
- [ ] Mudar o plano durante o ano, com motivo e histórico.
- [ ] Acompanhar o ano, o mês e o trimestre: o que foi conquistado e o que está em atraso.
- [ ] Explorar o plano como árvore no navegador.
- [ ] Anular um registro pela IA e pela árvore.
