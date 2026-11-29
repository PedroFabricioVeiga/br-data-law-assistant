from fastapi.testclient import TestClient

from br_law_assistant.api import create_app
from br_law_assistant.domain.models import Answer, Article, SearchHit

A7 = Article("lgpd", "7", "Art. 7º O tratamento...", "https://planalto/l13709.htm#art7")


class FakeAssistant:
    laws_seen: list = []

    def retrieve(self, question, laws=None):
        FakeAssistant.laws_seen.append(laws)
        return [SearchHit(A7, 0.81234)]

    def ask(self, question, laws=None):
        FakeAssistant.laws_seen.append(laws)
        if "França" in question:
            return Answer("Não encontrei base...", (), refused=True)
        return Answer("Pode, com consentimento [lgpd:art-7].", (A7,), refused=False)


client = TestClient(create_app(lambda: FakeAssistant()))


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_search_returns_ranked_articles_with_scores():
    body = client.post("/search", json={"question": "consentimento"}).json()
    assert body == {
        "results": [
            {"ref": "lgpd:art-7", "law_id": "lgpd", "article": "7", "score": 0.812,
             "text": "Art. 7º O tratamento...", "source_url": "https://planalto/l13709.htm#art7"}
        ]
    }


def test_ask_returns_answer_and_citations():
    body = client.post("/ask", json={"question": "Posso tratar dados?"}).json()
    assert body["refused"] is False
    assert body["answer"] == "Pode, com consentimento [lgpd:art-7]."
    assert body["citations"] == [{"ref": "lgpd:art-7", "source_url": "https://planalto/l13709.htm#art7"}]


def test_ask_reports_refusals():
    body = client.post("/ask", json={"question": "Qual é a capital da França?"}).json()
    assert body["refused"] is True and body["citations"] == []


def test_rejects_empty_or_huge_questions():
    assert client.post("/ask", json={"question": "  "}).status_code == 422
    assert client.post("/ask", json={"question": "x" * 1001}).status_code == 422


def test_routes_are_also_served_under_api_prefix():
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.post("/api/ask", json={"question": "Posso tratar dados?"}).json()["refused"] is False


def test_laws_filter_is_passed_through_and_validated():
    FakeAssistant.laws_seen.clear()
    client.post("/api/search", json={"question": "dados", "laws": ["lgpd", "lai"]})
    client.post("/api/ask", json={"question": "dados"})
    assert FakeAssistant.laws_seen == [["lgpd", "lai"], None]
    assert client.post("/api/ask", json={"question": "dados", "laws": ["codigo-penal"]}).status_code == 422


def test_serves_the_built_frontend_when_present(tmp_path):
    (tmp_path / "index.html").write_text("<h1>chat</h1>", encoding="utf-8")
    ui = TestClient(create_app(lambda: FakeAssistant(), static_dir=tmp_path))
    assert ui.get("/").text == "<h1>chat</h1>"
    assert ui.get("/api/health").json() == {"status": "ok"}
