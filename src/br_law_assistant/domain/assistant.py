"""Grounded question answering over the law corpus.

Guardrails, in order:
1. Retrieval threshold: if no article scores above `min_score`, refuse without
   calling the model (out-of-scope questions score ~0.55, real ones >0.70).
2. The model may only use the provided articles and must cite each claim as
   [law:art-N], or reply NAO_SEI.
3. The answer is rejected (fail closed) when it cites an article that was not
   retrieved, or cites nothing at all.
"""

import re
from collections.abc import Sequence
from importlib.resources import files

from br_law_assistant.domain.models import Answer, SearchHit
from br_law_assistant.domain.ports import ArticleStore, Embedder, Generator

# Prompts live in package data so the Rust server compiles the very same text.
_PROMPTS = files("br_law_assistant").joinpath("prompts")
REFUSAL = _PROMPTS.joinpath("refusal.txt").read_text(encoding="utf-8")
SYSTEM = _PROMPTS.joinpath("system.txt").read_text(encoding="utf-8")
DONT_KNOW = "NAO_SEI"
# A citation is any [..] containing article refs; the model sometimes adds the
# paragraph ("[lai:art-16, § 1º]") or groups refs ("[lai:art-14, lai:art-16]").
BRACKET = re.compile(r"\[([^\[\]]+)\]")
REF = re.compile(r"[a-z][a-z-]*:art-\d+(?:-[A-Z])?")


class LawAssistant:
    def __init__(self, embedder: Embedder, store: ArticleStore, generator: Generator, k: int = 5, min_score: float = 0.62):
        self._embedder = embedder
        self._store = store
        self._generator = generator
        self._k = k
        self._min_score = min_score

    def retrieve(self, question: str, laws: Sequence[str] | None = None) -> list[SearchHit]:
        hits = self._store.search(self._embedder.embed_query(question), self._k, law_ids=laws)
        return [h for h in hits if h.score >= self._min_score]

    def ask(self, question: str, laws: Sequence[str] | None = None) -> Answer:
        hits = self.retrieve(question, laws)
        if not hits:
            return Answer(REFUSAL, (), refused=True)

        context = "\n\n".join(f"[{h.article.ref}]\n{h.article.text}" for h in hits)
        reply = self._generator.generate(SYSTEM, f"Contexto:\n{context}\n\nPergunta: {question}").strip()
        if reply == DONT_KNOW:
            return Answer(REFUSAL, (), refused=True)

        by_ref = {h.article.ref: h.article for h in hits}
        cited = list(dict.fromkeys(ref for group in BRACKET.findall(reply) for ref in REF.findall(group)))
        if not cited or any(ref not in by_ref for ref in cited):
            return Answer(REFUSAL, (), refused=True)
        return Answer(reply, tuple(by_ref[ref] for ref in cited), refused=False)
