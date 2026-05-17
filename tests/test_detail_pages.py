from motionbgs.detail_pages import parse_detail_page


DETAIL_HTML = """
<html>
  <body>
    <h1>Yuta Okkotsu Curse Spirit Live Wallpaper</h1>
    <a href="/tag:jujutsu-kaisen/">Jujutsu Kaisen</a>
    <a href="/tag:yuta/">Yuta</a>
    <a href="/tag:anime/">Anime</a>
    <a href="/dl/4k/9450/">4K Wallpaper (29.6Mb) 3840x2160 mp4 file</a>
    <a href="/dl/hd/9450/">HD Wallpaper</a>
  </body>
</html>
"""


MISSING_4K_HTML = """
<html>
  <body>
    <h1>No 4K Here</h1>
    <a href="/tag:anime/">Anime</a>
    <a href="/dl/hd/1234/">HD Wallpaper</a>
  </body>
</html>
"""


def test_parse_detail_page_extracts_title_tags_and_download_data() -> None:
    detail = parse_detail_page("https://motionbgs.com/yuta-okkotsu-curse-spirit", DETAIL_HTML)

    assert detail.detail_url == "https://motionbgs.com/yuta-okkotsu-curse-spirit"
    assert detail.title == "Yuta Okkotsu Curse Spirit Live Wallpaper"
    assert detail.tags == ("jujutsu-kaisen", "yuta", "anime")
    assert detail.download_url == "https://motionbgs.com/dl/4k/9450/"
    assert detail.download_id == "9450"


def test_parse_detail_page_returns_none_for_missing_4k_link() -> None:
    detail = parse_detail_page("https://motionbgs.com/no-4k", MISSING_4K_HTML)

    assert detail.download_url is None
    assert detail.download_id is None
