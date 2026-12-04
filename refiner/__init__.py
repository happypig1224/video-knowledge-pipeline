from __future__ import annotations

import difflib
import json
import os
import urllib.request
from typing import Any

from core.llm import LLMClient, ToolExecutor, parse_json_response
from models import RawTranscript, RefinedTranscript, TranscriptSegment, VerifiedTerm


def validate_correction_batch(
    original_map: dict[str, str],
    corrected_map: dict[str, str],
    min_ratio: float = 0.7,
) -> None:
    """校验 LLM 批处理纠错结果，防止吞行或擅自改写原话。"""
    if set(original_map.keys()) != set(corrected_map.keys()):
        raise ValueError(
            f"键集合不一致: expected={sorted(original_map.keys())}, got={sorted(corrected_map.keys())}"
        )

    for key, orig_text in original_map.items():
        corr_text = corrected_map[key]
        ratio = difflib.SequenceMatcher(None, orig_text, corr_text).ratio()
        effective_min = 0.3 if len(orig_text) <= 8 else min_ratio
        if ratio < effective_min:
            raise ValueError(
                f"第 {key} 条相似度过低 ({ratio:.2f} < {effective_min}): {orig_text!r} -> {corr_text!r}"
            )


def web_search(query: str) -> str:
    """调用 Tavily Search API 联网检索权威文档（未配置 Key 时返回降级提示）。"""
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        return json.dumps({"note": "TAVILY_API_KEY 未配置，跳过联网检索", "query": query}, ensure_ascii=False)

    payload = json.dumps(
        {"api_key": api_key, "query": query, "search_depth": "basic", "max_results": 3}
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.tavily.com/search",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        results = [
            {"title": r.get("title", ""), "url": r.get("url", ""), "content": r.get("content", "")[:200]}
            for r in data.get("results", [])
        ]
        return json.dumps({"query": query, "results": results}, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({"note": f"联网检索跳过: {exc}", "query": query}, ensure_ascii=False)


def refine_transcript(
    raw: RawTranscript,
    llm_client: LLMClient | None = None,
) -> RefinedTranscript:
    """第 3 层主入口：广告剥离 -> 专名联网复核 -> difflib 防幻觉纠错回填。"""
    if not raw.segments:
        return RefinedTranscript(title=raw.title)

    client = llm_client or LLMClient()
    executor = ToolExecutor()
    executor.register(
        name="web_search",
        description="联网搜索技术术语、人名、库名或专有名词的官方拼写与定义",
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string", "description": "搜索关键词"}},
            "required": ["query"],
        },
        func=web_search,
    )

    indexed_lines = "\n".join(f"[{seg.index}] {seg.speech_text}" for seg in raw.segments)
    prompt = (
        "你是一个严谨的视频原稿校对专家。请完成以下任务并返回纯 JSON：\n"
        "1. 生成视频核心摘要 `summary`。\n"
        "2. 识别纯口播广告/赞助段落的编号列表 `ad_indices`（整数数组）。\n"
        "3. 对疑似同音错词或专有名词调用 `web_search` 核验官方拼写，输出 `verified_terms`（含 raw, corrected, definition, source_url, confidence）。\n"
        "4. 对非广告段落仅做错别字与专名大小写修正，严禁改写原意或合并行，输出 `corrections`（键为字符串编号，值为修正后文本）。\n\n"
        f"视频标题：{raw.title}\n原稿分段：\n{indexed_lines}"
    )

    content, tool_records = client.chat_with_tools(
        messages=[{"role": "user", "content": prompt}],
        executor=executor,
    )
    data: dict[str, Any] = parse_json_response(content)

    ad_indices = set(data.get("ad_indices", []))
    clean_segments: list[TranscriptSegment] = []
    removed_ads: list[TranscriptSegment] = []

    for seg in raw.segments:
        if seg.index in ad_indices:
            removed_ads.append(seg.model_copy(update={"is_ad": True}))
        else:
            clean_segments.append(seg.model_copy())

    corrections: dict[str, str] = {str(k): str(v) for k, v in data.get("corrections", {}).items()}
    orig_map = {str(seg.index): seg.speech_text for seg in clean_segments}
    if corrections:
        validate_correction_batch(orig_map, corrections)
        for seg in clean_segments:
            seg.speech_text = corrections[str(seg.index)]

    verified_terms = [VerifiedTerm(**t) for t in data.get("verified_terms", [])]

    return RefinedTranscript(
        title=raw.title,
        summary=data.get("summary", ""),
        clean_segments=clean_segments,
        removed_ads=removed_ads,
        verified_terms=verified_terms,
        tool_calls=tool_records,
    )


__all__ = ["refine_transcript", "validate_correction_batch", "web_search"]
