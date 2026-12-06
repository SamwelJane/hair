import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.integrations import cloudinary_client


def test_product_video_is_trimmed_and_normalized_to_mp4(monkeypatch):
    commands = []
    monkeypatch.setitem(
        sys.modules, "imageio_ffmpeg", SimpleNamespace(get_ffmpeg_exe=lambda: "ffmpeg")
    )

    def fake_run(command, **kwargs):
        commands.append(command)
        Path(command[-1]).write_bytes(b"trimmed-mp4")

    monkeypatch.setattr(cloudinary_client.subprocess, "run", fake_run)
    source = b"\x00\x00\x00\x18ftypisomfake-long-video"

    assert cloudinary_client._trim_product_video(source) == b"trimmed-mp4"
    assert commands[0][commands[0].index("-t") + 1] == "6"
    assert commands[0][-1].endswith("product-video.mp4")


def test_product_video_rejects_unsupported_formats():
    with pytest.raises(cloudinary_client.InvalidVideoError, match="MP4 or WebM"):
        cloudinary_client._trim_product_video(b"not a video")
