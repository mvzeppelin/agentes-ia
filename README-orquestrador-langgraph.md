# Orquestrador + subagentes, com ciclo (LangGraph) — Exemplo 4

> Pré-requisito: leia primeiro o [README.md](README.md) principal (conceitos,
> teoria, setup do ambiente) e o [README-langgraph.md](README-langgraph.md)
> (Exemplo 3). Este documento assume que você já entende nó, aresta, aresta
> condicional e estado do LangGraph.

## O que muda em relação ao Exemplo 3

No Exemplo 3, a aresta condicional decidia entre duas opções calculadas com
certeza por Python (`palpite < segredo` ou não). Aqui, quem decide o próximo
nó é o **próprio modelo**, interpretando uma frase em linguagem natural — é
o padrão **supervisor / orquestrador**, muito comum em sistemas multiagente
de verdade: um agente que não resolve nada sozinho, só lê o pedido e decide
**para qual especialista encaminhar**.

E, assim como o Exemplo 3 tem um CICLO (`juiz -> advinhador -> juiz -> ...`),
este exemplo também tem um: cada subagente pode **devolver o controle ao
orquestrador** em vez de encerrar direto, quando percebe que parte do pedido
original não é da sua alçada. O orquestrador então roteia essa parte
restante para o outro especialista.

## O cenário: central de atendimento de uma operadora

Arquivo: [orquestrador_langgraph.py](orquestrador_langgraph.py)

```
                      ┌────────────────┐
             ┌───────▶│  FATURAMENTO    │──┬──▶ [FIM] END
             │        │  (subagente)    │  │
             │        └────────────────┘  │
  mensagem  ┌┴───────────────┐            │ [ENCAMINHAR: ...]
  do cliente│  ORQUESTRADOR   │◀───────────┘
  ─────────▶│  (classifica)   │◀───────────┐
             └┬───────────────┘            │ [ENCAMINHAR: ...]
             │        ┌────────────────┐  │
             └───────▶│    SUPORTE      │──┴──▶ [FIM] END
                      │  (subagente)    │
                      └────────────────┘
```

- **ORQUESTRADOR**: lê o que falta resolver e classifica em `FATURAMENTO`
  ou `SUPORTE` — nada mais. Não responde ao cliente, não consulta nada.
- **Subagente FATURAMENTO**: especialista em cobrança. Consulta um "banco de
  dados" fictício (`FATURAS`, um dicionário Python) e responde com base em
  dado real, nunca inventado.
- **Subagente SUPORTE**: especialista técnico. Consulta status de serviço
  por região (`STATUS_SERVICO`) e, se detectar instabilidade, abre um
  chamado automaticamente (`abrir_chamado`).

Cada subagente é um nó normal do grafo, com seu próprio system prompt
("persona") e acesso a suas próprias ferramentas Python — exatamente como
no Exemplo 3, o LLM só decide a parte que exige julgamento (como redigir a
resposta), e o dado factual (valor da fatura, status do serviço) vem sempre
de código determinístico.

## O ciclo: como o subagente devolve o controle

Cada subagente termina sua resposta com um marcador de controle que o
próprio LLM é instruído a gerar:

- `[FIM]` — o pedido original não tinha mais nada fora do seu domínio.
- `[ENCAMINHAR: <resumo do que falta>]` — sobrou algo de fora do escopo.

A função `extrair_marcador()` (Python puro, igual a `extrair_valor()` do
Exemplo 2) separa esse marcador do texto visível ao cliente e devolve o
resumo do que falta, se houver. Com esse resumo, o grafo volta pro nó
`orquestrador`, que roteia especificamente esse trecho para o outro
especialista — em vez de reclassificar a mensagem inteira do zero.

Duas travas de segurança (mesmo princípio do `MAX_TENTATIVAS` do Exemplo 3
e do `MAX_RODADAS` do Exemplo 2, adaptado a só 2 especialistas):

1. **`MAX_HOPS = 2`**: um atendimento nunca passa por mais de 2 subagentes.
2. **Rota já visitada é bloqueada em código** (não confiando no LLM): se o
   orquestrador classificar de novo a mesma categoria já usada, o código
   força a outra automaticamente — só existem 2 especialistas, então não
   há ambiguidade real possível na segunda rodada.

## Como rodar

```bash
# com o venv do README principal já ativado e o .env já configurado
python orquestrador_langgraph.py
```

## Resultado real (execução real, sem edição)

**Caso 1 — pedido com DUAS partes, aciona os dois especialistas:**

