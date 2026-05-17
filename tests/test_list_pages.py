from motionbgs.list_pages import parse_list_page


LIST_HTML = """
<html>
  <body>
    <a href="/yuta-okkotsu-curse-spirit">Yuta Okkotsu Curse Spirit 4K</a>
    <a href="/mahoraga-wheel-of-adaptation">Mahoraga Wheel of Adaptation 4K</a>
    <a href="/tag:anime/2/">Next</a>
    <a href="/page/about">About</a>
  </body>
</html>
"""


def test_parse_list_page_extracts_detail_urls_and_next_page() -> None:
    result = parse_list_page("https://motionbgs.com/tag:anime/", LIST_HTML)

    assert result.detail_urls == [
        "https://motionbgs.com/yuta-okkotsu-curse-spirit",
        "https://motionbgs.com/mahoraga-wheel-of-adaptation",
    ]
    assert result.next_page_url == "https://motionbgs.com/tag:anime/2/"


def test_parse_list_page_deduplicates_detail_urls() -> None:
    html = LIST_HTML + '<a href="/yuta-okkotsu-curse-spirit">duplicate</a>'

    result = parse_list_page("https://motionbgs.com/tag:anime/", html)

    assert result.detail_urls == [
        "https://motionbgs.com/yuta-okkotsu-curse-spirit",
        "https://motionbgs.com/mahoraga-wheel-of-adaptation",
    ]


def test_parse_list_page_excludes_section_links_that_are_not_details() -> None:
    html = """
    <html>
      <body>
        <a href="/4k/">4K Wallpapers</a>
        <a href="/mobile/">Mobile</a>
        <a href="/gifs/">Gifs</a>
        <a href="/yuta-okkotsu-curse-spirit">Yuta Okkotsu Curse Spirit 4K</a>
      </body>
    </html>
    """

    result = parse_list_page("https://motionbgs.com/tag:anime/", html)

    assert result.detail_urls == ["https://motionbgs.com/yuta-okkotsu-curse-spirit"]
