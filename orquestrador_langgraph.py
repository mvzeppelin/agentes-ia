"""
Exemplo 4: orquestrador + subagentes especialistas, com CICLO (LangGraph).

Diferença para o exemplo 3 (pipeline_langgraph.py): lá, a aresta condicional
decidia entre só DUAS opções fixas e óbvias ("acertou"/"chutar de novo"),
calculadas por comparação de números. Aqui, quem decide o próximo nó é o
PRÓPRIO MODELO, interpretando uma mensagem em linguagem natural -- é o
padrão "supervisor"/"roteador" de multiagentes: um ORQUESTRADOR que lê o
pedido do cliente e decide para qual SUBAGENTE especialista encaminhar.

E diferente da primeira versão deste exemplo (onde cada subagente ia direto
pro END), aqui o subagente pode DEVOLVER O CONTROLE ao orquestrador: se ele
perceber que parte do pedido original não é da sua alçada, ele resolve a
parte que É dele e sinaliza o que falta -- o orquestrador então roteia essa
parte pro OUTRO especialista. É o mesmo princípio de ciclo do Exemplo 3
(`juiz -> advinhador -> juiz -> ...`), só que agora o ciclo é
`orquestrador -> especialista -> orquestrador -> outro especialista -> fim`.

Cenário: central de atendimento de uma operadora.
  - ORQUESTRADOR: não resolve nada sozinho -- só classifica a intenção do
    cliente (ou do que sobrou do pedido) e roteia para o especialista certo.
  - Subagente FATURAMENTO: consulta faturas em aberto (dado fictício, mas
    lido de um "banco de dados" Python determinístico, não inventado pelo LLM).
  - Subagente SUPORTE TÉCNICO: consulta status de serviço por região e abre
    chamados, também com dados determinísticos.
"""

import os
import re
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MAX_HOPS = 2  # só existem 2 especialistas nesta demo -- trava de segurança contra ping-pong

RESET = "\033[0m"
CORES = {
    "orquestrador": "\033[93m",  # amarelo
    "faturamento": "\033[94m",   # azul
    "suporte": "\033[92m",       # verde
}

llm_classificador = ChatOpenAI(model=MODEL, temperature=0)  # classificação: sem criatividade
llm_atendente = ChatOpenAI(model=MODEL, temperature=0.4)


# --------------------------------------------------------------------------
# "Banco de dados" fictício -- Python puro, determinístico. Os subagentes
# NUNCA inventam valor de fatura ou status de serviço: eles leem daqui.
# --------------------------------------------------------------------------
FATURAS = {
    "123": {"valor": 249.90, "vencimento": "10/09/2026", "situacao": "em aberto"},
    "456": {"valor": 0.0, "vencimento": "-", "situacao": "quitada"},
}

STATUS_SERVICO = {
    "sudeste": "operacional",
    "sul": "instabilidade -- equipe já notificada, previsão de normalização em 2h",
    "nordeste": "operacional",
}

MARCADOR_ENCAMINHAR = re.compile(r"\[ENCAMINHAR:\s*(.*?)\]", re.IGNORECASE | re.DOTALL)
MARCADOR_FIM = re.compile(r"\[FIM\]", re.IGNORECASE)


def consultar_fatura(cliente_id: str) -> dict:
    return FATURAS.get(cliente_id)


def verificar_status_servico(regiao: str) -> str:
    return STATUS_SERVICO.get(regiao.lower())


def abrir_chamado(cliente_id: str) -> str:
    """Gera um número de protocolo determinístico (mesmo cliente = mesmo
    protocolo nesta demo), só pra não depender de random em exemplo didático."""
    return f"PROT-{abs(hash(cliente_id)) % 100000:05d}"


def extrair_marcador(texto: str):
    """Separa a resposta visível ao cliente do marcador de controle que o
    subagente anexou no fim ([FIM] ou [ENCAMINHAR: ...]). Igual ao princípio
    de extrair_valor() no exemplo 2: quem decide com certeza o que aconteceu
    é código Python fazendo parsing, não confiamos em interpretar "no
    sentimento" da resposta do modelo."""
    match_encaminhar = MARCADOR_ENCAMINHAR.search(texto)
    if match_encaminhar:
        visivel = texto[: match_encaminhar.start()].strip()
        return visivel, match_encaminhar.group(1).strip()

    visivel = MARCADOR_FIM.sub("", texto).strip()
    return visivel, None


# --------------------------------------------------------------------------
# Estado compartilhado entre orquestrador e subagentes
# --------------------------------------------------------------------------
class EstadoAtendimento(TypedDict):
    mensagem_original: str   # pedido completo do cliente -- nunca muda
    texto_a_rotear: str      # o que falta resolver AGORA (muda a cada volta ao orquestrador)
    rota: str
    rotas_visitadas: list
    respostas: list          # todas as respostas dadas ao cliente, em ordem
    resolvido: bool
    hops: int


