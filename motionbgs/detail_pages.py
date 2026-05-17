from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from parsel import Selector

from motionbgs.models import WallpaperDetail

DOWNLOAD_ID_RE = re.compile(r"/dl/4k/(\d+)/?")


def parse_detail_page(detail_url: str, html: str) -> WallpaperDetail:
    selector = Selector(text=html)
    title = (selector.css("h1::text").get() or "").strip()

    tags: list[str] = []
    seen: set[str] = set()
    for href in selector.css("a[href]::attr(href)").getall():
        absolute = urljoin(detail_url, href)
        parsed = urlparse(absolute)
        if parsed.netloc != "motionbgs.com" or not parsed.path.startswith("/tag:"):
            continue

        slug = parsed.path.strip("/").split("/")[0].removeprefix("tag:")
        if slug not in seen:
            seen.add(slug)
            tags.append(slug)

    download_href = selector.xpath("//a[contains(@href, '/dl/4k/')]/@href").get()
    download_url = urljoin(detail_url, download_href) if download_href else None

    download_id = None
    if download_url is not None:
        match = DOWNLOAD_ID_RE.search(download_url)
        if match:
            download_id = match.group(1)

    return WallpaperDetail(
        detail_url=detail_url,
        title=title,
        tags=tuple(tags),
        download_url=download_url,
        download_id=download_id,
    )
