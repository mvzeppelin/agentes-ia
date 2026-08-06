# Agentes de IA — guia didático (do zero à prática)

Projeto para aprender o conceito de **agente de IA na prática**, em ordem
crescente de complexidade: de um agente único com ferramentas até múltiplos
agentes autônomos orquestrados em grafo. Cada exemplo foi rodado de verdade
contra a API da OpenAI e documentado com o resultado real, não hipotético.

## Estrutura do projeto

```
agentes-ia/
├── agent.py                    # exemplo 1: agente + ferramentas + chat no terminal
├── demo_system_prompt.py       # demo: efeito de um bom vs. mau system prompt
├── demo_prompt_leak.py         # demo: segurança -- vazamento do system prompt
├── multiagentes_langchain.py   # exemplo 2: 2 agentes de IA negociando entre si (LangChain)
├── pipeline_langgraph.py       # exemplo 3: pipeline Escritor+Revisor com loop condicional (LangGraph)
├── requirements.txt            # dependências Python
├── .env.example                 # modelo do arquivo de configuração da chave da OpenAI
├── .gitignore
├── README.md                    # este arquivo (índice)
└── docs/                        # um documento por conceito/exemplo
    ├── 01-conceitos-basicos.md
    ├── 02-exemplo1-agente-ferramentas.md
    ├── 03-demo-system-prompt.md
    ├── 04-seguranca-prompt-leak.md
    ├── 05-exemplo2-multiagentes-langchain.md
    ├── 06-exemplo3-langgraph.md
    ├── glossario.md
    └── exercicios.md
```

## Pré-requisitos

- Python 3.9+ instalado
- Uma chave de API da OpenAI com algum crédito (https://platform.openai.com/api-keys)

## Como rodar

```bash
cd "/home/marcus/Desktop/Local/Informatica/Docs/claudecode/agentes-ia"

# 1. Criar um ambiente virtual (isola as dependências deste projeto do resto do sistema)
python3 -m venv venv
source venv/bin/activate

# 2. Instalar as dependências (openai, langchain, langgraph)
pip install -r requirements.txt

# 3. Configurar sua chave da OpenAI
cp .env.example .env
# abra o .env e cole sua chave: OPENAI_API_KEY=sk-...

# 4. Rodar qualquer um dos exemplos
python agent.py
```

Ao terminar de usar, `deactivate` sai do ambiente virtual. Você pode trocar
o modelo usado em todos os exemplos definindo `OPENAI_MODEL` no `.env`
(padrão: `gpt-4o-mini`, o mais barato com suporte a function calling).

## Roteiro de aprendizado

Siga nesta ordem — cada documento assume o conteúdo dos anteriores:

| # | Documento | O que você aprende |
|---|---|---|
| 1 | [Conceitos básicos](docs/01-conceitos-basicos.md) | O que é um agente de IA, em analogia e em uma frase |
| 2 | [Exemplo 1 — Agente com ferramentas](docs/02-exemplo1-agente-ferramentas.md) | Function calling, o loop agente↔ferramenta, FAQ de iniciante |
| 3 | [Demo — efeito do system prompt](docs/03-demo-system-prompt.md) | Por que "treinar o agente" quase sempre significa reescrever o prompt |
| 4 | [Segurança — prompt leaking](docs/04-seguranca-prompt-leak.md) | Se e como alguém pode extrair seu system prompt, e como mitigar |
| 5 | [Exemplo 2 — Multi-agentes (LangChain)](docs/05-exemplo2-multiagentes-langchain.md) | 2 agentes autônomos negociando entre si, sem humano no meio |
| 6 | [Exemplo 3 — LangGraph](docs/06-exemplo3-langgraph.md) | Grafo de estados com loop condicional, substituindo o loop manual |
| — | [Glossário](docs/glossario.md) | Termos usados em todos os documentos |
| — | [Exercícios](docs/exercicios.md) | Sugestões práticas para ir além de cada exemplo |

## Custo

Todos os exemplos usam `gpt-4o-mini` por padrão — o modelo mais barato da
OpenAI com suporte a function calling. Dá pra rodar todos os scripts várias
vezes com pouco crédito.