def no_orquestrador(estado: EstadoAtendimento) -> dict:
    """Único job deste nó: LER o que falta resolver e decidir para qual
    especialista mandar. NÃO responde ao cliente, não consulta nada -- só
    classifica. Na primeira passada, classifica o pedido inteiro; se um
    subagente devolveu o controle, classifica só o TRECHO que sobrou."""
    instrucao = (
        "Classifique o texto abaixo, de um cliente de uma operadora, em UMA "
        "destas duas categorias:\n"
        "FATURAMENTO -- dúvidas sobre cobrança, fatura, boleto, valor pago, vencimento.\n"
        "SUPORTE -- problemas técnicos, serviço fora do ar, lentidão, instabilidade.\n\n"
        f'Texto: "{estado["texto_a_rotear"]}"\n\n'
        "Responda APENAS com a palavra FATURAMENTO ou SUPORTE, nada mais."
    )
    resposta = llm_classificador.invoke([HumanMessage(content=instrucao)])
    rota = "faturamento" if "FATURAMENTO" in resposta.content.upper() else "suporte"

    # trava determinística: com só 2 especialistas, se o classificador
    # devolver uma rota já visitada, força a outra -- evita ping-pong e não
    # depende do LLM "lembrar" sozinho o que já foi encaminhado
    if rota in estado["rotas_visitadas"]:
        rota_original = rota
        rota = "suporte" if rota == "faturamento" else "faturamento"
        print(
            f"{CORES['orquestrador']}[ORQUESTRADOR]: {rota_original.upper()} já foi acionado neste "
            f"atendimento, forçando => {rota.upper()}{RESET}"
        )
    else:
        print(f"{CORES['orquestrador']}[ORQUESTRADOR]: roteando para => {rota.upper()}{RESET}")

    return {"rota": rota}


def no_faturamento(estado: EstadoAtendimento) -> dict:
    """Subagente especialista em faturamento. Extrai um ID de cliente da
    mensagem ORIGINAL (regex, Python puro) e consulta FATURAS -- o LLM só
    REDIGE a resposta a partir de um dado já resolvido, nunca inventa valor.
    Também decide (via marcador) se sobrou algo fora do seu escopo."""
    mensagem_original = estado["mensagem_original"]
    match = re.search(r"\b\d{3,}\b", mensagem_original)
    cliente_id = match.group() if match else None
    fatura = consultar_fatura(cliente_id) if cliente_id else None

    if cliente_id is None:
        contexto = "O cliente não informou o número da conta/cliente na mensagem."
    elif fatura is None:
        contexto = f"Não existe cadastro para o cliente {cliente_id} (id inválido)."
    else:
        contexto = (
            f"Dados reais da fatura do cliente {cliente_id}: valor R$ {fatura['valor']:.2f}, "
            f"vencimento {fatura['vencimento']}, situação: {fatura['situacao']}."
        )

    instrucao = (
        "Você é o especialista de FATURAMENTO de uma central de atendimento. "
        f'Pedido original completo do cliente: "{mensagem_original}"\n'
        f'Parte que é da sua responsabilidade agora: "{estado["texto_a_rotear"]}"\n'
        f"Contexto verificado no sistema (use exatamente estes dados, não invente outros): {contexto}\n"
        "Resolva só a parte de faturamento, em no máximo 3 frases. Depois da "
        "resposta, numa linha própria, adicione EXATAMENTE:\n"
        "- '[FIM]' se o pedido original não tinha mais nada fora de faturamento; ou\n"
        "- '[ENCAMINHAR: <resumo curto do que falta, ex: problema técnico na internet>]' "
        "se o pedido original também menciona algo de SUPORTE TÉCNICO ainda não tratado."
    )
    resposta = llm_atendente.invoke(
        [
            SystemMessage(content="Você é objetivo, cordial, e nunca informa valores que não vieram no contexto."),
            HumanMessage(content=instrucao),
        ]
    )
    visivel, motivo_encaminhar = extrair_marcador(resposta.content)
    print(f"{CORES['faturamento']}[FATURAMENTO]: {visivel}{RESET}")

    return _fechar_no_subagente(estado, "faturamento", visivel, motivo_encaminhar)


