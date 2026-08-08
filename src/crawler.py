"""Crawls a small set of pages on a single domain, starting from the homepage.

Kept intentionally simple: breadth-first traversal of same-domain links found
in <a href> tags, capped at MAX_PAGES so a proof-of-concept audit stays fast.
"""
from __future__ import annotations

from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

USER_AGENT = "RankByAI-Audit-Bot/1.0 (+https://rankbyai.local)"
MAX_PAGES = 8
TIMEOUT_SECONDS = 6


def _same_domain(base_netloc: str, link: str) -> bool:
    return urlparse(link).netloc in ("", base_netloc)


def crawl_site(start_url: str, max_pages: int = MAX_PAGES) -> list[dict]:
    """Breadth-first crawl of same-domain pages.

    Returns a list of {"url": str, "html": str} dicts, homepage first.
    Raises requests.RequestException if the homepage itself can't be fetched
    (that's the signal callers use to fall back to sample data).
    """
    base_netloc = urlparse(start_url).netloc
    to_visit = [start_url]
    visited: set[str] = set()
    pages: list[dict] = []
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    homepage_fetched = False
    while to_visit and len(pages) < max_pages:
        url = to_visit.pop(0)
        if url in visited:
            continue
        visited.add(url)

        try:
            response = session.get(url, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
        except requests.RequestException:
            if not homepage_fetched:
                raise
            continue

        homepage_fetched = True
        html = response.text
        pages.append({"url": url, "html": html})

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup.find_all("a", href=True):
            link = urljoin(url, tag["href"]).split("#")[0]
            if link not in visited and link not in to_visit and _same_domain(base_netloc, link):
                to_visit.append(link)

    return pages
