from __future__ import annotations

import hashlib
import json
import os
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

from models import MediaBundle, Platform


class WeChatChannelsAdapter:
    """微信视频号适配器：支持本地 MP4、wx-downloader（元宝通道）及本地代理服务。"""

    def _download_with_wx_downloader(self, video_url: str, work_dir: Path) -> MediaBundle:
        cmd = [
            "wx-downloader",
            "download",
            "--output",
            str(work_dir),
            "--no-login",
            "--json",
            video_url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            err_msg = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                f"wx-downloader 下载失败（若未登录元宝，请先在终端执行 `wx-downloader login` 扫码登录）: {err_msg}"
            )

        mp4_files = sorted(work_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not mp4_files:
            raise RuntimeError("wx-downloader 执行成功但未在工作目录生成 MP4 文件。")

        video_path = mp4_files[0]
        return MediaBundle(
            platform=Platform.WECHAT_CHANNELS,
            url=video_url,
            title=video_path.stem,
            video_path=video_path,
            work_dir=work_dir,
        )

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

        slug = hashlib.md5(source.encode("utf-8")).hexdigest()[:10]
        work_dir = (output_dir or Path("output")) / f"wx_{slug}"
        work_dir.mkdir(parents=True, exist_ok=True)

        # 优先使用 wx-downloader（元宝通道）直接通过短链下载无水印 MP4
        return self._download_with_wx_downloader(source, work_dir)