def no_suporte(estado: EstadoAtendimento) -> dict:
    """Subagente especialista em suporte técnico. Também resolve a parte
    factual (status por região) em Python antes de acionar o LLM, abre
    chamado (protocolo determinístico) quando identifica problema real, e
    decide (via marcador) se sobrou algo fora do seu escopo."""
    mensagem_original = estado["mensagem_original"]
    regiao_encontrada = next((r for r in STATUS_SERVICO if r in mensagem_original.lower()), None)
    status = verificar_status_servico(regiao_encontrada) if regiao_encontrada else None

    if regiao_encontrada is None:
        contexto = "O cliente não informou a região -- peça a região antes de dar diagnóstico."
        protocolo = None
    else:
        contexto = f"Status verificado do serviço na região {regiao_encontrada}: {status}."
        protocolo = abrir_chamado(f"{regiao_encontrada}:{mensagem_original}") if "instabilidade" in status else None

    if protocolo:
        contexto += f" Um chamado já foi aberto automaticamente: protocolo {protocolo}."

    instrucao = (
        "Você é o especialista de SUPORTE TÉCNICO de uma central de atendimento. "
        f'Pedido original completo do cliente: "{mensagem_original}"\n'
        f'Parte que é da sua responsabilidade agora: "{estado["texto_a_rotear"]}"\n'
        f"Contexto verificado no sistema (use exatamente estes dados, não invente outros): {contexto}\n"
        "Resolva só a parte técnica, em no máximo 3 frases. Depois da resposta, "
        "numa linha própria, adicione EXATAMENTE:\n"
        "- '[FIM]' se o pedido original não tinha mais nada fora de suporte técnico; ou\n"
        "- '[ENCAMINHAR: <resumo curto do que falta, ex: dúvida sobre valor da fatura>]' "
        "se o pedido original também menciona algo de FATURAMENTO ainda não tratado."
    )
    resposta = llm_atendente.invoke(
        [
            SystemMessage(content="Você é objetivo, cordial, e nunca inventa status de serviço ou protocolo."),
            HumanMessage(content=instrucao),
        ]
    )
    visivel, motivo_encaminhar = extrair_marcador(resposta.content)
    print(f"{CORES['suporte']}[SUPORTE]: {visivel}{RESET}")

    return _fechar_no_subagente(estado, "suporte", visivel, motivo_encaminhar)


def _fechar_no_subagente(estado: EstadoAtendimento, rota_atual: str, visivel: str, motivo_encaminhar) -> dict:
    """Lógica compartilhada pelos dois subagentes: registra a resposta,
    marca a rota como visitada, e decide se o atendimento encerra aqui ou
    se volta pro orquestrador com o que falta. Fica num só lugar pra não
    duplicar a regra de MAX_HOPS entre os dois nós."""
    rotas_visitadas = estado["rotas_visitadas"] + [rota_atual]
    hops = estado["hops"] + 1
    respostas = estado["respostas"] + [visivel]

    pode_encaminhar = motivo_encaminhar is not None and hops < MAX_HOPS
    if pode_encaminhar:
        print(f"{CORES['orquestrador']}[ORQUESTRADOR]: recebendo de volta -- ainda falta: {motivo_encaminhar}{RESET}")
        return {
            "respostas": respostas,
            "rotas_visitadas": rotas_visitadas,
            "hops": hops,
            "resolvido": False,
            "texto_a_rotear": motivo_encaminhar,
        }

    if motivo_encaminhar is not None:
        print(f"{CORES['orquestrador']}[ORQUESTRADOR]: limite de {MAX_HOPS} encaminhamentos atingido, encerrando.{RESET}")

    return {"respostas": respostas, "rotas_visitadas": rotas_visitadas, "hops": hops, "resolvido": True}


def _proximo_apos_subagente(estado: EstadoAtendimento) -> str:
    return "orquestrador" if not estado["resolvido"] else "fim"


# --- Montagem do grafo -----------------------------------------------------
grafo = StateGraph(EstadoAtendimento)
grafo.add_node("orquestrador", no_orquestrador)
grafo.add_node("faturamento", no_faturamento)
grafo.add_node("suporte", no_suporte)

grafo.set_entry_point("orquestrador")
grafo.add_conditional_edges(
    "orquestrador",
    lambda estado: estado["rota"],  # a própria classificação do LLM escolhe o destino
    {"faturamento": "faturamento", "suporte": "suporte"},
)
# aresta condicional de VOLTA: cada subagente pode fechar o atendimento (fim)
# ou devolver o controle ao orquestrador -- é o ciclo do Exemplo 3, com dois
# pontos de entrada em vez de um
grafo.add_conditional_edges("faturamento", _proximo_apos_subagente, {"orquestrador": "orquestrador", "fim": END})
grafo.add_conditional_edges("suporte", _proximo_apos_subagente, {"orquestrador": "orquestrador", "fim": END})

app = grafo.compile()
# ----------------------------------------------------------------------------


def main():
    print("=== Central de atendimento: orquestrador + subagentes, com ciclo (LangGraph) ===")
    print("Descreva seu problema (ex: 'minha fatura 123 venceu', 'internet caiu na região sul').")
    print("Pedidos com DUAS partes (ex: 'internet caiu e a fatura 123 venceu') acionam os dois especialistas.")
    print("Digite 'sair' para encerrar.\n")

    while True:
        mensagem = input("Cliente: ").strip()
        if mensagem.lower() in {"sair", "exit", "quit"}:
            print("Até mais!")
            break
        if not mensagem:
            continue

        estado_inicial: EstadoAtendimento = {
            "mensagem_original": mensagem,
            "texto_a_rotear": mensagem,
            "rota": "",
            "rotas_visitadas": [],
            "respostas": [],
            "resolvido": False,
            "hops": 0,
        }
        estado_final = app.invoke(estado_inicial)
        print(f"(atendimento encerrado em {estado_final['hops']} etapa(s): {' -> '.join(estado_final['rotas_visitadas'])})\n")

    print("--- estrutura do grafo (formato Mermaid, cole em https://mermaid.live) ---")
    print(app.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
