# LangGraph — Exemplo 3 (versão bem devagar)

> Pré-requisito: leia primeiro o [README.md](README.md) principal (conceitos,
> teoria, setup do ambiente) e o [README-multiagentes-langchain.md](README-multiagentes-langchain.md)
> (Exemplo 2).

Este documento existe porque LangGraph confunde muita gente na primeira
vez -- e com razão: ele introduz um jeito de pensar (grafos, nós, estado)
que não existe no exemplo 1 nem no exemplo 2. Então aqui a gente vai
**devagar, com analogia, peça por peça, e só depois o código todo junto**.

## 1. Esquece o código por um momento: pensa numa linha de produção

Imagine uma fábrica com duas estações de trabalho lado a lado:

```
   ESTAÇÃO 1            ESTAÇÃO 2
  "ESCRITOR"    ───▶    "REVISOR"
```

Uma peça (uma prancheta com um texto escrito) entra na Estação 1, o
funcionário escreve um rascunho, e a prancheta segue pra Estação 2. Lá, o
revisor lê e decide: **aprova** (a prancheta sai da fábrica, pronta) ou
**reprova** (a prancheta **volta pra Estação 1** com um bilhete de crítica
grudado, pra ser reescrita).

```
   ESTAÇÃO 1            ESTAÇÃO 2
  "ESCRITOR"    ───▶    "REVISOR"
       ▲                    │
       └──── reprovado ─────┘
                (volta com crítica)
```

Isso, sozinho, **já é o exemplo inteiro**. Tudo que o LangGraph faz é dar
nomes técnicos pras peças desse desenho:

| Na fábrica | No LangGraph | No nosso código |
|---|---|---|
| Uma estação de trabalho | um **nó** (`node`) | a função `no_escritor` ou `no_revisor` |
| A esteira que sempre vai de A pra B | uma **aresta fixa** (`edge`) | `escritor -> revisor` |
| O fiscal que decide "aprovado, sai" ou "reprovado, volta" | uma **aresta condicional** | a função `decidir_proximo_passo` |
| A prancheta que anda entre as estações, sempre atualizada | o **estado** (`state`) | o dicionário `EstadoPipeline` |
| O desenho de todas as estações e setas, antes de ligar a fábrica | o **grafo** (`StateGraph`) | a variável `grafo` |
| Ligar a fábrica e começar a produzir | **compilar e rodar** | `grafo.compile()` e depois `app.invoke(...)` |

Se você entendeu o desenho da fábrica acima, você já entendeu o LangGraph.
O resto deste documento é só mostrar como esse desenho vira código Python.

## 2. A "prancheta" (o estado) -- a peça mais importante de entender

Antes de ver os nós, precisa entender o que anda entre eles. No nosso
código, é isto:

```python
class EstadoPipeline(TypedDict):
    tema: str        # o assunto do texto (não muda durante a execução)
    rascunho: str     # o texto que o escritor produziu
    feedback: str      # a crítica que o revisor deixou (vazio no início)
    aprovado: bool      # True/False -- o revisor decidiu isso
    tentativas: int      # quantas vezes o escritor já tentou
```

Pensa nisso como **uma ficha de papel com 5 campos em branco**, presa numa
prancheta. Essa mesma prancheta física passa de estação em estação. Cada
funcionário (nó) só preenche os campos que são da responsabilidade dele, e
devolve a prancheta.

`TypedDict` é só uma forma do Python dizer "essa ficha tem exatamente esses
5 campos, com esses tipos" -- não é nada mágico do LangGraph, é um recurso
comum do Python para documentar a forma de um dicionário.

## 3. Um nó por vez -- o que cada funcionário faz com a prancheta

### O ESCRITOR

```python
def no_escritor(estado: EstadoPipeline) -> dict:
    ...
    return {"rascunho": resposta.content, "tentativas": tentativas}
```

Em português: "me dê a prancheta (`estado`), eu leio o campo `tema` (e o
campo `feedback`, se já tiver uma crítica anotada), escrevo um texto novo,
e devolvo **só os dois campos que eu mudei**: `rascunho` e `tentativas`."

Note que ele **não devolve a prancheta inteira** -- só as mudanças. Quem
gruda essas mudanças de volta na prancheta completa é o LangGraph, por
trás dos panos. Isso poupa você de reescrever os outros 3 campos toda vez.

