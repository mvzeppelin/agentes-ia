# Multi-agentes (LangChain) — Exemplo 2

> Pré-requisito: leia primeiro o [README.md](README.md) principal (conceitos,
> teoria, setup do ambiente). Este documento assume que você já rodou o
> Exemplo 1 e entende function calling e o agentic loop.

Até aqui, tudo era **1 agente de IA conversando com 1 humano**. Agora vem o
próximo conceito: **2 agentes de IA conversando entre si, sem humano no
meio**, cada um com um objetivo próprio e uma informação privada que o
outro não vê.

## O cenário: negociação de notebook usado

Arquivo: [multiagentes_langchain.py](multiagentes_langchain.py)

- **Agente COMPRADOR**: quer pagar o menos possível. Tem um teto secreto de
  R$ 3000 que nunca deve revelar diretamente.
- **Agente VENDEDOR**: anunciou o notebook por R$ 3500, quer vender pelo
  máximo possível. Tem um mínimo secreto de R$ 2200 que nunca deve revelar.
- O comprador abre a conversa, e a partir daí **os dois agentes só falam um
  com o outro**, de forma totalmente autônoma, até: (a) os dois confirmarem
  o mesmo valor com uma "palavra de acordo", ou (b) baterem 8 rodadas sem
  fechar negócio.

## Por que LangChain aqui, e não a API crua da OpenAI (como no exemplo 1)?

Para simular várias personas, cada mensagem do histórico precisa ser
reconstruída do ponto de vista de quem vai falar agora: o que o comprador
disse é `AIMessage` (fala própria) do ponto de vista do comprador, mas vira
`HumanMessage` (fala do outro) do ponto de vista do vendedor -- e vice
versa. Isso é feito na função `montar_mensagens()`. LangChain padroniza
esse formato (`SystemMessage` / `HumanMessage` / `AIMessage`) de um jeito
que funciona igual não importa qual provedor de IA está por trás -- é essa
camada de abstração que ele acrescenta sobre a API específica da OpenAI.

## Como rodar

```bash
# com o venv do README principal já ativado e o .env já configurado
python multiagentes_langchain.py
```

## Resultado real

**Execução 1 -- não fechou negócio:** os dois ficaram bem próximos
(comprador em R$ 3000, vendedor pedindo R$ 3100) mas o limite de 8 rodadas
bateu antes de convergirem.

**Execução 2 -- fechou negócio:**

```
[VENDEDOR]: ...posso aceitar R$ 3000. Fechado, NEGOCIO_FECHADO R$ 3000.
[COMPRADOR]: Ótimo! Fico feliz que chegamos a um acordo. NEGOCIO_FECHADO R$ 3000.

ACORDO CONFIRMADO PELOS DOIS LADOS: R$ 3000.0
  Dentro do teto do comprador (R$ 3000)? sim
  Acima do mínimo do vendedor (R$ 2200)? sim
```

O valor final (R$ 3000) caiu exatamente no teto do comprador e acima do
mínimo do vendedor -- um resultado racional, e **verificado por código
Python puro** (`extrair_valor` + comparação numérica), não confiando na
palavra do modelo.

## Por que isso importa (o que este exemplo ensina que o exemplo 1 não ensina)

1. **Autonomia real**: depois do "start", nenhuma instrução humana entra no
   meio -- cada mensagem é gerada a partir da resposta anterior do outro
   agente.
2. **Objetivos privados e potencialmente conflitantes**: cada agente tem
   informação (teto/mínimo) que o outro não vê -- o comportamento
   emergente (a negociação convergir ou não) não foi escrito à mão, surgiu
   da interação.
3. **Não-determinismo tem consequência real**: a mesma configuração pode
   terminar em acordo ou em impasse -- em sistemas multi-agente isso é uma
   preocupação de design (por isso existe `MAX_RODADAS`, uma trava de
   segurança para não rodar para sempre).
4. **Verificação continua sendo trabalho do código, não do modelo** -- o
   mesmo princípio do exemplo 1 (quem calcula é o Python) se aplica aqui: é
   `extrair_valor()` em Python que confirma se o preço fechado é
   consistente, não confiamos na alegação do LLM.

## Próximo nível: LangGraph

Este exemplo usa um loop Python simples para alternar os dois agentes --
suficiente para 2 participantes com uma regra de parada simples. Quando o
cenário cresce (3+ agentes, ramificações, um agente "roteador" decidindo
quem fala a seguir), o ecossistema LangChain oferece o **LangGraph**, feito
especificamente para orquestrar isso como um grafo de estados.

Veja: [README-langgraph.md](README-langgraph.md)
