"""
Exemplo 3: LangGraph -- jogo de adivinhação de número com loop condicional.

Cenário: o Python "pensa" num número secreto entre 1 e 100. Um agente de IA
(ADIVINHADOR) tenta chutar o número; um nó de código Python puro (JUIZ)
compara o chute com o segredo e responde "maior", "menor" ou "acertou". O
fluxo repete até o agente acertar ou esgotar um limite de tentativas.

Por que este exemplo (e não uma aprovação editorial subjetiva, como na
versão anterior): o espaço de busca é finito e as dicas são exatas, então
um raciocínio de busca binária converge em poucas tentativas -- dá pra ver
o ciclo do grafo terminando em SUCESSO na maioria das execuções, em vez de
sempre esbarrar no limite de tentativas.

Conceitos que este exemplo reforça:
  - nem todo nó do grafo precisa chamar um LLM -- o JUIZ é Python puro,
    determinístico, sem nenhuma chamada de API (o mesmo princípio do
    Exemplo 1: quem decide/calcula de verdade é código, não o modelo)
  - o ADIVINHADOR usa o HISTÓRICO completo de chutes e dicas para raciocinar
    -- isso é passado no prompt a cada rodada, então o agente "lembra" do
    jogo até aqui, mesmo sem ter memória própria entre chamadas
"""

import os
import random
import re
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MAX_TENTATIVAS = 10
FAIXA_MIN = 1
FAIXA_MAX = 100

llm = ChatOpenAI(model=MODEL, temperature=0.3)


class EstadoJogo(TypedDict):
    segredo: int
    palpite: int
    tentativas: int
    historico: list
    acertou: bool
    min_possivel: int
    max_possivel: int


def no_advinhador(estado: EstadoJogo) -> dict:
    """Nó com LLM. Repare que o INTERVALO (min_possivel/max_possivel) já vem
    calculado pelo nó juiz, em Python puro -- o agente não precisa (e não
    deveria) inferir os limites lendo o histórico em texto livre. É o mesmo
    princípio do Exemplo 1: o que pode ser calculado com certeza, calculamos
    em código; o LLM decide só a parte que exige julgamento (qual chute
    fazer dentro do intervalo)."""
    historico_texto = "\n".join(estado["historico"]) or "(nenhum chute ainda)"
    instrucao = (
        f"Estamos jogando 'adivinhe o número'. O número secreto está "
        f"comprovadamente entre {estado['min_possivel']} e {estado['max_possivel']} "
        f"(inclusive). Histórico completo de chutes e dicas:\n{historico_texto}\n\n"
        "Faça o melhor próximo chute: idealmente o ponto médio do intervalo "
        "atual, para eliminar metade das possibilidades a cada tentativa. "
        "Responda APENAS com o número, sem mais nenhum texto."
    )
    resposta = llm.invoke(
        [
            SystemMessage(content="Você é ótimo em jogos de adivinhação com raciocínio lógico."),
            HumanMessage(content=instrucao),
        ]
    )
    match = re.search(r"-?\d+", resposta.content)
    palpite = int(match.group()) if match else random.randint(FAIXA_MIN, FAIXA_MAX)
    tentativas = estado["tentativas"] + 1
    print(f"[ADIVINHADOR] (tentativa {tentativas}): chuto {palpite}")
    return {"palpite": palpite, "tentativas": tentativas}


def no_juiz(estado: EstadoJogo) -> dict:
    """Nó SEM LLM -- só Python puro. Compara o chute com o segredo e
    ATUALIZA O INTERVALO de forma determinística (sem depender de nenhuma
    interpretação de texto). Essa é a fonte de verdade do jogo."""
    palpite = estado["palpite"]
    segredo = estado["segredo"]
    min_possivel = estado["min_possivel"]
    max_possivel = estado["max_possivel"]

    if palpite == segredo:
        dica = f"Chute {palpite}: ACERTOU!"
        acertou = True
    elif palpite < segredo:
        dica = f"Chute {palpite}: o número secreto é MAIOR que isso"
        min_possivel = max(min_possivel, palpite + 1)
        acertou = False
    else:
        dica = f"Chute {palpite}: o número secreto é MENOR que isso"
        max_possivel = min(max_possivel, palpite - 1)
        acertou = False

    print(f"[JUIZ]: {dica} (intervalo restante: {min_possivel}-{max_possivel})")
    return {
        "historico": estado["historico"] + [dica],
        "acertou": acertou,
        "min_possivel": min_possivel,
        "max_possivel": max_possivel,
    }


def decidir_proximo_passo(estado: EstadoJogo) -> str:
    """A peça central do LangGraph: olha o estado ATUAL e devolve o nome
    do próximo nó. O grafo consulta esta função depois de cada passagem
    pelo nó 'juiz' para saber se encerra ou manda chutar de novo."""
    if estado["acertou"]:
        return "fim"
    if estado["tentativas"] >= MAX_TENTATIVAS:
        return "fim"
    return "chutar_de_novo"


# --- Montagem do grafo -----------------------------------------------------
grafo = StateGraph(EstadoJogo)
grafo.add_node("advinhador", no_advinhador)
grafo.add_node("juiz", no_juiz)

grafo.set_entry_point("advinhador")
grafo.add_edge("advinhador", "juiz")  # aresta fixa: depois do chute, sempre vai pro juiz
grafo.add_conditional_edges(
    "juiz",
    decidir_proximo_passo,
    {"fim": END, "chutar_de_novo": "advinhador"},  # aresta condicional: depende do estado
)

app = grafo.compile()
# ----------------------------------------------------------------------------


def main():
    segredo = random.randint(FAIXA_MIN, FAIXA_MAX)
    print("=== Jogo de adivinhação com loop condicional (LangGraph) ===")
    print(f"(o número secreto é {segredo} -- só o JUIZ sabe disso, o agente não vê)\n")

    estado_inicial: EstadoJogo = {
        "segredo": segredo,
        "palpite": 0,
        "tentativas": 0,
        "historico": [],
        "acertou": False,
        "min_possivel": FAIXA_MIN,
        "max_possivel": FAIXA_MAX,
    }

    estado_final = app.invoke(estado_inicial)

    print("\n" + "=" * 60)
    if estado_final["acertou"]:
        print(f"O agente ACERTOU o número {segredo} em {estado_final['tentativas']} tentativa(s)!")
    else:
        print(f"O agente NÃO acertou em {MAX_TENTATIVAS} tentativas. O número era {segredo}.")

    print("\n--- estrutura do grafo (formato Mermaid, cole em https://mermaid.live) ---")
    print(app.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