```
Cliente: internet caiu na regiao sul e alem disso a fatura 123 venceu, quero entender os dois problemas
[ORQUESTRADOR]: roteando para => SUPORTE
[SUPORTE]: Atualmente, há instabilidade na internet na região sul, e a
equipe já foi notificada, com previsão de normalização em 2 horas. Um
chamado foi aberto automaticamente, e o protocolo é PROT-33703.
[ORQUESTRADOR]: recebendo de volta -- ainda falta: dúvida sobre valor da fatura
[ORQUESTRADOR]: roteando para => FATURAMENTO
[FATURAMENTO]: A fatura 123 tem um valor de R$ 249,90 e o vencimento está
marcado para 10/09/2026. Atualmente, a situação da fatura é em aberto. Se
precisar de mais informações sobre o pagamento, estou à disposição.
(atendimento encerrado em 2 etapa(s): suporte -> faturamento)
```

**Caso 2 — pedido simples, resolve numa etapa só (sem encaminhar à toa):**

```
Cliente: minha fatura 456 ja foi paga?
[ORQUESTRADOR]: roteando para => FATURAMENTO
[FATURAMENTO]: Sua fatura 456 já foi paga e está quitada, com valor de
R$ 0,00. O vencimento não se aplica, pois a fatura já foi regularizada.
(atendimento encerrado em 1 etapa(s): faturamento)
```

Repare no Caso 1: o orquestrador roteou primeiro para SUPORTE (a parte
"internet caiu" domina a frase). O subagente de suporte resolveu **só** a
parte técnica, reconheceu que sobrava uma dúvida de fatura fora do seu
domínio, e anexou o marcador `[ENCAMINHAR: dúvida sobre valor da fatura]`
(removido do texto mostrado ao cliente). O grafo voltou pro orquestrador,
que roteou esse trecho para FATURAMENTO — sem reprocessar a parte técnica,
já resolvida. O protocolo `PROT-33703` e o valor `R$ 249,90` não vieram do
LLM: vieram de `abrir_chamado()` e `FATURAS["123"]`, Python puro.

No Caso 2, o LLM corretamente decidiu `[FIM]` — o atendimento não
"inventou" um segundo encaminhamento desnecessário.

## Por que isso importa (o que este exemplo ensina que os anteriores não ensinam)

1. **Roteamento por julgamento, não por regra fixa**: diferente do
   `if acertou / senão` do Exemplo 3, aqui não existe um `if "fatura" in
   mensagem` escrito à mão — é o LLM interpretando a intenção. Isso aguenta
   frases indiretas, mas também pode errar a classificação (veja abaixo).
2. **Separação de responsabilidade entre orquestrador e especialistas**: o
   orquestrador nunca vê `FATURAS` nem `STATUS_SERVICO` — só decide a rota.
   Cada subagente só vê o que precisa para o próprio domínio. Isso significa
   que dá pra trocar/adicionar um subagente (ex: "CANCELAMENTO") sem mexer
   na lógica dos outros dois.
3. **O princípio "quem calcula é o Python" continua valendo dentro de cada
   subagente**: tanto `no_faturamento` quanto `no_suporte` resolvem o fato
   (valor da fatura, status do serviço, número de protocolo) em código
   determinístico ANTES de chamar o LLM, e instruem o modelo a usar
   "exatamente estes dados, não invente outros". O LLM redige; não decide
   fatos.
4. **`temperature=0` no classificador, `temperature>0` no atendente**: a
   classificação (`llm_classificador`) precisa ser consistente — não
   queremos que a mesma frase mude de rota entre execuções — enquanto a
   resposta ao cliente (`llm_atendente`) pode variar um pouco na redação
   sem problema.

## Tradeoff em relação ao loop manual / grafo com condição numérica

Um roteamento por julgamento do LLM é mais flexível (entende frases que um
`if` nunca cobriria todas), mas é **não-determinístico e mais difícil de
testar**: a mesma pergunta ambígua ("meu boleto não chegou e a internet tá
lenta") pode ser roteada de formas diferentes em execuções diferentes, e só
dá pra descobrir isso testando várias vezes — diferente do Exemplo 3, onde
o mesmo estado sempre produz a mesma decisão. Em produção, esse tipo de
orquestrador costuma vir acompanhado de métricas de acerto de classificação
e, às vezes, de um subagente extra que trata casos ambíguos pedindo
esclarecimento antes de rotear.

## Próximo nível

Ideias para expandir sozinho a partir daqui: um terceiro subagente (ex:
CANCELAMENTO, o que exigiria trocar a trava fixa de `MAX_HOPS`/"rota já
visitada" por uma lista de rotas pendentes, já que com 3+ especialistas
"forçar a outra rota" deixa de ser determinístico), ou um subagente que,
em vez de só reconhecer que sobrou algo fora do escopo, também sinalize
quando NÃO conseguiu resolver a própria parte (ex: sistema de faturas fora
do ar) para o orquestrador tentar de novo ou escalar para um humano.
