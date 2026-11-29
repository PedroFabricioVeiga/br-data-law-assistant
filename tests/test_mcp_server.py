import pytest
from mcp import Client

from br_law_assistant.domain.models import Answer, Article, SearchHit
from br_law_assistant.mcp_server import create_mcp_server

A7 = Article("lgpd", "7", "Art. 7º O tratamento...", "https://planalto/l13709.htm#art7")


class FakeAssistant:
    def retrieve(self, question):
        return [SearchHit(A7, 0.8)]

    def ask(self, question):
        return Answer("Com consentimento [lgpd:art-7].", (A7,), refused=False)


@pytest.fixture
def server():
    return create_mcp_server(lambda: FakeAssistant())


@pytest.mark.anyio
async def test_lists_both_tools(server):
    async with Client(server) as client:
        names = {t.name for t in (await client.list_tools()).tools}
    assert names == {"search_law", "ask_law"}


@pytest.mark.anyio
async def test_search_law_returns_articles(server):
    async with Client(server) as client:
        result = await client.call_tool("search_law", {"question": "consentimento"})
    assert result.structured_content["results"][0]["ref"] == "lgpd:art-7"


@pytest.mark.anyio
async def test_ask_law_returns_grounded_answer(server):
    async with Client(server) as client:
        result = await client.call_tool("ask_law", {"question": "Posso tratar dados?"})
    assert result.structured_content == {
        "answer": "Com consentimento [lgpd:art-7].",
        "refused": False,
        "citations": [{"ref": "lgpd:art-7", "source_url": "https://planalto/l13709.htm#art7"}],
    }
