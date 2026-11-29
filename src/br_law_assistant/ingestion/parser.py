"""Parse the official Planalto HTML of a Brazilian law into articles.

The official pages keep revoked text in place but struck through (<strike>),
and append amendment notes such as "(Redação dada pela Lei nº ...)". Neither
is current law, so both are removed before splitting into articles.
"""

import re

from bs4 import BeautifulSoup

from br_law_assistant.domain.models import Article, Law

ARTICLE_START = re.compile(r"^Art\.\s*(\d+(?:-[A-Z])?)\s*[ºo°]?\s*\.?\s")
AMENDMENT_NOTE = re.compile(
    r"\((?:Redação dada|Incluíd[oa]|Revogad[oa]|Vide|Vigência|Regulamento|Produção de efeitos)[^)]*\)"
)
HEADING = re.compile(r"^(CAPÍTULO|TÍTULO|SEÇÃO|Seção|Subseção|SUBSEÇÃO|LIVRO)\b")
SIGNATURE = re.compile(r"^Brasília,")
SPLIT_NUMBER = re.compile(r"^(Art\.\s*\d+)\s+(\d)")
VETOED = re.compile(r"^Art\.\s*\S+\s*\(VETADO\)\.?$")
STRUCK_STYLE = re.compile(r"line-through", re.IGNORECASE)


def _clean(text: str) -> str:
    # Normalize whitespace first: notes often contain &nbsp; between words.
    text = " ".join(text.split())
    text = AMENDMENT_NOTE.sub("", text)
    text = " ".join(text.split())
    # Typos in the official HTML such as "Art. 5 7." for article 57.
    return SPLIT_NUMBER.sub(r"\1\2", text)


def _is_heading(text: str) -> bool:
    if HEADING.match(text):
        return True
    # Section titles ("Dos Requisitos", "DISPOSIÇÕES FINAIS") are short and
    # carry no closing punctuation; article bodies always do.
    return len(text) < 100 and not re.search(r"[.;:]$", text)


def _anchor(number: str) -> str:
    return "art" + number.lower().replace("-", "")


def parse_articles(html: str, law: Law) -> list[Article]:
    soup = BeautifulSoup(html, "html.parser")
    for revoked in soup.find_all(["strike", "s", "del"]):
        revoked.decompose()
    # Some revoked versions are struck through with inline CSS instead.
    for revoked in soup.find_all(style=STRUCK_STYLE):
        revoked.decompose()

    articles: list[Article] = []
    number: str | None = None
    parts: list[str] = []

    def flush() -> None:
        if number is not None and parts and not VETOED.match(" ".join(parts)):
            articles.append(
                Article(
                    law_id=law.id,
                    number=number,
                    text=" ".join(parts),
                    source_url=f"{law.url}#{_anchor(number)}",
                )
            )

    for paragraph in soup.find_all("p"):
        text = _clean(paragraph.get_text(" "))
        if not text:
            continue
        if SIGNATURE.match(text):
            break
        start = ARTICLE_START.match(text)
        if start:
            flush()
            number, parts = start.group(1), [text]
        elif number is not None and not _is_heading(text):
            parts.append(text)
    flush()
    return articles
