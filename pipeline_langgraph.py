"""
Exemplo 3: pipeline de agentes com LOOP CONDICIONAL, usando LangGraph.

Diferença para o exemplo 2 (multiagentes_langchain.py):
  - Lá, NÓS escrevemos manualmente o loop (`for _ in range(MAX_RODADAS): ...`)
    e a condição de parada (`negociacao_confirmada`), controlando tudo "na
    unha" em Python puro.
  - Aqui, eu DECLARO um grafo: quais "nós" existem (funções), como o estado
    passa de um para o outro, e uma função que decide o PRÓXIMO nó com base
    no estado atual. Quem executa o loop, decide quando parar e navega entre
    os nós é o LangGraph -- não um `for`/`while` escrito por nós.

Isso importa quando o fluxo cresce: com 2 agentes e uma regra simples, o
loop manual é suficiente (exemplo 2). Com ciclos de revisão, ramificações,
ou 3+ participantes, um grafo declarado fica mais fácil de entender e de
mudar do que um emaranhado de ifs.

Cenário: um ESCRITOR gera um texto publicitário curto; um REVISOR avalia e
aprova ou pede reescrita com uma crítica específica. Se reprovado, o texto
volta para o ESCRITOR (ciclo no grafo) até ser aprovado ou até bater um
limite de tentativas.
"""

import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MAX_TENTATIVAS = 3

llm = ChatOpenAI(model=MODEL, temperature=0.7)


class EstadoPipeline(TypedDict):
    """O estado compartilhado que viaja entre os nós do grafo.
    Cada nó recebe esse dicionário e devolve só os campos que mudou --
    o LangGraph cuida de mesclar as atualizações."""

    tema: str
    rascunho: str
    feedback: str
    aprovado: bool
    tentativas: int


def no_escritor(estado: EstadoPipeline) -> dict:
    instrucao = (
        f"Escreva um parágrafo curto (3-4 frases) de texto publicitário "
        f"para: {estado['tema']}."
    )
    if estado.get("feedback"):
        instrucao += (
            f" A versão anterior foi reprovada pelo revisor com esta crítica: "
            f"\"{estado['feedback']}\". Reescreva incorporando a crítica."
        )

    resposta = llm.invoke(
        [
            SystemMessage(content="Você é um redator publicitário conciso e criativo."),
            HumanMessage(content=instrucao),
        ]
    )
    tentativas = estado.get("tentativas", 0) + 1
    print(f"\n[ESCRITOR] (tentativa {tentativas}): {resposta.content}")
    return {"rascunho": resposta.content, "tentativas": tentativas}


def no_revisor(estado: EstadoPipeline) -> dict:
    instrucao = (
        "Avalie o texto publicitário abaixo com critérios rígidos. Só "
        "aprove se ele tiver TODOS os itens: (1) uma chamada para ação "
        "clara no final, (2) um número ou dado concreto (ex: quantidade, "
        "tempo, percentual), (3) nenhum clichê batido como 'transforme seu "
        "dia a dia' ou 'leve para onde quiser'. Se cumprir tudo, responda "
        "começando com a palavra 'APROVADO'. Caso contrário, responda "
        "começando com 'REJEITADO' seguido de uma crítica curta e "
        f"específica do que falta.\n\nTexto: {estado['rascunho']}"
    )
    resposta = llm.invoke(
        [
            SystemMessage(content="Você é um revisor editorial rigoroso, mas justo."),
            HumanMessage(content=instrucao),
        ]
    )
    texto = resposta.content
    aprovado = texto.strip().upper().startswith("APROVADO")
    print(f"[REVISOR]: {texto}")
    return {"aprovado": aprovado, "feedback": texto}


def decidir_proximo_passo(estado: EstadoPipeline) -> str:
    """Esta é a peça central do LangGraph: uma função que olha o estado
    ATUAL e devolve o nome do próximo nó. É isso que substitui o loop
    manual -- o grafo consulta essa função depois de cada passagem pelo
    nó 'revisor' para saber para onde ir."""
    if estado["aprovado"]:
        return "fim"
    if estado["tentativas"] >= MAX_TENTATIVAS:
        return "fim"
    return "reescrever"


# --- Montagem do grafo -----------------------------------------------------
grafo = StateGraph(EstadoPipeline)
grafo.add_node("escritor", no_escritor)
grafo.add_node("revisor", no_revisor)

grafo.set_entry_point("escritor")
grafo.add_edge("escritor", "revisor")  # aresta fixa: depois do escritor, sempre vai pro revisor
grafo.add_conditional_edges(
    "revisor",
    decidir_proximo_passo,
    {"fim": END, "reescrever": "escritor"},  # aresta condicional: depende do estado
)

app = grafo.compile()
# ----------------------------------------------------------------------------


def main():
    tema = "uma garrafa térmica reutilizável e sustentável para uso diário"
    print(f"=== Pipeline Escritor + Revisor com loop condicional (LangGraph) ===")
    print(f"Tema: {tema}")

    estado_inicial: EstadoPipeline = {
        "tema": tema,
        "rascunho": "",
        "feedback": "",
        "aprovado": False,
        "tentativas": 0,
    }

    estado_final = app.invoke(estado_inicial)

    print("\n" + "=" * 60)
    if estado_final["aprovado"]:
        print(f"APROVADO após {estado_final['tentativas']} tentativa(s):\n")
    else:
        print(
            f"NÃO aprovado após {estado_final['tentativas']} tentativas "
            f"(limite de {MAX_TENTATIVAS} atingido). Última versão:\n"
        )
    print(estado_final["rascunho"])

    print("\n--- estrutura do grafo (formato Mermaid, cole em https://mermaid.live) ---")
    print(app.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
