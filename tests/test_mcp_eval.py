import pytest
from mcp import Client

from br_law_assistant.domain.models import Answer, Article, SearchHit
from br_law_assistant.evals.mcp_run import agreement, evaluate
from br_law_assistant.evals.scoring import CaseResult
from br_law_assistant.mcp_server import create_mcp_server

A7 = Article("lgpd", "7", "Art. 7º ...", "u#art7")


class FakeAssistant:
    def retrieve(self, question):
        return [SearchHit(A7, 0.8)]

    def ask(self, question):
        if "França" in question:
            return Answer("recusa", (), refused=True)
        return Answer("Pode [lgpd:art-7].", (A7,), refused=False)


CASES = [
    {"question": "Quando posso tratar dados?", "expected": ["lgpd:art-7"], "answerable": True},
    {"question": "Qual é a capital da França?", "expected": [], "answerable": False},
]


@pytest.mark.anyio
async def test_evaluate_scores_any_mcp_server_through_its_tools():
    async with Client(create_mcp_server(lambda: FakeAssistant())) as client:
        results = await evaluate(client, CASES)
    assert [(r.retrieved, r.cited, r.refused, r.correct) for r in results] == [
        (["lgpd:art-7"], ["lgpd:art-7"], False, True),
        (["lgpd:art-7"], [], True, True),
    ]


def test_agreement_counts_cases_where_both_servers_behave_the_same():
    a = [CaseResult("q1", True, ["x"], ["x"], ["x"], False), CaseResult("q2", False, [], [], [], True)]
    b = [CaseResult("q1", True, ["x"], ["x"], ["x"], False), CaseResult("q2", False, [], [], ["y"], False)]
    assert agreement(a, b) == {"same_outcome": 1, "same_citations": 1, "total": 2}
