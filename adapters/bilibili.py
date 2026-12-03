from __future__ import annotations

from pathlib import Path

from models import MediaBundle, Platform


class BilibiliAdapter:
    def match(self, url: str) -> bool:
        return "bilibili.com" in url or "b23.tv" in url

    def fetch(self, url: str, output_dir: Path | None = None) -> MediaBundle:
        raise NotImplementedError("TODO: 实现 B站字幕/音频拉取")
