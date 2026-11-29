# br-data-law-assistant

🇧🇷 Português · [🇺🇸 English](README.en.md)

Assistente de perguntas e respostas sobre a **LGPD** (Lei 13.709/2018), a **Lei de Acesso à Informação** (Lei 12.527/2011) e o **Marco Civil da Internet** (Lei 12.965/2014). Ele responde **somente com base nos artigos vigentes**, cita cada artigo usado e **se recusa a responder** quando as leis não cobrem a pergunta. O mesmo núcleo é exposto como **API HTTP** (FastAPI) e como **servidor MCP**, para ser usado por agentes de IA.

```text
$ curl -s localhost:8000/ask -H 'content-type: application/json' \
    -d '{"question": "Por quanto tempo o provedor de conexão deve guardar os registros?"}'
{
  "answer": "O administrador de sistema autônomo responsável pela provisão de conexão à internet deve manter os registros de conexão pelo prazo de 1 (um) ano [marco-civil:art-13].",
  "refused": false,
  "citations": [{"ref": "marco-civil:art-13", "source_url": "https://www.planalto.gov.br/.../l12965.htm#art13"}]
}
```

## Interface de chat: Lexa

![Lexa respondendo com citações](docs/chat.png)

Uma interface de chat em **React + TypeScript** (Vite, Tailwind v4, componentes [coss UI](https://coss.com/ui) via shadcn e ícones animados [ItsHover](https://www.itshover.com)):

- **`@` escolhe a lei** no composer (LGPD, LAI ou Marco Civil) e a busca fica restrita a ela no PostgreSQL.
- **Citações viram etiquetas clicáveis** que abrem o artigo oficial no Planalto, com tooltip da lei.
- **Recusas têm visual próprio** ("Prefiro não inventar"), diferente de um erro.
- Microinterações: ícones animados, indicador de "pensando", copiar com toast, perguntar de novo, diálogos de "Sobre" e de limpar a conversa, perguntas de exemplo.
- Testes: Vitest + Testing Library (lógica de menções e citações, fluxo do chat com a API simulada) e **Playwright** em Chromium com a API simulada, rodando no CI.

```bash
cd frontend && pnpm install && pnpm build   # gera frontend/dist
uvicorn br_law_assistant.api:app            # API + interface em http://localhost:8000
# desenvolvimento: pnpm dev (porta 5173, com proxy /api para a porta 8000)
```

## Resultados das avaliações

25 perguntas: 20 dentro do escopo, com o artigo esperado verificado no texto oficial, e 5 fora do escopo que devem ser recusadas (incluindo uma pergunta jurídica sobre o Código Penal, que não faz parte do acervo). Detalhes em [`evals/RESULTS.md`](evals/RESULTS.md).

| Métrica | Resultado |
|---|---|
| Artigo esperado recuperado na busca | 100% (20/20) |
| Resposta correta citando o artigo esperado | 100% (20/20) |
| Recusas indevidas | 0% |
| Perguntas fora do escopo recusadas | 100% (5/5) |

**Limitação:** é um conjunto pequeno. Ele mostra que o fluxo funciona nesses casos, não que o sistema seja infalível. O próximo passo é ampliar o conjunto com perguntas mais ambíguas e combinações entre leis.

## Como funciona

```mermaid
flowchart LR
    A[Planalto: texto oficial] --> B[Parser: artigos vigentes]
    B --> C[Gemini embeddings]
    C --> D[(PostgreSQL + pgvector)]
    Q[Pergunta] --> E[Embedding da pergunta]
    E --> D
    D -->|artigos com score >= 0,62| F[Gemini: responde só com os artigos]
    F --> G{Guardrails}
    G -->|cita só artigos recuperados| H[Resposta com citações]
    G -->|sem citação, citação inventada ou NAO_SEI| I[Recusa]
    H --> API[FastAPI]
    H --> MCP[Servidor MCP]
```

**Guardrails, em ordem:**

1. **Limiar de similaridade.** Perguntas fora do escopo ficam em torno de 0,55; perguntas reais, acima de 0,70. Abaixo de 0,62 o assistente recusa **sem chamar o modelo**.
2. **Instruções ao modelo.** Usar só os artigos do contexto, citar cada afirmação como `[lei:art-N]` ou responder `NAO_SEI`. Temperatura 0.
3. **Validação da resposta (fail closed).** Toda referência dentro de colchetes conta, inclusive `[lei:art-N, § 1º]`. Se a resposta cita um artigo que não foi recuperado, ou não cita nada, ela é descartada e vira recusa.

## Decisões técnicas

- **Arquitetura hexagonal.** O domínio define portas (`Embedder`, `ArticleStore`, `Generator`); Gemini e pgvector são adaptadores. Os testes do núcleo rodam sem rede, banco ou chave de API, e trocar Gemini por outro provedor não toca no domínio.
- **Texto vigente, não o histórico.** As páginas do Planalto mantêm o texto revogado riscado (`<strike>` **e** CSS `line-through`), notas como "(Redação dada pela Lei nº ...)", artigos vetados e até erros como "Art. 5 7." no lugar de "Art. 57". O parser trata cada caso, e cada um tem teste.
- **Limites da API.** O plano gratuito do Gemini permite 100 embeddings por minuto. Um helper compartilhado repete as chamadas que recebem HTTP 429 com esperas crescentes (15 s, 30 s, 60 s).
- **Um contrato, dois adaptadores.** API e MCP usam os mesmos `TypedDict`; no MCP eles viram o schema de saída que os agentes enxergam.

## Servidor MCP em Rust

O mesmo servidor MCP também existe em **Rust** (`rust/`, com o SDK oficial [`rmcp`](https://crates.io/crates/rmcp)): mesmas ferramentas, mesmo contrato JSON, mesmos guardrails e o mesmo banco pgvector. O prompt do sistema é um único arquivo (`src/br_law_assistant/prompts/`), que o Python lê como dado do pacote e o Rust compila com `include_str!`, para que as duas versões nunca divirjam.

A paridade é medida, não suposta: `python -m br_law_assistant.evals.mcp_run` envia as mesmas 25 perguntas, **pelo protocolo MCP**, aos dois servidores ([`evals/PARITY.md`](evals/PARITY.md)).

| Métrica | Python | Rust |
|---|---|---|
| Resposta correta citando o artigo esperado | 100% | 100% |
| Recusas indevidas | 0% | 0% |
| Perguntas fora do escopo recusadas | 100% | 100% |
| Mesmo resultado e mesmas citações | 25/25 | 25/25 |

**O que essa comparação encontrou:** na primeira rodada o Python recusou uma pergunta válida. A causa: às vezes o modelo cita com o parágrafo (`[lai:art-16, § 1º]`) ou agrupa artigos num mesmo colchete, e o padrão antigo ignorava essas citações. Pior, uma citação **inventada** escrita assim também passava despercebida. A correção (todo artigo dentro de um colchete conta) foi feita nas duas linguagens, com testes. Observação honesta: mesmo com temperatura 0 o Gemini não é 100% determinístico, então outra rodada pode variar levemente.

```bash
cd rust && cargo test && cargo build --release
claude mcp add br-data-law-rs -- /caminho/para/rust/target/release/br-law-mcp
```

## Como rodar

Requisitos: Python 3.12+, Docker e uma chave gratuita do Gemini ([Google AI Studio](https://aistudio.google.com/apikey)).

```bash
cp .env.example .env            # preencha GEMINI_API_KEY
docker compose up -d            # PostgreSQL + pgvector na porta 5433
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'

python -m br_law_assistant.ingestion.build_corpus   # baixa as leis e gera data/articles.jsonl (já versionado)
python -m br_law_assistant.ingestion.index_corpus   # gera embeddings e carrega no pgvector

uvicorn br_law_assistant.api:app                    # API em http://localhost:8000/docs
python -m br_law_assistant.mcp_server               # servidor MCP (stdio)
python -m br_law_assistant.evals.run                # roda as avaliações
pytest                                              # testes (os de integração usam o banco do compose)
```

### Usar no Claude Code (ou em outro cliente MCP)

```bash
claude mcp add br-data-law -- /caminho/para/.venv/bin/python -m br_law_assistant.mcp_server
```

Ferramentas: `search_law(question)` e `ask_law(question)`.

## Stack

Python · Rust (rmcp, tokio, reqwest) · React + TypeScript (Vite, Tailwind, coss UI) · FastAPI · PostgreSQL + pgvector · Gemini (`gemini-embedding-001`, `gemini-3.5-flash-lite`) · MCP Python SDK v2 · pytest · cargo test · Vitest · Playwright · Docker Compose · GitHub Actions

Desenvolvido com apoio do Claude Code, com desenvolvimento orientado a testes: cada regra foi escrita primeiro como teste falhando.

## Licença

Código sob licença MIT. O texto das leis é de domínio público (Lei 9.610/1998, art. 8º, IV).
