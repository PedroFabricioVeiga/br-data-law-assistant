"""Run the eval set against the real stack and write evals/RESULTS.md.

Usage: python -m br_law_assistant.evals.run
"""

import json
from datetime import date
from pathlib import Path

import psycopg

from br_law_assistant.bootstrap import build_assistant
from br_law_assistant.config import load_settings
from br_law_assistant.domain.assistant import LawAssistant
from br_law_assistant.evals.scoring import CaseResult, summarize

QUESTIONS = Path("evals/questions.jsonl")
RESULTS = Path("evals/RESULTS.md")


def evaluate(assistant: LawAssistant, cases: list[dict]) -> list[CaseResult]:
    results = []
    for case in cases:
        retrieved = [h.article.ref for h in assistant.retrieve(case["question"])]
        answer = assistant.ask(case["question"])
        results.append(
            CaseResult(
                question=case["question"],
                answerable=case["answerable"],
                expected=case["expected"],
                retrieved=retrieved,
                cited=[a.ref for a in answer.citations],
                refused=answer.refused,
            )
        )
    return results


def render(results: list[CaseResult], summary: dict) -> str:
    pct = lambda x: f"{x:.0%}"  # noqa: E731
    lines = [
        "# Eval results",
        "",
        f"Run on {date.today().isoformat()} with `python -m br_law_assistant.evals.run`.",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| In-scope questions | {summary['answerable']} |",
        f"| Out-of-scope questions | {summary['out_of_scope']} |",
        f"| Retrieval hit rate (expected article retrieved) | {pct(summary['retrieval_hit_rate'])} |",
        f"| Answer accuracy (answer cites an expected article) | {pct(summary['answer_accuracy'])} |",
        f"| False refusals (in-scope question refused) | {pct(summary['false_refusal_rate'])} |",
        f"| Out-of-scope questions refused | {pct(summary['out_of_scope_refusal_rate'])} |",
        "",
        "| # | Question | Expected | Cited | Result |",
        "|---|---|---|---|---|",
    ]
    for i, r in enumerate(results, 1):
        expected = ", ".join(r.expected) or "refuse"
        cited = "refused" if r.refused else ", ".join(r.cited)
        lines.append(f"| {i} | {r.question} | {expected} | {cited} | {'pass' if r.correct else 'FAIL'} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    cases = [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines() if line.strip()]
    settings = load_settings()
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        results = evaluate(build_assistant(settings, conn), cases)
    summary = summarize(results)
    RESULTS.write_text(render(results, summary), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
