"""Build data/articles.jsonl from the official law pages.

Usage: python -m br_law_assistant.ingestion.build_corpus [output_path]
"""

import json
import sys
from dataclasses import asdict
from pathlib import Path

import httpx

from br_law_assistant.ingestion.fetcher import fetch_law_html
from br_law_assistant.ingestion.parser import parse_articles
from br_law_assistant.ingestion.sources import LAWS

DEFAULT_OUTPUT = Path("data/articles.jsonl")


def build(output: Path, client: httpx.Client) -> int:
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output.open("w", encoding="utf-8") as fh:
        for law in LAWS:
            for article in parse_articles(fetch_law_html(law, client), law):
                fh.write(json.dumps(asdict(article), ensure_ascii=False) + "\n")
                count += 1
    return count


def main() -> None:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUTPUT
    with httpx.Client(timeout=30) as client:
        count = build(output, client)
    print(f"Wrote {count} articles to {output}")


if __name__ == "__main__":
    main()
