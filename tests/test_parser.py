from pathlib import Path

from br_law_assistant.domain.models import Law
from br_law_assistant.ingestion.parser import parse_articles

FIXTURE = Path(__file__).parent / "fixtures" / "sample_law.htm"
LAW = Law(id="sample", name="Lei de Exemplo", number="99.999/2020", url="https://example.gov.br/l99999.htm")


def parse():
    return parse_articles(FIXTURE.read_text(encoding="utf-8"), LAW)


def test_splits_law_into_articles_in_order():
    assert [a.number for a in parse()] == ["1", "2", "55-A", "57", "59", "65"]


def test_article_keeps_its_paragraphs_and_items():
    art2 = parse()[1]
    assert art2.text == (
        "Art. 2º A disciplina tem como fundamentos: "
        "I - o respeito à privacidade; "
        "II - a autodeterminação informativa;"
    )


def test_drops_revoked_struck_through_text():
    texts = " ".join(a.text for a in parse())
    assert "revogado" not in texts
    assert all(a.number != "56" for a in parse())


def test_drops_amendment_notes_and_headings():
    texts = " ".join(a.text for a in parse())
    assert "Redação dada" not in texts
    assert "Incluído pela" not in texts
    assert "CAPÍTULO" not in texts
    assert "Dos Requisitos" not in texts


def test_stops_before_signature():
    last = parse()[-1]
    assert last.text == "Art. 65. Esta Lei entra em vigor na data de sua publicação."


def test_articles_carry_law_and_source():
    art1 = parse()[0]
    assert art1.law_id == "sample"
    assert art1.source_url == "https://example.gov.br/l99999.htm#art1"
    assert art1.text.endswith("As normas gerais são de interesse nacional.")


def test_drops_text_struck_through_by_inline_style():
    texts = " ".join(a.text for a in parse())
    assert "Versão antiga" not in texts


def test_repairs_article_number_split_by_a_space():
    art57 = [a for a in parse() if a.number == "57"][0]
    assert art57.text == "Art. 57. A ANPD fiscalizará o cumprimento desta Lei."


def test_skips_vetoed_articles():
    assert all(a.number != "58" for a in parse())


def test_drops_amendment_note_with_non_breaking_space():
    art59 = [a for a in parse() if a.number == "59"][0]
    assert art59.text == "Art. 59. Regra com nota."
