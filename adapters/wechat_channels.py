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

        # 降级扫描 wx_video_download 默认下载目录中最新的 MP4 文件
        dl_dir = Path(os.getenv("WX_CHANNELS_DOWNLOAD_DIR", str(Path.home() / "Downloads")))
        mp4_files = sorted(dl_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True) if dl_dir.exists() else []
        if mp4_files:
            latest = mp4_files[0]
            return MediaBundle(
                platform=Platform.WECHAT_CHANNELS,
                url=source,
                title=latest.stem,
                video_path=latest,
                work_dir=work_dir,
            )

        raise RuntimeError(
            f"未在 {dl_dir} 找到已解密的视频号 MP4。请先在微信 PC 端打开该视频，待 wx_video_download 自动下载后再重试。"
        )
