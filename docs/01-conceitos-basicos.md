[← voltar ao índice](../README.md)

# 1. Conceitos básicos: o que é um agente de IA

## A ideia em uma frase

> Um agente de IA é um modelo de linguagem que, em vez de só "conversar",
> pode **pedir para executar código** (uma "ferramenta") quando precisa de
> um dado ou ação que ele mesmo não sabe fazer — e o **seu programa Python**
> é quem executa esse código de verdade.

O modelo nunca calcula, nunca olha o relógio, nunca acessa a internet.
Ele só prevê texto. Quem faz o trabalho concreto é sempre código comum
(no nosso caso, funções Python). O "agente" é a combinação de:

```
modelo de linguagem (decide o quê fazer) + ferramentas (fazem de verdade) + loop (repete até ter resposta)
```

## Analogia

Pense num **atendente de balcão que não sabe fazer nada sozinho**, mas tem
um caderno de telefones de especialistas:

- Cliente pergunta "quanto é 234 × 17?"
- O atendente não sabe de cabeça, mas sabe que existe um "departamento de
  cálculo" — liga pra lá, pede o resultado, recebe a resposta, e repassa
  pro cliente com educação.
- Se o cliente só disser "oi, bom dia", o atendente não precisa ligar pra
  ninguém — responde direto.

O modelo de IA é o atendente. As funções Python (`calculator`,
`get_current_time`, `roll_dice`) são os "departamentos especialistas".

## Chatbot comum vs. Agente

| | Chatbot comum | Agente (este projeto) |
|---|---|---|
| Responde perguntas | Sim | Sim |
| Executa cálculo real | Não (pode "chutar" a conta) | Sim, via função Python |
| Decide sozinho quando usar uma ferramenta | Não existe esse conceito | Sim, o modelo decide |
| Pode errar dado factual (hora, resultado de conta) | Comum | Muito raro, pois quem calcula é código, não o modelo |

---

Próximo: [Exemplo 1 — agente com ferramentas](02-exemplo1-agente-ferramentas.md)