### O REVISOR

```python
def no_revisor(estado: EstadoPipeline) -> dict:
    ...
    return {"aprovado": aprovado, "feedback": texto}
```

Mesma lógica: "me dê a prancheta, eu leio o campo `rascunho`, decido se
aprovo, e devolvo as mudanças nos campos `aprovado` e `feedback`."

Nenhum dos dois nós sabe nada sobre "grafo" ou "próximo passo" -- **são
só funções Python normais que recebem um dicionário e devolvem outro,
igual qualquer função que você já escreveu**. A mágica do LangGraph não
está aqui.

## 4. O fiscal -- a função que decide o próximo passo

```python
def decidir_proximo_passo(estado: EstadoPipeline) -> str:
    if estado["aprovado"]:
        return "fim"
    if estado["tentativas"] >= MAX_TENTATIVAS:
        return "fim"
    return "reescrever"
```

Essa função é chamada **depois** que o revisor termina. Ela olha a
prancheta atualizada e devolve uma palavra: `"fim"` ou `"reescrever"`.
É só isso -- um `if` comum, devolvendo texto. A parte "LangGraph" é o que
vem a seguir: **quem decide o que fazer com essa palavra não é você, é o
grafo**.

## 5. Desenhando o grafo (isso é novo, preste atenção)

```python
grafo = StateGraph(EstadoPipeline)          # "vou desenhar uma fábrica cuja prancheta tem este formato"
grafo.add_node("escritor", no_escritor)      # "existe uma estação chamada escritor, que roda esta função"
grafo.add_node("revisor", no_revisor)         # "existe uma estação chamada revisor, que roda esta função"

grafo.set_entry_point("escritor")              # "a prancheta sempre entra pela estação escritor"
grafo.add_edge("escritor", "revisor")           # "depois do escritor, SEMPRE vai pro revisor"
grafo.add_conditional_edges(
    "revisor",                                   # "depois do revisor..."
    decidir_proximo_passo,                        # "...pergunte pro fiscal o que fazer..."
    {"fim": END, "reescrever": "escritor"},         # "...'fim' quer dizer sair da fábrica; 'reescrever' quer dizer voltar pro escritor"
)

app = grafo.compile()                                # "pronto o desenho -- agora liga a fábrica"
```

Repare que até aqui **nada foi executado**. Essas linhas só descrevem o
desenho da fábrica (que estações existem, e como a prancheta se move entre
elas). É diferente do loop manual do exemplo 2, onde o `for` já ia
executando passo a passo enquanto você escrevia o código. Aqui você
**declara tudo primeiro, e só depois manda rodar**.

## 6. Rodando de verdade

```python
estado_inicial = {
    "tema": "uma garrafa térmica reutilizável e sustentável para uso diário",
    "rascunho": "", "feedback": "", "aprovado": False, "tentativas": 0,
}
estado_final = app.invoke(estado_inicial)
```

`app.invoke(...)` é o "aperta o botão de ligar a fábrica com esta prancheta
em branco". A partir daqui, o LangGraph:

1. manda a prancheta pro nó `escritor`
2. pega o que ele devolveu, atualiza a prancheta
3. segue a aresta fixa pro `revisor`
4. pega o que ele devolveu, atualiza a prancheta
5. chama `decidir_proximo_passo(prancheta_atual)`
6. se a resposta foi `"reescrever"`, volta pro passo 1 -- **é este vaivém
   que faz o papel do loop manual do exemplo 2, sem você escrever nenhum
   `while`**
7. se a resposta foi `"fim"`, para e devolve a prancheta final

## 7. Seguindo uma execução real, passo a passo

Isto é uma execução de verdade que eu rodei (`python pipeline_langgraph.py`),
com o revisor configurado para ser bem exigente. Veja como o "estado"
(a prancheta) muda a cada passagem:

