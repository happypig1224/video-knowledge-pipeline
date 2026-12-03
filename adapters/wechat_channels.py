from __future__ import annotations

import hashlib
import json
import os
import urllib.request
from pathlib import Path
from typing import Any

from models import MediaBundle, Platform


class WeChatChannelsAdapter:
    """微信视频号适配器：支持本地已解密 MP4 或对接本地 wx_channels_download 解密服务。"""

    def _request_proxy_download(self, api_url: str, video_url: str, work_dir: Path) -> dict[str, Any]:
        payload = json.dumps({"url": video_url, "output_dir": str(work_dir)}).encode("utf-8")
        req = urllib.request.Request(
            api_url,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def fetch(self, source: str, output_dir: Path | None = None) -> MediaBundle:
        local_path = Path(source)
        if local_path.exists() and local_path.is_file():
            work_dir = (output_dir or Path("output")) / local_path.stem
            work_dir.mkdir(parents=True, exist_ok=True)
            return MediaBundle(
                platform=Platform.WECHAT_CHANNELS,
                url=str(local_path.resolve()),
                title=local_path.stem,
                video_path=local_path,
                work_dir=work_dir,
            )

        api_url = os.getenv("WX_CHANNELS_API_URL", "").strip()
        slug = hashlib.md5(source.encode("utf-8")).hexdigest()[:10]
        work_dir = (output_dir or Path("output")) / f"wx_{slug}"
        work_dir.mkdir(parents=True, exist_ok=True)

        if api_url:
            try:
                data = self._request_proxy_download(api_url, source, work_dir)
                video_path = Path(data["video_path"])
                return MediaBundle(
                    platform=Platform.WECHAT_CHANNELS,
                    url=source,
                    title=data.get("title", f"wx_{slug}"),
                    author=data.get("author", ""),
                    video_path=video_path,
                    work_dir=work_dir,
                )
            except Exception:
                pass

        raise RuntimeError(
            "未能直接从微信视频号链接获取解密视频流。请通过本地代理抓包导出该视频的 MP4 后，直接传入本地 MP4 路径。"
        )
