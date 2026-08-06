[← voltar ao índice](../README.md)

# 3. Demonstração: o efeito do system prompt ("treinar" sem treinar)

Arquivo: [`demo_system_prompt.py`](../demo_system_prompt.py)

```bash
python demo_system_prompt.py
```

Esse script manda a **mesma pergunta**, para o **mesmo modelo**, com as
**mesmas ferramentas disponíveis** -- só muda o texto do system prompt entre
um vago (`"Você é um assistente."`) e um bem escrito (instrui explicitamente
a sempre usar a calculadora e nunca "chutar" contas de cabeça).

## Resultado real de uma execução

Os dois chegaram no valor certo (`3064129347`), mas com formatos
diferentes: o prompt vago devolveu a resposta em notação LaTeX crua
(`\( 3064129347 \)`), o prompt bem escrito devolveu formatado e em
português natural (`3.064.129.347`). Como o modelo é probabilístico, rodar
de novo pode variar -- às vezes um prompt vago chega a pular a ferramenta
numa conta menor e responder de cabeça (arriscando errar), enquanto o
prompt explícito reduz bastante essa chance.

## Conclusão

Esse é o efeito real de "ajustar" um agente no dia a dia: **não é treinar
pesos, é reescrever instrução em texto** -- rápido, grátis, e reversível
(edite `VAGUE_PROMPT`/`GOOD_PROMPT` no arquivo e rode de novo para comparar
suas próprias variações).

---

Próximo: [Segurança — vazamento do system prompt](04-seguranca-prompt-leak.md)