| Passo | Nó que rodou | O que ele fez | Estado depois |
|---|---|---|---|
| 1 | `escritor` | Escreveu a 1ª versão | `tentativas=1`, `rascunho="Descubra a garrafa térmica que transforma sua rotina!..."` |
| 2 | `revisor` | Achou clichê e falta de dado concreto | `aprovado=False`, `feedback="REJEITADO. O texto contém o clichê..."` |
| 3 | fiscal (`decidir_proximo_passo`) | `aprovado` é False, `tentativas` (1) < 3 | devolveu `"reescrever"` → volta pro escritor |
| 4 | `escritor` | Reescreveu usando o `feedback` do passo 2 | `tentativas=2`, `rascunho="...mantém suas bebidas quentes por até 12 horas..."` |
| 5 | `revisor` | Achou a chamada para ação fraca | `aprovado=False`, `feedback="REJEITADO. O texto não possui uma chamada..."` |
| 6 | fiscal | `tentativas` (2) < 3 | `"reescrever"` → volta pro escritor de novo |
| 7 | `escritor` | Reescreveu de novo | `tentativas=3`, `rascunho="Transforme seu dia a dia com a garrafa térmica..."` |
| 8 | `revisor` | Achou clichê de novo | `aprovado=False`, `feedback="REJEITADO..."` |
| 9 | fiscal | `tentativas` (3) >= `MAX_TENTATIVAS` (3) | devolveu `"fim"` → fábrica encerra |

Resultado impresso no terminal:

```
NÃO aprovado após 3 tentativas (limite de 3 atingido). Última versão:

Transforme seu dia a dia com a garrafa térmica reutilizável e sustentável! ...
```

Ninguém escreveu "repita até 3 vezes" num `for`. O que aconteceu foi: a
cada vez que o fiscal (`decidir_proximo_passo`) foi consultado, ele olhou
o campo `tentativas` da prancheta e decidiu sozinho se valia a pena
continuar. O "loop" é uma consequência da aresta condicional apontar de
volta pro `escritor`, não uma estrutura de repetição escrita por você.

## 8. Erros/confusões mais comuns de quem está começando

**"Por que os nós devolvem só parte do dicionário, e não o estado inteiro?"**
Porque o LangGraph mescla automaticamente o que o nó devolveu com o estado
que já existia. Você só precisa dizer o que mudou -- como um funcionário
que só preenche os campos que são da tarefa dele, sem apagar o que os
outros já escreveram.

**"Onde está o `while` ou o `for`? Não vejo loop nenhum."**
Não tem mesmo, e é essa a diferença central pro exemplo 2. O loop é
**implícito**: nasce do fato de uma aresta condicional poder apontar de
volta para um nó já visitado (`revisor -> escritor`). Quem executa essa
volta repetidamente é o `app.invoke()`, não uma estrutura de repetição
visível no seu código.

**"`decidir_proximo_passo` roda toda vez, ou só uma vez?"**
Roda **toda vez** que o fluxo passa pelo nó `revisor` -- nesta execução,
rodou 3 vezes (uma por tentativa), cada vez com o estado atualizado daquele
momento.

**"E se eu esquecer de atualizar `tentativas` dentro de `no_escritor`?"**
`decidir_proximo_passo` nunca saberia que passou de `MAX_TENTATIVAS`, e o
grafo entraria num ciclo sem fim (só pararia quando `aprovado=True`). Esse
é um bug real e comum em grafos com ciclo: **sempre garanta que existe um
campo no estado que eventualmente força a condição de parada** -- é
justamente o papel de `tentativas` aqui.

## 9. Bônus: visualizar o grafo que você acabou de entender

O script termina imprimindo `app.get_graph().draw_mermaid()` -- um texto no
formato Mermaid. Cole em https://mermaid.live e você verá desenhado
exatamente o diagrama da Seção 1 deste documento, só que gerado a partir
do grafo real, não à mão.

## 10. Exemplo 2 (loop manual) vs. Exemplo 3 (LangGraph): quando usar qual

| | Loop manual (exemplo 2) | LangGraph (exemplo 3) |
|---|---|---|
| Bom para | 2 participantes, regra de parada simples | Ciclos de revisão, ramificações, 3+ participantes |
| Onde mora a lógica de fluxo | Espalhada em `if`/`for` no código | Declarada explicitamente como grafo |
| Visualizável sem ler o código | Não | Sim (`draw_mermaid()`) |
| Curva de aprendizado | Nenhuma (é só Python) | Precisa aprender os conceitos de `StateGraph` |

Não existe "melhor" absoluto -- para 2 agentes com uma regra, o loop manual
do exemplo 2 é mais simples e igualmente correto. O LangGraph compensa
quando a complexidade do fluxo cresce.
