from __future__ import annotations

from pathlib import Path

from models import MediaBundle, Platform


class WeChatChannelsAdapter:
    """微信视频号适配器：支持本地已解密 MP4 文件直接接入，预留代理/MCP 服务扩展点。"""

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

        raise NotImplementedError(
            "微信视频号网页链接需配合本地解密代理（如 wx_channels_download）导出 MP4 后传入本地文件路径。"
        )
