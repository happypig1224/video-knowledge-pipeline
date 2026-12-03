from __future__ import annotations

from pathlib import Path
from typing import Protocol

from models import MediaBundle


class VideoSourceAdapter(Protocol):
    def match(self, url: str) -> bool: ...
    def fetch(self, url: str, output_dir: Path | None = None) -> MediaBundle: ...


def get_adapter(url: str) -> VideoSourceAdapter:
    from adapters.bilibili import BilibiliAdapter
    from adapters.wechat_channels import WeChatChannelsAdapter

    for adapter in (BilibiliAdapter(), WeChatChannelsAdapter()):
        if adapter.match(url):
            return adapter
    raise ValueError(f"暂不支持的视频链接: {url}（当前仅支持 B站 / 微信视频号）")
