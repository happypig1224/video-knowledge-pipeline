from __future__ import annotations

from models import MediaBundle, RawTranscript


def extract_transcript(media: MediaBundle) -> RawTranscript:
    """
    第2层：多模态原稿提取
    1. 字幕优先 -> 2. 降级 ASR -> 3. 关键帧 OCR -> 4. 时间轴合并分段
    """
    raise NotImplementedError("TODO: 实现 extract_transcript 流水线")
