"""Run the eval set through MCP against any server implementation and compare them.

It only talks MCP (search_law, ask_law), so the language of the server does not
matter. Usage: python -m br_law_assistant.evals.mcp_run
"""

import json
from datetime import date
from pathlib import Path

import anyio
from mcp import Client, StdioServerParameters

from br_law_assistant.evals.scoring import CaseResult, summarize

QUESTIONS = Path("evals/questions.jsonl")
REPORT = Path("evals/PARITY.md")
SERVERS = {
    "Python": StdioServerParameters(command=".venv/bin/python", args=["-m", "br_law_assistant.mcp_server"], cwd="."),
    "Rust": StdioServerParameters(command="rust/target/release/br-law-mcp", args=[], cwd="."),
}


async def evaluate(client, cases: list[dict]) -> list[CaseResult]:
    results = []
    for case in cases:
        search = (await client.call_tool("search_law", {"question": case["question"]})).structured_content
        answer = (await client.call_tool("ask_law", {"question": case["question"]})).structured_content
        results.append(
            CaseResult(
                question=case["question"],
                answerable=case["answerable"],
                expected=case["expected"],
                retrieved=[hit["ref"] for hit in search["results"]],
                cited=[c["ref"] for c in answer["citations"]],
                refused=answer["refused"],
            )
        )
    return results


def agreement(a: list[CaseResult], b: list[CaseResult]) -> dict:
    pairs = list(zip(a, b, strict=True))
    return {
        "same_outcome": sum(x.refused == y.refused and x.correct == y.correct for x, y in pairs),
        "same_citations": sum(x.cited == y.cited for x, y in pairs),
        "total": len(pairs),
    }


def render(runs: dict[str, list[CaseResult]]) -> str:
    names = list(runs)
    summaries = {n: summarize(r) for n, r in runs.items()}
    pct = lambda x: f"{x:.0%}"  # noqa: E731
    rows = [
        ("Retrieval hit rate", "retrieval_hit_rate"),
        ("Answer accuracy (cites an expected article)", "answer_accuracy"),
        ("False refusals", "false_refusal_rate"),
        ("Out-of-scope questions refused", "out_of_scope_refusal_rate"),
    ]
    lines = [
        "# MCP parity: Python vs Rust",
        "",
        f"Run on {date.today().isoformat()} with `python -m br_law_assistant.evals.mcp_run`: the same "
        f"{len(next(iter(runs.values())))} questions sent through MCP to each server.",
        "",
        "| Metric | " + " | ".join(names) + " |",
        "|---|" + "---|" * len(names),
    ]
    lines += [f"| {label} | " + " | ".join(pct(summaries[n][key]) for n in names) + " |" for label, key in rows]
    agree = agreement(*runs.values())
    lines += [
        "",
        f"Same outcome on {agree['same_outcome']}/{agree['total']} questions; "
        f"identical citations on {agree['same_citations']}/{agree['total']}.",
        "",
        "| # | Question | " + " | ".join(names) + " |",
        "|---|---|" + "---|" * len(names),
    ]
    for i, case in enumerate(zip(*runs.values(), strict=True), 1):
        cells = ["refused" if r.refused else ", ".join(r.cited) for r in case]
        lines.append(f"| {i} | {case[0].question} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


async def run_all(cases: list[dict]) -> dict[str, list[CaseResult]]:
    runs = {}
    for name, params in SERVERS.items():
        async with Client(params) as client:
            runs[name] = await evaluate(client, cases)
    return runs


def main() -> None:
    cases = [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines() if line.strip()]
    runs = anyio.run(run_all, cases)
    REPORT.write_text(render(runs), encoding="utf-8")
    print(json.dumps({n: summarize(r) for n, r in runs.items()} | {"agreement": agreement(*runs.values())}, indent=2))


if __name__ == "__main__":
    main()
