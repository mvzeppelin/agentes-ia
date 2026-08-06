# LangGraph — Exemplo 3

> Pré-requisito: leia primeiro o [README.md](README.md) principal (conceitos,
> teoria, setup do ambiente) e o [README-multiagentes-langchain.md](README-multiagentes-langchain.md)
> (Exemplo 2), já que este documento parte da comparação com o loop manual
> de lá.

No exemplo 2, o loop entre os agentes foi **escrito na mão**
(`for _ in range(MAX_RODADAS): ...` + uma função checando se fechou
negócio). Funciona bem para 2 participantes com uma regra simples. O
LangGraph existe para quando isso cresce: em vez de escrever o loop, você
**declara um grafo** -- quais nós existem, como o estado passa entre eles, e
uma função que decide o próximo passo -- e o LangGraph executa a navegação
por você.

## O cenário: Escritor + Revisor

Arquivo: [pipeline_langgraph.py](pipeline_langgraph.py)

- **Nó ESCRITOR**: escreve um texto publicitário curto para um produto; se
  já recebeu uma crítica do revisor antes, reescreve incorporando o feedback.
- **Nó REVISOR**: avalia o texto com critérios rígidos (chamada para ação
  clara, um dado concreto, sem clichês) e aprova ou rejeita com uma crítica
  específica.
- Se rejeitado, o fluxo **volta para o ESCRITOR** (isso é um ciclo dentro do
  grafo) até ser aprovado ou até bater `MAX_TENTATIVAS = 3`.

## As peças novas que o LangGraph introduz

| Conceito | O que é | Onde no código |
|---|---|---|
| **Estado tipado** (`EstadoPipeline`, um `TypedDict`) | Um "pacote" de dados que viaja entre os nós -- cada nó só devolve os campos que mudou, o LangGraph mescla o resto | topo do arquivo |
| **Nó** (`add_node`) | Uma função Python normal que recebe o estado e devolve atualizações | `no_escritor`, `no_revisor` |
| **Aresta fixa** (`add_edge`) | "depois de X, sempre vá para Y" | `escritor -> revisor` |
| **Aresta condicional** (`add_conditional_edges`) | Uma função que olha o estado e decide o próximo nó -- é isso que substitui o `if`/`while` manual | `decidir_proximo_passo` |
| **Ciclo** | Nada impede uma aresta condicional apontar de volta para um nó já visitado -- é assim que o "reescrever" acontece | `revisor -> escritor` |

## Como rodar

```bash
# com o venv do README principal já ativado e o .env já configurado
python pipeline_langgraph.py
```

## Resultado real de uma execução (revisor com critérios rígidos)

```
[ESCRITOR] (tentativa 1): Descubra a garrafa térmica reutilizável que transforma sua rotina! ...
[REVISOR]: REJEITADO. O texto contém o clichê "transforma sua rotina" e não apresenta
           um número ou dado concreto...

[ESCRITOR] (tentativa 2): ...mantém suas bebidas quentes por até 12 horas e frias por 24...
[REVISOR]: REJEITADO. O texto não possui uma chamada para ação clara no final...

[ESCRITOR] (tentativa 3): Transforme seu dia a dia com a garrafa térmica...
[REVISOR]: REJEITADO. O texto contém um clichê ("transforme seu dia a dia")...

NÃO aprovado após 3 tentativas (limite de 3 atingido). Última versão: [...]
```

O ciclo `escritor -> revisor -> escritor -> revisor...` rodou de verdade três
vezes até a trava de segurança (`MAX_TENTATIVAS`) encerrar o grafo -- sem
nenhum `while` escrito à mão. Isso é literalmente o `decidir_proximo_passo()`
sendo consultado depois de cada passagem pelo nó `revisor`.

## Bônus: visualizar o grafo

O script termina imprimindo `app.get_graph().draw_mermaid()` -- um texto no
formato Mermaid que você pode colar em https://mermaid.live para ver o
diagrama do fluxo (nós, setas fixas, setas condicionais). Isso só é possível
porque o grafo foi **declarado como dado estruturado**, não escondido dentro
da lógica de um loop -- outra vantagem prática do LangGraph.

## Exemplo 2 (loop manual) vs. Exemplo 3 (LangGraph): quando usar qual

| | Loop manual (exemplo 2) | LangGraph (exemplo 3) |
|---|---|---|
| Bom para | 2 participantes, regra de parada simples | Ciclos de revisão, ramificações, 3+ participantes |
| Onde mora a lógica de fluxo | Espalhada em `if`/`for` no código | Declarada explicitamente como grafo |
| Visualizável sem ler o código | Não | Sim (`draw_mermaid()`) |
| Curva de aprendizado | Nenhuma (é só Python) | Precisa aprender os conceitos de `StateGraph` |

Não existe "melhor" absoluto -- para 2 agentes com uma regra, o loop manual
do exemplo 2 é mais simples e igualmente correto. O LangGraph compensa
quando a complexidade do fluxo cresce.
