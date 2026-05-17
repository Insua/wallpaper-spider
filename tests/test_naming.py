from motionbgs.naming import normalize_server_filename, uniquify_filename


def test_normalize_server_filename_removes_resolution_suffix() -> None:
    assert (
        normalize_server_filename("yuta-okkotsu-curse-spirit.3840x2160.mp4")
        == "yuta-okkotsu-curse-spirit.mp4"
    )


def test_normalize_server_filename_sanitizes_invalid_characters() -> None:
    assert normalize_server_filename('bad:name?.3840x2160.mp4') == "bad-name-.mp4"


def test_uniquify_filename_adds_download_id_on_collision() -> None:
    existing = {"yuta-okkotsu-curse-spirit.mp4"}

    assert (
        uniquify_filename("yuta-okkotsu-curse-spirit.mp4", "9450", existing)
        == "yuta-okkotsu-curse-spirit-9450.mp4"
    )
