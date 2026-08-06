[← voltar ao índice](../README.md)

# Exercícios para praticar (sugestões)

## Sobre o exemplo 1 (`agent.py`)

1. Adicionar uma quarta ferramenta simples, ex: `converter_moeda(valor, de, para)`
   com uma tabela de câmbio fixa no código.
2. Mudar o `system prompt` para dar uma personalidade ao agente (ex: fala
   como um pirata) e ver como isso muda só o *tom*, não a lógica das ferramentas.
3. Adicionar `print` mostrando quantas iterações do loop foram usadas em
   cada resposta, pra visualizar o "raciocínio em etapas".

## Sobre o exemplo 2 (`multiagentes_langchain.py`)

4. Mudar os valores secretos (teto do comprador, mínimo do vendedor) para
   faixas que **não se sobrepõem** (ex: teto R$ 2000, mínimo R$ 2500) e ver
   o que acontece -- os agentes vão "perceber" que não há acordo possível,
   ou vão insistir até estourar `MAX_RODADAS`?
5. Adicionar um terceiro agente **MEDIADOR** que só entra depois de 4
   rodadas sem acordo, sugerindo um valor intermediário.

## Sobre o exemplo 3 (`pipeline_langgraph.py`)

6. Adicionar um terceiro nó **PUBLICADOR** que só roda quando
   `aprovado=True`, e formata o texto final com um cabeçalho.
7. Trocar a condição de `decidir_proximo_passo` para permitir até 2 nós
   diferentes de reescrita (ex: um "reescrever_tom" e um
   "reescrever_dados"), praticando ramificação com mais de 2 destinos.

## Próximos conceitos

8. Pesquisar sobre **RAG** (Retrieval-Augmented Generation) — o próximo
   conceito natural depois de dominar function calling e orquestração
   multi-agente.
