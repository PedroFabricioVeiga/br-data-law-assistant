"""MCP server exposing the law assistant as tools for agents (stdio).

Run with: python -m br_law_assistant.mcp_server
"""

from collections.abc import Callable

from mcp.server import MCPServer

from br_law_assistant.domain.assistant import LawAssistant
from br_law_assistant.presenters import AnswerResult, SearchResult, present_answer, present_hits

INSTRUCTIONS = (
    "Tools over Brazilian data-governance laws: LGPD (Lei 13.709/2018), "
    "Lei de Acesso à Informação (Lei 12.527/2011) and Marco Civil da Internet (Lei 12.965/2014). "
    "Ask in Portuguese. Answers cite articles as [law:art-N] and refuse when the laws do not cover the question."
)


def create_mcp_server(assistant_provider: Callable[[], LawAssistant]) -> MCPServer:
    server = MCPServer("br-data-law-assistant", instructions=INSTRUCTIONS)

    @server.tool(
        description="Find the articles most related to a question, with similarity scores and official links."
    )
    def search_law(question: str) -> SearchResult:
        return present_hits(assistant_provider().retrieve(question))

    @server.tool(
        description="Answer a question using only the retrieved articles, with citations, or refuse."
    )
    def ask_law(question: str) -> AnswerResult:
        return present_answer(assistant_provider().ask(question))

    return server


def main() -> None:
    import psycopg

    from br_law_assistant.bootstrap import build_assistant
    from br_law_assistant.config import load_settings

    settings = load_settings()
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        assistant = build_assistant(settings, conn)
        create_mcp_server(lambda: assistant).run("stdio")


if __name__ == "__main__":
    main()
