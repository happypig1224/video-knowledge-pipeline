from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from models import RawTranscript, TranscriptSegment
from refiner import refine_transcript, validate_correction_batch


def test_validate_correction_batch_passes_valid_edits():
    orig = {"1": "今天我们讲一下 tool calling 机制", "2": "配合 jason repair 使用"}
    corr = {"1": "今天我们讲一下 Tool Calling 机制", "2": "配合 json_repair 使用"}
    validate_correction_batch(orig, corr, min_ratio=0.7)


def test_validate_correction_batch_rejects_missing_keys_or_hallucination():
    orig = {"1": "今天我们讲一下 tool calling 机制", "2": "配合 jason repair 使用"}

    with pytest.raises(ValueError, match="键集合不一致"):
        validate_correction_batch(orig, {"1": "今天我们讲一下 Tool Calling 机制"})

    with pytest.raises(ValueError, match="相似度过低"):
        validate_correction_batch(
            orig,
            {"1": "完全无关的一段全新编造的话", "2": "配合 json_repair 使用"},
            min_ratio=0.7,
        )


def test_refine_transcript_filters_ads_and_verifies_terms():
    raw = RawTranscript(
        title="Agentic Workflow 实战",
        segments=[
            TranscriptSegment(index=1, start=0.0, end=5.0, speech_text="今天讲 tool calling 机制"),
            TranscriptSegment(index=2, start=5.0, end=10.0, speech_text="本期由某某云赞助，点击链接领优惠券"),
            TranscriptSegment(index=3, start=10.0, end=15.0, speech_text="配合 jason repair 解析 JSON"),
        ],
    )

    mock_llm = MagicMock()
    mock_llm.chat_with_tools.return_value = (
        json.dumps(
            {
                "summary": "讲解 Tool Calling 与 json_repair 的工程实践。",
                "ad_indices": [2],
                "verified_terms": [
                    {
                        "raw": "tool calling",
                        "corrected": "Tool Calling",
                        "definition": "大模型调用外部工具的机制",
                        "source_url": "https://platform.openai.com/docs/guides/function-calling",
                        "confidence": 0.99,
                    },
                    {
                        "raw": "jason repair",
                        "corrected": "json_repair",
                        "definition": "修复脏 JSON 的 Python 库",
                        "source_url": "https://github.com/mangiucugna/json_repair",
                        "confidence": 0.98,
                    },
                ],
                "corrections": {
                    "1": "今天讲 Tool Calling 机制",
                    "3": "配合 json_repair 解析 JSON",
                },
            },
            ensure_ascii=False,
        ),
        [],
    )

    refined = refine_transcript(raw, llm_client=mock_llm)
    assert refined.summary == "讲解 Tool Calling 与 json_repair 的工程实践。"
    assert len(refined.removed_ads) == 1
    assert refined.removed_ads[0].index == 2
    assert len(refined.clean_segments) == 2
    assert refined.clean_segments[0].speech_text == "今天讲 Tool Calling 机制"
    assert len(refined.verified_terms) == 2
