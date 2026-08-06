[← voltar ao índice](../README.md)

# 2. Exemplo 1 — Agente com ferramentas (function calling)

Arquivo: [`agent.py`](../agent.py)

Um agente de chat no terminal com 3 ferramentas: calculadora, hora atual, e
dado de RPG. Ver [setup no índice](../README.md#como-rodar) antes de seguir.

```bash
python agent.py
```

## Testando — exemplos comentados

| Você digita | O que deve acontecer |
|---|---|
| `Quanto é 234 * 17 + 9?` | Aparece `[ferramenta] o agente chamou: calculator(...)`, depois a resposta com o valor certo |
| `Que horas são agora?` | Chama `get_current_time`, responde com o horário real do seu computador |
| `Rola 2 dados de 6 lados` | Chama `roll_dice(sides=6, count=2)`, mostra os valores sorteados |
| `Oi, tudo bem?` | Responde direto, **sem** chamar nenhuma ferramenta |
| `Quanto é 12 * 8, e depois rola um d20?` | Chama **duas** ferramentas em sequência, uma de cada vez |

Preste atenção nas linhas `[ferramenta] ...` que aparecem no terminal antes
da resposta final — é o momento exato em que o modelo pediu execução de
código, e seu programa Python obedeceu.

## Como funciona por dentro (o loop do agente)

```
                 ┌─────────────────────────────┐
                 │   Você manda uma mensagem    │
                 └───────────────┬─────────────┘
                                 ▼
                 ┌─────────────────────────────┐
        ┌───────▶│  Modelo recebe a conversa +  │
        │        │  lista de ferramentas        │
        │        └───────────────┬─────────────┘
        │                        ▼
        │           O modelo decide: preciso
        │           de uma ferramenta ou não?
        │                        │
        │        ┌───────────────┴───────────────┐
        │        ▼ sim                            ▼ não
        │  "quero chamar X(args)"          responde em texto normal
        │        │                                │
        │        ▼                                ▼
        │  Python executa a função           FIM — mostra resposta
        │  de verdade e pega o resultado
        │        │
        └────────┘  (resultado volta pro modelo, loop recomeça)
```

Isso é literalmente o que a função `run_agent_loop()` em `agent.py` faz.
Ela representa cada peça do diagrama:

1. **A lista de ferramentas** (`TOOLS`, perto do topo do arquivo) é enviada
   ao modelo em todo pedido — é como o "caderno de telefones" da analogia:
   nome, descrição, e quais argumentos cada uma espera.
2. **O modelo responde** com `chat.completions.create(...)`. A resposta ou
   tem `tool_calls` preenchido (ele quer executar algo), ou tem `content`
   (texto final).
3. **Se tem `tool_calls`**: o código percorre cada chamada pedida, busca a
   função Python correspondente em `AVAILABLE_FUNCTIONS` (um dicionário
   `"nome": função`), executa com os argumentos que o modelo mandou, e
   guarda o resultado.
4. **O resultado volta pro modelo** como uma nova mensagem de papel `"tool"`
   — é assim que o modelo "vê" o que aconteceu e decide o próximo passo.
5. **O loop se repete** (por isso `run_agent_loop` tem um `for` com um
   limite de iterações) até o modelo devolver texto puro, sem pedir mais
   nada.

### As 3 ferramentas de exemplo

- `calculator(expression)` — avalia contas matemáticas com segurança (usa
  `ast`, não `eval` cru, pra evitar executar código arbitrário)
- `get_current_time()` — lê o relógio do sistema com `datetime.now()`
- `roll_dice(sides, count)` — sorteia números com `random.randint`

Todas são **funções Python comuns**. Não têm nada de "IA" nelas — a IA está
só na decisão de *quando* e *com quais argumentos* chamá-las.

## Perguntas que todo iniciante faz

**"Quem faz o cálculo/mostra a hora, é o Python ou a IA?"**
É sempre o Python. O modelo nunca executa código — ele só decide pedir a
execução, em formato estruturado (JSON), e o seu programa é quem roda de
verdade.

**"A IA decide sozinha qual ferramenta chamar?"**
Sim. Com base na pergunta do usuário e na descrição de cada ferramenta
(campo `"description"` em `TOOLS`), o modelo escolhe se chama alguma
ferramenta, qual delas, e com quais argumentos — sem você escrever nenhum
`if "calcular" in pergunta`.

**"E se o modelo chamar a ferramenta errada, ou com argumento errado?"**
Pode acontecer, principalmente com descrições vagas. Por isso a qualidade
da `description` de cada ferramenta importa: quanto mais clara, melhor o
modelo escolhe.

**"Por que às vezes ele chama duas ferramentas seguidas?"**
Porque o loop continua rodando enquanto o modelo pedir `tool_calls`. Se a
pergunta tem duas partes ("calcule X e depois role um dado"), o modelo
pode resolver uma de cada vez, em turnos sucessivos do loop.

---

Próximo: [Demonstração — o efeito do system prompt](03-demo-system-prompt.md)
