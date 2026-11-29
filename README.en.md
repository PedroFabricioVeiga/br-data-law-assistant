# br-data-law-assistant

[🇧🇷 Português](README.md) · 🇺🇸 English

Question-answering assistant over Brazil's **LGPD** (data protection law, Lei 13.709/2018), **Access to Information Law** (Lei 12.527/2011) and **Marco Civil da Internet** (Lei 12.965/2014). It answers **only from the articles currently in force**, cites every article it uses, and **refuses** when the laws do not cover the question. The same core is exposed as an **HTTP API** (FastAPI) and as an **MCP server** for AI agents.

## Chat UI: Lexa

![Lexa answering with citations](docs/chat.png)

A **React + TypeScript** chat UI (Vite, Tailwind v4, [coss UI](https://coss.com/ui) components via shadcn, [ItsHover](https://www.itshover.com) animated icons):

- **`@` picks the law** in the composer (LGPD, LAI or Marco Civil) and retrieval is scoped to it in PostgreSQL.
- **Citations become clickable chips** that open the official Planalto article, with a tooltip naming the law.
- **Refusals have their own look** ("Prefiro não inventar"), distinct from errors.
- Micro-interactions: animated icons, thinking indicator, copy with toast, retry, about and clear-conversation dialogs, example questions.
- Tests: Vitest + Testing Library (mention and citation logic, chat flow with a mocked API) and **Playwright** in Chromium with a mocked API, running in CI.

```bash
cd frontend && pnpm install && pnpm build   # builds frontend/dist
uvicorn br_law_assistant.api:app            # API + UI at http://localhost:8000
# development: pnpm dev (port 5173, proxies /api to port 8000)
```

## Eval results

25 questions: 20 in scope, each with an expected article checked against the official text, and 5 out of scope that must be refused (including a Penal Code question, which is outside the corpus). Details in [`evals/RESULTS.md`](evals/RESULTS.md).

| Metric | Result |
|---|---|
| Expected article retrieved | 100% (20/20) |
| Correct answer citing the expected article | 100% (20/20) |
| False refusals | 0% |
| Out-of-scope questions refused | 100% (5/5) |

**Limitation:** the set is small. It shows the pipeline works on these cases, not that it is infallible. Next step: more ambiguous and cross-law questions.

## How it works

1. **Ingestion.** The official Planalto pages are parsed into current articles: revoked text (struck through by `<strike>` and by inline `line-through` CSS), amendment notes, vetoed articles and typos such as "Art. 5 7." for article 57 are all handled and tested.
2. **Indexing.** Articles are embedded with `gemini-embedding-001` (768 dims) and stored in PostgreSQL + pgvector (cosine).
3. **Answering, with guardrails:**
   - Similarity threshold (0.62, calibrated: off-topic ≈ 0.55, real questions > 0.70). Below it, refuse **without calling the model**.
   - The model (`gemini-3.5-flash-lite`, temperature 0) may only use the retrieved articles and must cite each claim as `[law:art-N]` or reply `NAO_SEI`.
   - Fail closed: every reference inside brackets counts (including `[law:art-N, § 1]`); an answer citing an article that was not retrieved, or citing nothing, is replaced by a refusal.

## Engineering decisions

- **Hexagonal architecture.** The domain defines ports (`Embedder`, `ArticleStore`, `Generator`); Gemini and pgvector are adapters. Core tests run with no network, database or API key.
- **Rate limits.** The Gemini free tier allows 100 embedding requests per minute; a shared helper retries HTTP 429 with growing waits (15 s, 30 s, 60 s).
- **One contract, two adapters.** API and MCP share `TypedDict` results; on MCP they become the output schema agents see.

## Rust MCP server

The same MCP server also exists in **Rust** (`rust/`, built on the official [`rmcp`](https://crates.io/crates/rmcp) SDK): same tools, same JSON contract, same guardrails and the same pgvector database. The system prompt is a single file (`src/br_law_assistant/prompts/`) that Python reads as package data and Rust compiles with `include_str!`, so the two cannot drift apart.

Parity is measured, not assumed: `python -m br_law_assistant.evals.mcp_run` sends the same 25 questions **through MCP** to both servers ([`evals/PARITY.md`](evals/PARITY.md)): both 100% accurate, 0% false refusals, all out-of-scope questions refused, same outcome and identical citations on 25/25.

**What the comparison caught:** on the first run Python refused a valid question. The model sometimes cites with the paragraph (`[lai:art-16, § 1º]`) or groups articles in one bracket, and the old pattern ignored those citations; worse, a **made-up** citation written that way also slipped through. The fix (every article inside a bracket counts) landed in both languages, with tests. Honest note: Gemini is not fully deterministic even at temperature 0, so another run may vary slightly.

```bash
cd rust && cargo test && cargo build --release
claude mcp add br-data-law-rs -- /path/to/rust/target/release/br-law-mcp
```

## Run it

Requirements: Python 3.12+, Docker and a free Gemini API key ([Google AI Studio](https://aistudio.google.com/apikey)).

```bash
cp .env.example .env            # fill in GEMINI_API_KEY
docker compose up -d            # PostgreSQL + pgvector on port 5433
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'

python -m br_law_assistant.ingestion.build_corpus   # download laws -> data/articles.jsonl (already committed)
python -m br_law_assistant.ingestion.index_corpus   # embed and load into pgvector

uvicorn br_law_assistant.api:app                    # API at http://localhost:8000/docs
python -m br_law_assistant.mcp_server               # MCP server (stdio)
python -m br_law_assistant.evals.run                # run the evals
pytest                                              # tests (integration ones use the compose database)
```

MCP tools: `search_law(question)` and `ask_law(question)`. Add to Claude Code with
`claude mcp add br-data-law -- /path/to/.venv/bin/python -m br_law_assistant.mcp_server`.

## Stack

Python · Rust (rmcp, tokio, reqwest) · React + TypeScript (Vite, Tailwind, coss UI) · FastAPI · PostgreSQL + pgvector · Gemini · MCP Python SDK v2 · pytest · cargo test · Vitest · Playwright · Docker Compose · GitHub Actions

Built with Claude Code, test-first: every rule started as a failing test.

## License

Code under the MIT license. The law texts are public domain in Brazil (Lei 9.610/1998, art. 8, IV).
