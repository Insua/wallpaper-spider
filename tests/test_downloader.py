import hashlib
from pathlib import Path

import httpx

from motionbgs.downloader import download_mp4


def test_download_mp4_streams_file_and_normalizes_name(tmp_path: Path) -> None:
    body = b"video-bytes"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["referer"] == "https://motionbgs.com/"
        return httpx.Response(
            200,
            headers={
                "content-type": "video/mp4",
                "content-disposition": 'attachment; filename="yuta-okkotsu-curse-spirit.3840x2160.mp4"',
            },
            content=body,
        )

    client = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"referer": "https://motionbgs.com/"},
    )

    result = download_mp4(
        client=client,
        download_url="https://motionbgs.com/dl/4k/9450/",
        output_dir=tmp_path / "anime",
        download_id="9450",
    )

    assert result.final_path.name == "yuta-okkotsu-curse-spirit.mp4"
    assert result.final_path.read_bytes() == body
    assert result.sha256 == hashlib.sha256(body).hexdigest()
    assert result.file_size == len(body)


def test_download_mp4_rejects_non_video_responses(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-type": "text/html"}, text="nope")

    client = httpx.Client(transport=httpx.MockTransport(handler))

    try:
        download_mp4(
            client=client,
            download_url="https://motionbgs.com/dl/4k/9450/",
            output_dir=tmp_path / "anime",
            download_id="9450",
        )
    except ValueError as error:
        assert "video/mp4" in str(error)
    else:
        raise AssertionError("expected ValueError")
