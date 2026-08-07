"""
Agente de IA básico usando a API da OpenAI (function calling / tools).

O que é um "agente" aqui, na prática?
  Não é mágica: é um LOOP.
  1. Você manda uma mensagem para o modelo, junto com uma lista de "ferramentas"
     (funções Python) que ele PODE chamar se quiser.
  2. O modelo responde OU com texto normal, OU pedindo para chamar 1+ ferramentas.
  3. Se ele pediu ferramenta(s): o nosso código Python executa a função de verdade,
     pega o resultado, e devolve esse resultado pro modelo.
  4. O modelo vê o resultado e decide: responde pro usuário, ou chama outra ferramenta.
  5. Repete até ele decidir que já pode responder em texto final.

Esse ciclo (decidir -> agir -> observar -> decidir de novo) é a base de praticamente
todo "agente de IA". Frameworks (LangChain, CrewAI, etc.) só empacotam esse loop.
"""

import json
import os
import random
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # lê o arquivo .env e carrega OPENAI_API_KEY na memória

client = OpenAI()  # pega a chave automaticamente da variável de ambiente OPENAI_API_KEY
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # modelo barato, ótimo pra aprender

VERMELHO = "\033[91m"
RESET = "\033[0m"
TAG_FERRAMENTA = f"{VERMELHO}[ferramenta]{RESET}"  # código ANSI para colorir só a tag no terminal


# --------------------------------------------------------------------------
# 1) AS FERRAMENTAS DE VERDADE (funções Python normais, executadas localmente)
# --------------------------------------------------------------------------

def calculator(expression: str) -> str:
    """Avalia uma expressão matemática simples e segura (sem usar eval cru)."""
    import ast
    import operator

    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
    }

    def _eval(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.BinOp):
            return ops[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp):
            return ops[type(node.op)](_eval(node.operand))
        raise ValueError("Expressão não suportada")

    try:
        result = _eval(ast.parse(expression, mode="eval").body)
        return json.dumps({"expression": expression, "result": result})
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_current_time() -> str:
    """Retorna a data e hora atual do sistema."""
    return json.dumps({"now": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})


def roll_dice(sides: int = 6, count: int = 1) -> str:
    """Rola 'count' dados de 'sides' lados cada, tipo RPG (d20, 2d6, etc.)."""
    rolls = [random.randint(1, sides) for _ in range(count)]
    return json.dumps({"sides": sides, "count": count, "rolls": rolls, "total": sum(rolls)})


# Mapa: nome da ferramenta (string) -> função Python real que executa
AVAILABLE_FUNCTIONS = {
    "calculator": calculator,
    "get_current_time": get_current_time,
    "roll_dice": roll_dice,
}

# --------------------------------------------------------------------------
# 2) A DESCRIÇÃO das ferramentas que é enviada pro modelo (formato "tools" da OpenAI)
#    É assim que o modelo "sabe" que essas funções existem e quais argumentos aceitam.
# --------------------------------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Calcula uma expressão matemática, ex: '2 + 2 * 10'",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "Expressão matemática a avaliar"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Retorna a data e hora atual",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "roll_dice",
            "description": "Rola dados de RPG, ex: 2d6 = count=2, sides=6",
            "parameters": {
                "type": "object",
                "properties": {
                    "sides": {"type": "integer", "description": "Número de lados do dado"},
                    "count": {"type": "integer", "description": "Quantos dados rolar"},
                },
                "required": ["sides", "count"],
            },
        },
    },
]


def run_agent_loop(messages: list) -> str:
    """
    O coração do agente: chama o modelo, e enquanto ele pedir ferramentas,
    executa as ferramentas e devolve o resultado, até ele responder em texto final.
    """
    max_iterations = 8  # trava de segurança pra não entrar em loop infinito

    for _ in range(max_iterations):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message

        # Caso 1: o modelo decidiu que quer chamar uma ou mais ferramentas
        if msg.tool_calls:
            # precisamos guardar a mensagem do assistente (com os tool_calls) no histórico
            messages.append(msg.model_dump(exclude_unset=True))

            for tool_call in msg.tool_calls:
                name = tool_call.function.name
                args = json.loads(tool_call.function.arguments or "{}")

                print(f"    {TAG_FERRAMENTA} o agente chamou: {name}({args})")

                function = AVAILABLE_FUNCTIONS[name]
                result = function(**args)

                print(f"    {TAG_FERRAMENTA} resultado: {result}")

                # devolvemos o resultado da execução real para o modelo, marcado
                # com o mesmo tool_call.id para ele saber a qual chamada corresponde
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": name,
                        "content": result,
                    }
                )
            # volta pro topo do loop: o modelo vai ver os resultados e decidir o próximo passo
            continue

        # Caso 2: o modelo respondeu em texto normal -> fim do loop
        messages.append({"role": "assistant", "content": msg.content})
        return msg.content

    return "(o agente atingiu o limite de iterações sem responder)"


def main():
    print("=== Agente de IA básico (OpenAI + function calling) ===")
    print("Ferramentas disponíveis: calculadora, hora atual, dado de RPG")
    print("Digite 'sair' para encerrar.\n")

    messages = [
        {
            "role": "system",
            "content": (
                "Você é um assistente útil que tem acesso a ferramentas "
                "(calculadora, hora atual, dado de RPG). Use-as sempre que "
                "ajudarem a responder com precisão."
            ),
        }
    ]

    while True:
        user_input = input("Você: ").strip()
        if user_input.lower() in {"sair", "exit", "quit"}:
            print("Até mais!")
            break
        if not user_input:
            continue

        messages.append({"role": "user", "content": user_input})
        reply = run_agent_loop(messages)
        print(f"Agente: {reply}\n")


if __name__ == "__main__":
    main()
