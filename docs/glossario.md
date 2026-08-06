[← voltar ao índice](../README.md)

# Glossário rápido

| Termo | Significado |
|---|---|
| **LLM** | Large Language Model — o modelo de linguagem (ex: GPT-4o-mini) |
| **Tool / Function calling** | Mecanismo da API que permite ao modelo "pedir" a execução de uma função, em vez de só responder texto |
| **Tool call** | Um pedido específico do modelo: "execute a função X com estes argumentos" |
| **Agentic loop** | O ciclo de pedir → executar → devolver resultado → decidir de novo |
| **System prompt** | A primeira mensagem (papel `"system"`), que define o comportamento geral do agente |
| **Token** | Unidade de texto que a OpenAI cobra por uso (aprox. um pedaço de palavra) |
| **Prompt injection / jailbreak** | Técnica de manipular o texto enviado ao modelo para fazê-lo ignorar suas instruções originais |
| **Prompt leaking** | Caso específico de prompt injection em que o objetivo é extrair o texto do system prompt |
| **Multi-agente** | Arquitetura com 2+ agentes de IA interagindo entre si, cada um com seu próprio papel/objetivo |
| **StateGraph (LangGraph)** | Estrutura declarativa de nós e arestas que representa um fluxo de agentes, incluindo ciclos e ramificações condicionais |
| **Fine-tuning** | Reajuste real dos pesos de um modelo a partir de um dataset próprio — diferente de escrever um bom system prompt |
