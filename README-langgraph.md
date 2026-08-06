# LangGraph — Exemplo 3 (versão bem devagar)

> Pré-requisito: leia primeiro o [README.md](README.md) principal (conceitos,
> teoria, setup do ambiente) e o [README-multiagentes-langchain.md](README-multiagentes-langchain.md)
> (Exemplo 2).

Este documento existe porque LangGraph confunde muita gente na primeira
vez -- e com razão: ele introduz um jeito de pensar (grafos, nós, estado)
que não existe no exemplo 1 nem no exemplo 2. Então aqui a gente vai
**devagar, com analogia, peça por peça, e só depois o código todo junto**.

## 1. O exemplo: o jogo "estou pensando num número"

Você já jogou isso quando criança. Uma pessoa pensa num número secreto
(digamos, entre 1 e 100), e a outra vai chutando -- a cada chute, recebe a
dica "maior" ou "menor", até acertar.

Neste exemplo, o **Python** pensa no número secreto, um **agente de IA**
(o ADIVINHADOR) chuta, e um pedaço de **código Python puro** (o JUIZ) dá a
dica -- sem nenhuma chamada de IA, só uma comparação de números:

```
   ┌──────────────┐   chuta um número    ┌──────────────┐
   │  ADIVINHADOR │ ───────────────────▶ │     JUIZ      │
   │    (LLM)      │                      │  (Python puro) │
   └──────────────┘ ◀─────────────────── └──────────────┘
                        "maior" / "menor" / "acertou"
```

Se a dica foi "acertou", o jogo acaba. Se não, o chute + a dica viram
histórico, e o ADIVINHADOR chuta de novo, agora sabendo mais.

Isso, sozinho, **já é o exemplo inteiro**. O LangGraph só dá nomes técnicos
pras peças desse jogo:

| No jogo | No LangGraph | No nosso código |
|---|---|---|
| A pessoa que chuta | um **nó** (`node`) | a função `no_advinhador` |
| A pessoa que dá a dica | outro **nó** | a função `no_juiz` |
| "depois de chutar, sempre ouça a dica" | uma **aresta fixa** (`edge`) | `advinhador -> juiz` |
| "se acertou, acaba; se não, chuta de novo" | uma **aresta condicional** | a função `decidir_proximo_passo` |
| O caderninho com o histórico de chutes e o intervalo restante | o **estado** (`state`) | o dicionário `EstadoJogo` |
| As regras do jogo, escritas antes de começar a jogar | o **grafo** (`StateGraph`) | a variável `grafo` |
| Começar a partida | **compilar e rodar** | `grafo.compile()` e depois `app.invoke(...)` |

Se você entendeu o jogo acima, você já entendeu o LangGraph. O resto deste
documento é só mostrar como esse jogo vira código Python.

## 2. O "caderninho" (o estado) -- a peça mais importante de entender

Antes de ver os nós, precisa entender o que anda entre eles. No nosso
código, é isto:

```python
class EstadoJogo(TypedDict):
    segredo: int          # o número que o Python escolheu (o agente NUNCA vê este campo)
    palpite: int            # o último chute do agente
    tentativas: int           # quantas vezes já chutou
    historico: list             # lista de textos tipo "Chute 50: maior que isso"
    acertou: bool                 # True/False
    min_possivel: int               # menor valor que ainda pode ser o segredo
    max_possivel: int                 # maior valor que ainda pode ser o segredo
```

Pensa nisso como **um caderninho de anotações** que os dois jogadores vão
passando um pro outro a cada rodada. Cada um só escreve a parte que é dele:
o ADIVINHADOR escreve o campo `palpite`; o JUIZ escreve `historico`,
`acertou`, e os limites atualizados (`min_possivel`/`max_possivel`).

## 3. Um nó por vez

### O ADIVINHADOR (usa IA)

```python
def no_advinhador(estado: EstadoJogo) -> dict:
    ...
    return {"palpite": palpite, "tentativas": tentativas}
```

Em português: "me dê o caderninho, eu leio o histórico e o intervalo atual
(`min_possivel`/`max_possivel`), decido o melhor próximo chute, e devolvo
**só os dois campos que eu mudei**."

