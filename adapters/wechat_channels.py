from __future__ import annotations

from pathlib import Path

from models import MediaBundle, Platform


class WeChatChannelsAdapter:
    def match(self, url: str) -> bool:
        return "channels.weixin.qq.com" in url or "finder" in url

    def fetch(self, url: str, output_dir: Path | None = None) -> MediaBundle:
        raise NotImplementedError("TODO: 实现微信视频号解密下载与音频提取")
