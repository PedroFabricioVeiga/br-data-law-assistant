from br_law_assistant.domain.assistant import REFUSAL, LawAssistant
from br_law_assistant.domain.models import Article, SearchHit

A7 = Article("lgpd", "7", "Art. 7º O tratamento de dados pessoais somente poderá ser realizado...", "u#art7")
A11 = Article("lgpd", "11", "Art. 11. O tratamento de dados pessoais sensíveis...", "u#art11")
LAI = Article("lai", "1", "Art. 1º Esta Lei dispõe sobre procedimentos...", "v#art1")


class FakeEmbedder:
    def embed_query(self, text):
        return [0.0]


class FakeStore:
    def __init__(self, hits):
        self.hits = hits
        self.law_filters = []

    def search(self, vector, k, law_ids=None):
        self.law_filters.append(law_ids)
        return [h for h in self.hits if not law_ids or h.article.law_id in law_ids][:k]


class FakeGenerator:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def generate(self, system, prompt):
        self.prompts.append((system, prompt))
        return self.reply


def assistant(hits, reply):
    gen = FakeGenerator(reply)
    return LawAssistant(FakeEmbedder(), FakeStore(hits), gen, k=5, min_score=0.62), gen


def test_refuses_without_calling_the_model_when_nothing_is_relevant():
    bot, gen = assistant([SearchHit(LAI, 0.55)], "irrelevant")
    answer = bot.ask("Qual é a capital da França?")
    assert answer.refused and answer.text == REFUSAL and answer.citations == ()
    assert gen.prompts == []


def test_answers_with_citations_from_retrieved_articles():
    bot, gen = assistant(
        [SearchHit(A7, 0.80), SearchHit(A11, 0.76)],
        "O tratamento exige uma base legal, como o consentimento [lgpd:art-7]. Dados sensíveis têm regras próprias [lgpd:art-11].",
    )
    answer = bot.ask("Quando posso tratar dados?")
    assert not answer.refused
    assert [a.ref for a in answer.citations] == ["lgpd:art-7", "lgpd:art-11"]


def test_prompt_contains_only_relevant_articles_and_the_question():
    bot, gen = assistant([SearchHit(A7, 0.80), SearchHit(LAI, 0.50)], "x [lgpd:art-7]")
    bot.ask("Quando posso tratar dados?")
    system, prompt = gen.prompts[0]
    assert "[lgpd:art-7]" in prompt and A7.text in prompt
    assert LAI.text not in prompt
    assert "Quando posso tratar dados?" in prompt
    assert "NAO_SEI" in system


def test_model_saying_it_does_not_know_becomes_a_refusal():
    bot, _ = assistant([SearchHit(A7, 0.80)], "NAO_SEI")
    assert bot.ask("pergunta").refused


def test_guardrail_rejects_citations_to_articles_not_retrieved():
    bot, _ = assistant([SearchHit(A7, 0.80)], "Segundo [lgpd:art-7] e [lgpd:art-99], sim.")
    answer = bot.ask("pergunta")
    assert answer.refused and answer.text == REFUSAL


def test_guardrail_rejects_answers_without_citations():
    bot, _ = assistant([SearchHit(A7, 0.80)], "Sim, pode.")
    assert bot.ask("pergunta").refused


def test_citations_with_paragraph_or_several_refs_in_one_bracket_count():
    # Real model outputs seen in the parity eval: "[lai:art-16, § 1º]" and "[a, b]".
    lai14, lai16 = Article("lai", "14", "Art. 14 ...", "v#art14"), Article("lai", "16", "Art. 16 ...", "v#art16")
    bot, _ = assistant(
        [SearchHit(lai14, 0.75), SearchHit(lai16, 0.74)],
        "Cabe recurso [lai:art-16, § 1º]. Também [lai:art-14, lai:art-16].",
    )
    answer = bot.ask("pergunta")
    assert not answer.refused
    assert [a.ref for a in answer.citations] == ["lai:art-16", "lai:art-14"]


def test_paragraph_style_citation_of_an_unretrieved_article_is_still_rejected():
    bot, _ = assistant([SearchHit(A7, 0.80)], "Ver [lgpd:art-7] e [lgpd:art-99, § 2º].")
    assert bot.ask("pergunta").refused


def test_laws_filter_reaches_the_store_and_limits_the_context():
    store = FakeStore([SearchHit(A7, 0.80), SearchHit(LAI, 0.79)])
    gen = FakeGenerator("Ver [lai:art-1].")
    bot = LawAssistant(FakeEmbedder(), store, gen, k=5, min_score=0.62)
    answer = bot.ask("pergunta", laws=["lai"])
    assert store.law_filters == [["lai"]]
    assert A7.text not in gen.prompts[0][1] and not answer.refused