Repare que o prompt já recebe os limites do intervalo **como números
prontos** (`estado['min_possivel']`, `estado['max_possivel']`) -- calculados
pelo JUIZ em Python, não inferidos pelo LLM lendo texto. Isso é
proposital: pedir pro modelo "leia o histórico em texto e deduza o
intervalo" é pedir uma conta que ele pode errar; **dar o intervalo já
calculado é o mesmo princípio do Exemplo 1** (quem calcula com certeza é
código, o LLM decide só a parte que exige julgamento -- qual chute fazer).

### O JUIZ (Python puro, zero IA)

```python
def no_juiz(estado: EstadoJogo) -> dict:
    ...
    return {
        "historico": estado["historico"] + [dica],
        "acertou": acertou,
        "min_possivel": min_possivel,
        "max_possivel": max_possivel,
    }
```

Este nó **não chama a OpenAI**. É uma comparação de números (`if palpite <
segredo: ...`) igual qualquer `if` que você já escreveu. Isso mostra algo
importante: **nem todo nó de um grafo LangGraph precisa ser um agente de
IA** -- você pode misturar nós "burros" (só código determinístico) com nós
"inteligentes" (que chamam um LLM) no mesmo grafo.

## 4. O fiscal -- decide se o jogo continua

```python
def decidir_proximo_passo(estado: EstadoJogo) -> str:
    if estado["acertou"]:
        return "fim"
    if estado["tentativas"] >= MAX_TENTATIVAS:
        return "fim"
    return "chutar_de_novo"
```

Chamada **depois** do JUIZ, a cada rodada. Olha o caderninho e devolve uma
palavra: `"fim"` (acertou, ou estourou o limite de tentativas) ou
`"chutar_de_novo"`. Um `if` comum -- a parte "LangGraph" é que **o grafo**,
não você, decide o que fazer com essa palavra.

## 5. Desenhando o grafo

```python
grafo = StateGraph(EstadoJogo)                 # "as regras do jogo usam este caderninho"
grafo.add_node("advinhador", no_advinhador)      # "existe um jogador chamado advinhador"
grafo.add_node("juiz", no_juiz)                    # "existe um jogador chamado juiz"

grafo.set_entry_point("advinhador")                  # "o jogo sempre começa com um chute"
grafo.add_edge("advinhador", "juiz")                   # "depois de chutar, SEMPRE ouça a dica"
grafo.add_conditional_edges(
    "juiz",                                              # "depois da dica..."
    decidir_proximo_passo,                                 # "...pergunte pro fiscal o que fazer..."
    {"fim": END, "chutar_de_novo": "advinhador"},            # "...'fim' encerra; 'chutar_de_novo' volta pro advinhador"
)

app = grafo.compile()                                          # "regras prontas -- pode começar a partida"
```

Até aqui **nada foi executado** -- essas linhas só descrevem as regras do
jogo. Diferente do loop manual do exemplo 2, onde o `for` já ia rodando
enquanto você escrevia. Aqui você **declara tudo primeiro, e só depois
manda jogar**.

## 6. Jogando de verdade

```python
estado_inicial = {
    "segredo": segredo, "palpite": 0, "tentativas": 0,
    "historico": [], "acertou": False,
    "min_possivel": 1, "max_possivel": 100,
}
estado_final = app.invoke(estado_inicial)
```

`app.invoke(...)` é o "começar a partida com este caderninho em branco". A
partir daqui, o LangGraph:

1. manda o caderninho pro nó `advinhador`
2. pega o chute que ele devolveu, atualiza o caderninho
3. segue a aresta fixa pro `juiz`
4. pega a dica que ele devolveu, atualiza o caderninho
5. chama `decidir_proximo_passo(caderninho_atual)`
6. se a resposta foi `"chutar_de_novo"`, volta pro passo 1 -- **é este
   vaivém que faz o papel do loop manual do exemplo 2, sem nenhum `while`**
7. se a resposta foi `"fim"`, para e devolve o caderninho final

## 7. Seguindo uma partida real, passo a passo

