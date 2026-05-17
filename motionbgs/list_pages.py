from __future__ import annotations

from urllib.parse import urljoin, urlparse

from parsel import Selector

from motionbgs.models import ListPageResult


def _is_detail_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.netloc != "motionbgs.com":
        return False

    normalized_path = parsed.path.rstrip("/") or "/"
    if normalized_path == "/":
        return False

    blocked_paths = {
        "/4k",
        "/mobile",
        "/gifs",
    }
    if normalized_path in blocked_paths:
        return False

    blocked_prefixes = (
        "/tag:",
        "/dl/",
        "/page/",
    )
    if normalized_path.startswith(blocked_prefixes):
        return False

    return normalized_path.count("/") == 1


def parse_list_page(page_url: str, html: str) -> ListPageResult:
    selector = Selector(text=html)
    seen: set[str] = set()
    detail_urls: list[str] = []

    for href in selector.css("a[href]::attr(href)").getall():
        absolute_url = urljoin(page_url, href)
        if _is_detail_url(absolute_url) and absolute_url not in seen:
            seen.add(absolute_url)
            detail_urls.append(absolute_url)

    next_page_href = selector.xpath("//a[normalize-space()='Next']/@href").get()
    next_page_url = urljoin(page_url, next_page_href) if next_page_href else None
    return ListPageResult(detail_urls=detail_urls, next_page_url=next_page_url)
