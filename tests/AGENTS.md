# Instruções para testes

- `e2e/` usa o sistema por fora: cliente MCP real por stdio ou navegador real.
  Um passo não importa `mapa.nucleo` nem lê o banco.
- `unitario/src/` espelha `src/` e testa o cálculo e as regras direto, sem banco nem arquivo, para casos numerosos demais para o e2e.
- `integracao/` testa o que usa banco ou disco.
- `estresse/` testa volume, concorrência e falhas, e não roda junto com os outros.
- Cada teste usa a própria pasta em `MAPA_DADOS` e fixa a data com `MAPA_AGORA`.
- O servidor web de teste usa uma porta livre, nunca a 8427.
- Não use espera fixa: aguarde a condição, com limite de tempo.
- Não repita automaticamente um teste que falhou.
  Teste instável é defeito.
- Os cenários de navegador conferem 1440, 720 e 375 px.
- Os passos são síncronos, e o cliente MCP roda por um portal do AnyIO.