Execução real (`python pipeline_langgraph.py`), número secreto = 90:

| Tentativa | Chute do ADIVINHADOR | Dica do JUIZ | Intervalo restante |
|---|---|---|---|
| 1 | 50 | maior que isso | 51–100 |
| 2 | 75 | maior que isso | 76–100 |
| 3 | 88 | maior que isso | 89–100 |
| 4 | 94 | menor que isso | 89–93 |
| 5 | 91 | menor que isso | 89–90 |
| 6 | 89 | maior que isso | 90–90 |
| 7 | 90 | **ACERTOU!** | — |

```
O agente ACERTOU o número 90 em 7 tentativa(s)!
```

Repare que o agente aproximou cada chute do **meio do intervalo restante**
(busca binária) -- 7 tentativas é essencialmente o ótimo teórico para uma
faixa de 100 números (log₂100 ≈ 6,6). Isso só funciona de forma confiável
porque o intervalo (`min_possivel`/`max_possivel`) é recalculado em Python
a cada rodada e entregue pronto pro modelo -- sem essa ajuda, testes
anteriores mostravam o agente às vezes "esquecendo" o intervalo certo e
demorando muito mais (ou estourando o limite de tentativas).

Ninguém escreveu "repita até acertar" num `for`. O "loop" nasce da aresta
condicional `juiz -> advinhador` sendo percorrida repetidas vezes pelo
`app.invoke()`.

## 8. Erros/confusões mais comuns de quem está começando

**"Por que os nós devolvem só parte do dicionário, e não o estado inteiro?"**
Porque o LangGraph mescla automaticamente o que o nó devolveu com o estado
que já existia. Você só precisa dizer o que mudou.

**"Onde está o `while` ou o `for`? Não vejo loop nenhum."**
Não tem mesmo. O loop é **implícito**: nasce de uma aresta condicional
poder apontar de volta para um nó já visitado (`juiz -> advinhador`). Quem
executa essa volta repetidamente é o `app.invoke()`, não uma estrutura de
repetição visível no seu código.

**"O JUIZ precisa ser um agente de IA também?"**
Não, e propositalmente não é. Sempre que uma decisão pode ser tomada com
certeza por código comum (aqui, comparar dois números), não vale a pena
gastar uma chamada de API nem arriscar um erro de raciocínio do modelo.

**"E se eu esquecer de atualizar `tentativas` dentro de `no_advinhador`?"**
`decidir_proximo_passo` nunca saberia que passou de `MAX_TENTATIVAS`, e o
grafo entraria num ciclo sem fim (só pararia ao acertar). Esse é um bug
real e comum em grafos com ciclo: **sempre garanta que existe um campo no
estado que eventualmente força a condição de parada**.

## 9. Bônus: visualizar o grafo que você acabou de entender

O script termina imprimindo `app.get_graph().draw_mermaid()` -- um texto no
formato Mermaid. Cole em https://mermaid.live e você verá desenhado
exatamente o diagrama da Seção 1 deste documento, só que gerado a partir
do grafo real, não à mão.

## 10. Exemplo 2 (loop manual) vs. Exemplo 3 (LangGraph): quando usar qual

| | Loop manual (exemplo 2) | LangGraph (exemplo 3) |
|---|---|---|
| Bom para | 2 participantes, regra de parada simples | Ciclos com estado que muda a cada volta, 3+ participantes |
| Onde mora a lógica de fluxo | Espalhada em `if`/`for` no código | Declarada explicitamente como grafo |
| Visualizável sem ler o código | Não | Sim (`draw_mermaid()`) |
| Mistura fácil de nós "com IA" e "sem IA" | Dá pra fazer, mas não é natural | Natural -- cada nó é só uma função |
| Curva de aprendizado | Nenhuma (é só Python) | Precisa aprender os conceitos de `StateGraph` |

Não existe "melhor" absoluto -- para 2 agentes com uma regra, o loop manual
do exemplo 2 é mais simples e igualmente correto. O LangGraph compensa
quando a complexidade do fluxo (ou a mistura de nós com e sem IA) cresce.
