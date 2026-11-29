"""Download a law page.

Planalto serves Windows-1252 without declaring it, and resets the connection
for clients that do not look like a browser, so browser headers are sent.
The pages are public and the site publishes no robots.txt.
"""

import httpx

from br_law_assistant.domain.models import Law

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9",
}


def fetch_law_html(law: Law, client: httpx.Client) -> str:
    response = client.get(law.url, headers=BROWSER_HEADERS, follow_redirects=True)
    response.raise_for_status()
    return response.content.decode("cp1252", errors="replace")
