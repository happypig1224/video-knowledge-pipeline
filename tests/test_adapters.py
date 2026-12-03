from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from adapters import BilibiliAdapter, WeChatChannelsAdapter, get_adapter
from models import MediaBundle, Platform


def test_get_adapter_routing():
    assert isinstance(get_adapter("https://www.bilibili.com/video/BV1U7j7zQEeQ"), BilibiliAdapter)
    assert isinstance(get_adapter("https://channels.weixin.qq.com/web/pages/feed?id=123"), WeChatChannelsAdapter)
    with pytest.raises(ValueError):
        get_adapter("https://example.com/unknown")


def test_bilibili_adapter_prefers_direct_subtitle_and_skips_download(tmp_path: Path):
    adapter = BilibiliAdapter()

    mock_view = {
        "data": {
            "title": "测试视频标题",
            "owner": {"name": "测试UP主"},
            "duration": 125,
            "pages": [{"cid": 998877, "page": 1}],
        }
    }
    mock_player = {
        "data": {
            "subtitle": {
                "subtitles": [
                    {"lan": "zh-CN", "subtitle_url": "//aisubtitle.hdslb.com/bfs/subtitle/1.json"}
                ]
            }
        }
    }
    mock_sub_body = {
        "body": [
            {"from": 0.0, "to": 3.5, "content": "大家好，今天讲 Tool Calling"},
            {"from": 3.5, "to": 7.0, "content": "配合 json_repair 使用"},
        ]
    }

    with (
        patch.object(adapter, "_fetch_json", side_effect=[mock_view, mock_player, mock_sub_body]),
        patch.object(adapter, "_download_with_ytdlp") as mock_dl,
    ):
        bundle = adapter.fetch("https://www.bilibili.com/video/BV1U7j7zQEeQ?p=1", output_dir=tmp_path)

    mock_dl.assert_not_called()
    assert bundle.platform == Platform.BILIBILI
    assert bundle.title == "测试视频标题"
    assert bundle.author == "测试UP主"
    assert len(bundle.raw_subtitles) == 2
    assert bundle.raw_subtitles[0].text == "大家好，今天讲 Tool Calling"


def test_bilibili_adapter_falls_back_to_ytdlp_when_no_subtitle(tmp_path: Path):
    adapter = BilibiliAdapter()
    fake_audio = tmp_path / "audio.mp3"
    fake_audio.write_bytes(b"fake")

    mock_view = {
        "data": {
            "title": "无字幕视频",
            "owner": {"name": "UP"},
            "duration": 60,
            "pages": [{"cid": 112233, "page": 1}],
        }
    }
    mock_player = {"data": {"subtitle": {"subtitles": []}}}

    with (
        patch.object(adapter, "_fetch_json", side_effect=[mock_view, mock_player]),
        patch.object(adapter, "_download_with_ytdlp", return_value=fake_audio) as mock_dl,
    ):
        bundle = adapter.fetch("https://www.bilibili.com/video/BV1xx411c7mD", output_dir=tmp_path)

    mock_dl.assert_called_once()
    assert bundle.audio_path == fake_audio
    assert bundle.raw_subtitles == []


def test_wechat_channels_adapter_handles_local_file(tmp_path: Path):
    local_mp4 = tmp_path / "channels_demo.mp4"
    local_mp4.write_bytes(b"mp4data")

    adapter = WeChatChannelsAdapter()
    bundle = adapter.fetch(str(local_mp4), output_dir=tmp_path)

    assert bundle.platform == Platform.WECHAT_CHANNELS
    assert bundle.video_path == local_mp4
    assert bundle.title == "channels_demo"


def test_wechat_channels_adapter_calls_proxy_service_for_url(tmp_path: Path):
    decrypted_mp4 = tmp_path / "wx_demo.mp4"
    decrypted_mp4.write_bytes(b"mp4data")

    adapter = WeChatChannelsAdapter()
    expected_bundle = MediaBundle(
        platform=Platform.WECHAT_CHANNELS,
        url="https://channels.weixin.qq.com/web/pages/feed?id=123",
        title="视频号测试",
        video_path=decrypted_mp4,
        work_dir=tmp_path,
    )
    with patch.object(adapter, "_download_with_wx_downloader", return_value=expected_bundle) as mock_dl:
        bundle = adapter.fetch("https://channels.weixin.qq.com/web/pages/feed?id=123", output_dir=tmp_path)

    mock_dl.assert_called_once()
    assert bundle.platform == Platform.WECHAT_CHANNELS
    assert bundle.title == "视频号测试"
    assert bundle.video_path == decrypted_mp4
