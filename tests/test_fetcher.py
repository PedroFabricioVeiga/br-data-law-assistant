import httpx

from br_law_assistant.domain.models import Law
from br_law_assistant.ingestion.fetcher import fetch_law_html

LAW = Law(id="x", name="X", number="1/2000", url="https://example.gov.br/l1.htm")


def client_returning(body: bytes, status: int = 200) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status, content=body)))


def test_decodes_windows_1252_pages():
    html = fetch_law_html(LAW, client_returning("Art. 1º Proteção de dados".encode("cp1252")))
    assert html == "Art. 1º Proteção de dados"


def test_raises_on_http_error():
    try:
        fetch_law_html(LAW, client_returning(b"", status=503))
    except httpx.HTTPStatusError:
        return
    raise AssertionError("expected HTTPStatusError")


def test_sends_browser_headers_because_planalto_resets_bot_clients():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(200, content=b"ok")

    fetch_law_html(LAW, httpx.Client(transport=httpx.MockTransport(handler)))
    assert seen["user-agent"].startswith("Mozilla/5.0")
    assert seen["accept-language"].startswith("pt-BR")
