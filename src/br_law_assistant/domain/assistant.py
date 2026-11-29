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

from br_law_assistant.domain.models import Answer, SearchHit
from br_law_assistant.domain.ports import ArticleStore, Embedder, Generator

REFUSAL = (
    "Não encontrei base nas leis consultadas (LGPD, Lei de Acesso à Informação e "
    "Marco Civil da Internet) para responder com segurança."
)
DONT_KNOW = "NAO_SEI"
CITATION = re.compile(r"\[([a-z-]+:art-[0-9A-Z-]+)\]")

SYSTEM = f"""Você é um assistente sobre a LGPD, a Lei de Acesso à Informação (LAI) e o Marco Civil da Internet.
Regras:
- Responda em português, usando SOMENTE os artigos fornecidos no contexto.
- Cite cada afirmação com a referência do artigo entre colchetes, exatamente como aparece no contexto, por exemplo [lgpd:art-7].
- Nunca cite artigos que não estejam no contexto e não invente conteúdo.
- Se os artigos fornecidos não respondem à pergunta, responda exatamente: {DONT_KNOW}"""


class LawAssistant:
    def __init__(self, embedder: Embedder, store: ArticleStore, generator: Generator, k: int = 5, min_score: float = 0.62):
        self._embedder = embedder
        self._store = store
        self._generator = generator
        self._k = k
        self._min_score = min_score

    def retrieve(self, question: str) -> list[SearchHit]:
        hits = self._store.search(self._embedder.embed_query(question), self._k)
        return [h for h in hits if h.score >= self._min_score]

    def ask(self, question: str) -> Answer:
        hits = self.retrieve(question)
        if not hits:
            return Answer(REFUSAL, (), refused=True)

        context = "\n\n".join(f"[{h.article.ref}]\n{h.article.text}" for h in hits)
        reply = self._generator.generate(SYSTEM, f"Contexto:\n{context}\n\nPergunta: {question}").strip()
        if reply == DONT_KNOW:
            return Answer(REFUSAL, (), refused=True)

        by_ref = {h.article.ref: h.article for h in hits}
        cited = list(dict.fromkeys(CITATION.findall(reply)))
        if not cited or any(ref not in by_ref for ref in cited):
            return Answer(REFUSAL, (), refused=True)
        return Answer(reply, tuple(by_ref[ref] for ref in cited), refused=False)
