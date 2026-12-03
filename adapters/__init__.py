from __future__ import annotations

from pathlib import Path

from adapters.bilibili import BilibiliAdapter
from adapters.wechat_channels import WeChatChannelsAdapter


def get_adapter(url_or_path: str) -> BilibiliAdapter | WeChatChannelsAdapter:
    """根据输入链接或本地路径路由到对应的平台适配器。"""
    lower = url_or_path.lower()
    if "bilibili.com" in lower or "b23.tv" in lower:
        return BilibiliAdapter()
    if "weixin.qq.com" in lower or "channels" in lower or Path(url_or_path).exists():
        return WeChatChannelsAdapter()
    raise ValueError(f"暂不支持的视频来源: {url_or_path}")


__all__ = ["BilibiliAdapter", "WeChatChannelsAdapter", "get_adapter"]
