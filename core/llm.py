from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Callable

import json_repair
from openai import OpenAI

from models import LLMConfig, ToolCallRecord

_THINK_CLOSED_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
_THINK_UNCLOSED_RE = re.compile(r"<think>.*$", re.DOTALL)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def strip_think_tags(text: str) -> str:
    """剥离推理模型输出的 <think>...</think> 及未闭合的 <think> 标签。"""
    cleaned = _THINK_CLOSED_RE.sub("", text)
    cleaned = _THINK_UNCLOSED_RE.sub("", cleaned)
    return cleaned.strip()


def parse_json_response(text: str) -> Any:
    """容错解析 LLM 返回的 JSON（先剥离 <think> 与代码块，再用 json_repair 修复）。"""
    cleaned = strip_think_tags(text)
    fences = _CODE_FENCE_RE.findall(cleaned)
    if fences:
        cleaned = fences[-1].strip()
    return json_repair.loads(cleaned)


def chunk_text_by_bytes(lines: list[str], max_bytes: int = 120_000) -> list[str]:
    """按 UTF-8 字节上限切分文本行，避免多语言混排时请求体 413 超限。"""
    chunks: list[str] = []
    current_lines: list[str] = []
    current_bytes = 0

    for line in lines:
        line_bytes = len(line.encode("utf-8"))
        sep_bytes = 1 if current_lines else 0
        if current_lines and current_bytes + sep_bytes + line_bytes > max_bytes:
            chunks.append("\n".join(current_lines))
            current_lines = [line]
            current_bytes = line_bytes
        else:
            current_lines.append(line)
            current_bytes += sep_bytes + line_bytes

    if current_lines:
        chunks.append("\n".join(current_lines))
    return chunks


@dataclass
class _RegisteredTool:
    name: str
    description: str
    parameters: dict[str, Any]
    func: Callable[..., Any]

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolExecutor:
    """Function Calling 工具注册与调度器。"""

    def __init__(self) -> None:
        self._tools: dict[str, _RegisteredTool] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        func: Callable[..., Any],
    ) -> None:
        self._tools[name] = _RegisteredTool(
            name=name,
            description=description,
            parameters=parameters,
            func=func,
        )

    def schemas(self) -> list[dict[str, Any]]:
        return [tool.to_openai_schema() for tool in self._tools.values()]

    def execute(self, name: str, raw_arguments: str) -> tuple[str, ToolCallRecord]:
        args = json_repair.loads(raw_arguments) if raw_arguments else {}
        if not isinstance(args, dict):
            args = {}
        tool = self._tools.get(name)
        if tool is None:
            err = json.dumps({"error": f"Unknown tool: {name}"}, ensure_ascii=False)
            return err, ToolCallRecord(tool_name=name, arguments=args, result_summary=err)

        result = tool.func(**args)
        result_str = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
        record = ToolCallRecord(
            tool_name=name,
            arguments=args,
            result_summary=result_str[:300],
        )
        return result_str, record


class LLMClient:
    """OpenAI 兼容统一客户端，支持推理模型容错与 Function Calling 闭环。"""

    def __init__(
        self,
        config: LLMConfig | None = None,
        openai_client: OpenAI | None = None,
    ) -> None:
        self.config = config or LLMConfig(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        )
        self._client = openai_client or OpenAI(
            api_key=os.getenv("OPENAI_API_KEY", ""),
            base_url=self.config.base_url,
        )

    def _create_completion(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> Any:
        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
        }
        if tools:
            kwargs["tools"] = tools

        try:
            return self._client.chat.completions.create(**kwargs)
        except Exception as exc:
            # 兼容 o1/o3 等不支持自定义 temperature 的推理模型
            if "temperature" in str(exc).lower() and "unsupported" in str(exc).lower():
                kwargs.pop("temperature", None)
                return self._client.chat.completions.create(**kwargs)
            raise

    def chat(self, messages: list[dict[str, Any]]) -> str:
        resp = self._create_completion(messages)
        return resp.choices[0].message.content or ""

    def chat_with_tools(
        self,
        messages: list[dict[str, Any]],
        executor: ToolExecutor,
        max_rounds: int = 5,
    ) -> tuple[str, list[ToolCallRecord]]:
        history = list(messages)
        records: list[ToolCallRecord] = []
        tools = executor.schemas()

        for _ in range(max_rounds):
            resp = self._create_completion(history, tools=tools or None)
            msg = resp.choices[0].message
            tool_calls = getattr(msg, "tool_calls", None)

            if not tool_calls:
                return msg.content or "", records

            history.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in tool_calls
                    ],
                }
            )

            for tc in tool_calls:
                output, record = executor.execute(tc.function.name, tc.function.arguments)
                records.append(record)
                history.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": output,
                    }
                )

        return "", records
