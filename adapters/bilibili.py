from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from models import MediaBundle, Platform, SubtitleLine

YDL_RETRY_OPTS: dict[str, Any] = {
    "retries": 3,
    "fragment_retries": 3,
    "socket_timeout": 30,
}

_BV_RE = re.compile(r"(BV[0-9A-Za-z]+)")
_PAGE_RE = re.compile(r"[?&]p=(\d+)")


def _apply_bilibili_dm_patch() -> None:
    """为 yt-dlp B站 WBI 接口注入 dm_img_* 参数，规避 412 风控。"""
    try:
        from yt_dlp.extractor.bilibili import BilibiliBaseIE
    except ImportError:
        return

    if getattr(BilibiliBaseIE, "_dm_patched", False):
        return

    orig = BilibiliBaseIE._download_playinfo

    def _patched_download_playinfo(self: Any, *args: Any, **kwargs: Any) -> Any:
        query = kwargs.get("query")
        if isinstance(query, dict):
            query.setdefault("web_location", "1315873")
            query.setdefault("dm_img_list", "[]")
            query.setdefault("dm_img_str", "V2ViR0wgMS4wIChPcGVuR0wgRVMgMi4wIENocm9taXVtKQ")
            query.setdefault("dm_cover_img_str", "QU5HTEUgKEludGVsLCBJbnRlbChSKSBVSEQgR3JhcGhpY3Mp")
            query.setdefault("dm_img_inter", '{"ds":[],"wh":[0,0,0],"of":[0,0,0]}')
        return orig(self, *args, **kwargs)

    BilibiliBaseIE._download_playinfo = _patched_download_playinfo
    BilibiliBaseIE._dm_patched = True


class BilibiliAdapter:
    """B 站视频适配器：字幕优先直拉，无字幕时降级 yt-dlp 下载音频。"""

    def _fetch_json(self, url: str) -> dict[str, Any]:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.bilibili.com/",
        }
        sessdata = os.getenv("BILIBILI_SESSDATA", "")
        if sessdata:
            headers["Cookie"] = f"SESSDATA={sessdata}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _download_with_ytdlp(self, url: str, work_dir: Path) -> Path:
        import yt_dlp

        _apply_bilibili_dm_patch()
        out_tmpl = str(work_dir / "audio.%(ext)s")
        opts = {
            **YDL_RETRY_OPTS,
            "format": "bestaudio/best",
            "outtmpl": out_tmpl,
            "quiet": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        return work_dir / "audio.mp3"

    def fetch(self, url: str, output_dir: Path | None = None) -> MediaBundle:
        bv_match = _BV_RE.search(url)
        if not bv_match:
            raise ValueError(f"无法从链接中解析 B 站 BV 号: {url}")

        bvid = bv_match.group(1)
        page_match = _PAGE_RE.search(url)
        page = int(page_match.group(1)) if page_match else 1

        work_dir = (output_dir or Path("output")) / bvid
        work_dir.mkdir(parents=True, exist_ok=True)

        view_data = self._fetch_json(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}")["data"]
        title = view_data.get("title", bvid)
        author = view_data.get("owner", {}).get("name", "")
        duration = float(view_data.get("duration", 0.0))
        pages = view_data.get("pages", [])
        cid = pages[page - 1]["cid"] if 0 < page <= len(pages) else view_data.get("cid")

        subtitles: list[SubtitleLine] = []
        if cid:
            player_url = f"https://api.bilibili.com/x/player/wbi/v2?bvid={bvid}&cid={cid}"
            player_data = self._fetch_json(player_url).get("data", {})
            sub_list = player_data.get("subtitle", {}).get("subtitles", [])
            chosen = next((s for s in sub_list if "zh" in s.get("lan", "")), sub_list[0] if sub_list else None)
            if chosen and chosen.get("subtitle_url"):
                sub_url = chosen["subtitle_url"]
                if sub_url.startswith("//"):
                    sub_url = f"https:{sub_url}"
                sub_body = self._fetch_json(sub_url).get("body", [])
                subtitles = [
                    SubtitleLine(start=float(item["from"]), end=float(item["to"]), text=item["content"].strip())
                    for item in sub_body
                    if item.get("content", "").strip()
                ]

        audio_path = None if subtitles else self._download_with_ytdlp(url, work_dir)

        return MediaBundle(
            platform=Platform.BILIBILI,
            url=url,
            title=title,
            author=author,
            page=page,
            duration=duration,
            audio_path=audio_path,
            raw_subtitles=subtitles,
            work_dir=work_dir,
        )
