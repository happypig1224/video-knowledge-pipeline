from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from core.llm import (
    LLMClient,
    ToolExecutor,
    chunk_text_by_bytes,
    parse_json_response,
    strip_think_tags,
)
from models import LLMConfig


def test_strip_think_tags_handles_closed_and_unclosed():
    raw = "<think>深度思考中...\n步骤1</think>\n{\"ok\": true}"
    assert strip_think_tags(raw) == '{"ok": true}'

    unclosed = "<think>思考一半截断"
    assert strip_think_tags(unclosed) == ""


def test_parse_json_response_repairs_dirty_json_and_fences():
    raw = "<think>let me check</think>\n```json\n{'terms': ['Tool Calling', 'json_repair',]}\n```"
    parsed = parse_json_response(raw)
    assert parsed == {"terms": ["Tool Calling", "json_repair"]}


def test_chunk_text_by_bytes_respects_utf8_limit():
    lines = ["中文测试片段" * 10 for _ in range(5)]
    chunks = chunk_text_by_bytes(lines, max_bytes=200)
    assert len(chunks) >= 2
    for chunk in chunks:
        assert len(chunk.encode("utf-8")) <= 200


def test_tool_executor_runs_function_calling_loop():
    def mock_search(query: str) -> str:
        return json.dumps({"query": query, "official": "json_repair"})

    executor = ToolExecutor()
    executor.register(
        name="web_search",
        description="Search official docs",
        parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        func=mock_search,
    )

    # 模拟第1轮返回 tool_calls，第2轮返回最终文本
    tc = SimpleNamespace(
        id="call_1",
        function=SimpleNamespace(name="web_search", arguments='{"query": "json repair python"}'),
    )
    resp1 = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[tc]))])
    resp2 = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='{"verified": "json_repair"}', tool_calls=None))])

    mock_openai = MagicMock()
    mock_openai.chat.completions.create.side_effect = [resp1, resp2]

    client = LLMClient(config=LLMConfig(), openai_client=mock_openai)
    result, records = client.chat_with_tools(
        messages=[{"role": "user", "content": "Verify json repair"}],
        executor=executor,
    )

    assert parse_json_response(result) == {"verified": "json_repair"}
    assert len(records) == 1
    assert records[0].tool_name == "web_search"
    assert records[0].arguments == {"query": "json repair python"}
