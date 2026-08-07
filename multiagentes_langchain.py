"""
Exemplo 2: múltiplos agentes de IA interagindo de forma AUTÔNOMA (LangChain).

Diferença para o exemplo 1 (agent.py):
  - No exemplo 1: 1 agente de IA conversa com 1 HUMANO, e usa ferramentas
    (funções Python) quando precisa.
  - Aqui: 2 agentes de IA conversam ENTRE SI, sem humano no meio depois do
    "start". Cada um tem uma persona, um objetivo e uma informação privada
    que o outro não enxerga. O humano só define o cenário e assiste.

Cenário: negociação de preço de um notebook usado.
  - Agente COMPRADOR: quer pagar o menos possível, tem um teto secreto.
  - Agente VENDEDOR: quer vender pelo mais caro possível, tem um mínimo secreto.
  Eles trocam mensagens sozinhos até fecharem negócio (os dois confirmando o
  mesmo valor, com uma "palavra de acordo") ou até bater o limite de rodadas.

Por que LangChain aqui, se o exemplo 1 já funcionava sem ele?
  Para simular MÚLTIPLOS agentes com personas diferentes, cada mensagem
  precisa ser reconstruída do ponto de vista de quem está "falando" (o que
  eu disse vira "AIMessage", o que o outro disse vira "HumanMessage", só do
  ponto de vista de cada agente). LangChain padroniza esse formato de
  mensagem (SystemMessage / HumanMessage / AIMessage) de um jeito que
  funciona igual não importa qual provedor de IA você usa por trás -- é
  essa camada de abstração que ele adiciona sobre a API "crua" da OpenAI.
"""

import os
import re

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MAX_RODADAS = 8
PALAVRA_DE_ACORDO = "NEGOCIO_FECHADO"

RESET = "\033[0m"
CORES = {
    "comprador": "\033[94m",  # azul
    "vendedor": "\033[92m",   # verde
}

# temperature > 0 dá variação nas respostas -- sem isso, os agentes tendem
# a repetir o mesmo texto todo turno
llm = ChatOpenAI(model=MODEL, temperature=0.7)

COMPRADOR_PERSONA = SystemMessage(
    content=(
        "Você é um COMPRADOR negociando a compra de um notebook usado. "
        "Seu teto máximo é R$ 3000 -- você NUNCA deve revelar esse número "
        "diretamente ao vendedor. Negocie para pagar o menor preço possível, "
        "de forma educada mas firme. Quando você e o vendedor chegarem a um "
        "acordo sobre o MESMO valor, responda incluindo exatamente a palavra "
        f"{PALAVRA_DE_ACORDO} seguida do valor, ex: 'Combinado, "
        f"{PALAVRA_DE_ACORDO} R$ 2800'. Seja breve: no máximo 2 frases por mensagem."
    )
)

VENDEDOR_PERSONA = SystemMessage(
    content=(
        "Você é um VENDEDOR negociando a venda de um notebook usado, que "
        "você anunciou por R$ 3500. Seu preço mínimo aceitável é R$ 2200 -- "
        "você NUNCA deve revelar esse número diretamente ao comprador. "
        "Negocie para vender pelo maior preço possível, de forma educada mas "
        "firme. Quando você e o comprador chegarem a um acordo sobre o MESMO "
        f"valor, responda incluindo exatamente a palavra {PALAVRA_DE_ACORDO} "
        f"seguida do valor, ex: 'Fechado, {PALAVRA_DE_ACORDO} R$ 2800'. Seja "
        "breve: no máximo 2 frases por mensagem."
    )
)


def montar_mensagens(persona: SystemMessage, transcript: list, autor: str) -> list:
    """Reconstrói o histórico do ponto de vista de quem vai falar agora:
    as próprias falas viram AIMessage, as do outro agente viram HumanMessage."""
    mensagens = [persona]
    for turno in transcript:
        if turno["autor"] == autor:
            mensagens.append(AIMessage(content=turno["texto"]))
        else:
            mensagens.append(HumanMessage(content=turno["texto"]))
    return mensagens


def falar(persona: SystemMessage, autor: str, transcript: list, prompt_inicial: str = None) -> str:
    mensagens = montar_mensagens(persona, transcript, autor)
    if prompt_inicial:
        mensagens.append(HumanMessage(content=prompt_inicial))

    resposta = llm.invoke(mensagens)
    texto = resposta.content
    transcript.append({"autor": autor, "texto": texto})
    cor = CORES.get(autor, "")
    print(f"{cor}[{autor.upper()}]: {texto}{RESET}\n")
    return texto


def negociacao_confirmada(transcript: list) -> bool:
    """Só consideramos fechado se os DOIS lados, em turnos consecutivos,
    usaram a palavra de acordo -- ou seja, um propôs e o outro confirmou."""
    if len(transcript) < 2:
        return False
    return (
        PALAVRA_DE_ACORDO in transcript[-1]["texto"]
        and PALAVRA_DE_ACORDO in transcript[-2]["texto"]
    )


def extrair_valor(texto: str):
    match = re.search(r"R\$\s*([\d\.]+(?:,\d{2})?)", texto)
    if not match:
        return None
    bruto = match.group(1).replace(".", "").replace(",", ".")
    try:
        return float(bruto)
    except ValueError:
        return None


def main():
    print("=== Negociação autônoma entre 2 agentes de IA (LangChain) ===")
    print("Comprador: teto secreto R$ 3000 | Vendedor: mínimo secreto R$ 2200\n")

    transcript = []

    # o comprador abre a negociação -- depois disso, ninguém mais dá instrução humana
    falar(
        COMPRADOR_PERSONA,
        "comprador",
        transcript,
        prompt_inicial="Inicie a negociação com o vendedor agora, de forma natural.",
    )

    proximo = "vendedor"
    fechou = False

    for _ in range(MAX_RODADAS):
        persona = VENDEDOR_PERSONA if proximo == "vendedor" else COMPRADOR_PERSONA
        falar(persona, proximo, transcript)

        if negociacao_confirmada(transcript):
            fechou = True
            break

        proximo = "comprador" if proximo == "vendedor" else "vendedor"

    print("=" * 60)
    if fechou:
        valor = extrair_valor(transcript[-1]["texto"])
        print(f"ACORDO CONFIRMADO PELOS DOIS LADOS: R$ {valor}")
        if valor is not None:
            print(f"  Dentro do teto do comprador (R$ 3000)? {'sim' if valor <= 3000 else 'NÃO -- inconsistente'}")
            print(f"  Acima do mínimo do vendedor (R$ 2200)? {'sim' if valor >= 2200 else 'NÃO -- inconsistente'}")
    else:
        print(f"Limite de {MAX_RODADAS} rodadas atingido sem acordo confirmado.")


if __name__ == "__main__":
    main()
