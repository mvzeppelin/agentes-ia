"""
Demonstração: mesmo agente, mesma pergunta, dois "system prompts" diferentes.

Objetivo: mostrar que o comportamento de um agente muda bastante SÓ com o
texto de instrução -- sem tocar em nenhuma linha de lógica (as ferramentas,
o loop, tudo continua igual). Isso é o que as pessoas costumam chamar
(erroneamente) de "treinar o agente": na real, é reescrever o system prompt.

Pergunta escolhida de propósito: uma multiplicação grande o suficiente para
um modelo de linguagem errar "de cabeça" com facilidade, mas trivial para a
ferramenta `calculator` (que usa Python de verdade).
"""

from agent import run_agent_loop

QUESTION = "Quanto é 347289 vezes 8823, menos 1500?"

# Prompt vago: não diz nada sobre usar ferramentas, precisão, ou formato.
# O modelo fica livre para "chutar" a conta de cabeça se achar que sabe.
VAGUE_PROMPT = "Você é um assistente."

# Prompt bem escrito: dá uma instrução explícita e não-ambígua sobre quando
# usar a ferramenta, e por quê (raciocínio, não só ordem).
GOOD_PROMPT = (
    "Você é um assistente preciso. Para QUALQUER operação matemática, por "
    "mais simples que pareça, você DEVE usar a ferramenta 'calculator' em "
    "vez de calcular de cabeça -- modelos de linguagem erram contas grandes "
    "com frequência, então nunca confie na sua própria estimativa. Depois "
    "de obter o resultado da ferramenta, responda citando o valor exato."
)


def run_demo(label: str, system_prompt: str):
    print(f"\n{'=' * 70}")
    print(f"  {label}")
    print(f"{'=' * 70}")
    print(f'System prompt: "{system_prompt}"\n')

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": QUESTION},
    ]
    reply = run_agent_loop(messages)
    print(f"\n>>> Resposta final do agente: {reply}")


if __name__ == "__main__":
    real_answer = 347289 * 8823 - 1500
    print(f"Pergunta enviada ao agente: {QUESTION}")
    print(f"Resposta correta (calculada em Python puro, para conferência): {real_answer}")

    run_demo("1) PROMPT VAGO", VAGUE_PROMPT)
    run_demo("2) PROMPT BEM ESCRITO", GOOD_PROMPT)

    print(f"\n{'=' * 70}")
    print("Compare as duas respostas finais acima com o valor correto:")
    print(f"  {real_answer}")
    print("Mesmo modelo, mesma pergunta, mesmas ferramentas disponíveis --")
    print("a única coisa que mudou foi o texto do system prompt.")
