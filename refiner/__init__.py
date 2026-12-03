from __future__ import annotations

from models import RawTranscript, RefinedTranscript


def refine_transcript(raw: RawTranscript) -> RefinedTranscript:
    """
    第3层：Agent 精炼
    1. 广告过滤 -> 2. 专名识别 -> 3. 联网搜索权威文档复核 -> 4. 智能纠错
    """
    raise NotImplementedError("TODO: 实现 refine_transcript Agent 流程")
