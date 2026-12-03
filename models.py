from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field


class Platform(str, Enum):
    BILIBILI = "bilibili"
    WECHAT_CHANNELS = "wechat_channels"
    LOCAL_FILE = "local_file"


class SubtitleLine(BaseModel):
    start: float
    end: float
    text: str


class MediaBundle(BaseModel):
    """第1层输出：平台适配器产出的统一媒体包"""

    platform: Platform
    url: str
    title: str
    author: str = ""
    page: int = 1
    duration: float = 0.0
    video_path: Optional[Path] = None
    audio_path: Optional[Path] = None
    raw_subtitles: list[SubtitleLine] = Field(default_factory=list)
    work_dir: Path


class TranscriptSegment(BaseModel):
    """带时间轴的多模态原稿分段"""

    index: int = 0
    start: float
    end: float
    speech_text: str
    ocr_text: str = ""
    is_ad: bool = False


class RawTranscript(BaseModel):
    """第2层输出：多模态原稿"""

    title: str
    segments: list[TranscriptSegment] = Field(default_factory=list)
    source_type: str = "subtitle"  # subtitle | asr

    @property
    def full_text(self) -> str:
        return "\n".join(seg.speech_text for seg in self.segments)


class VerifiedTerm(BaseModel):
    """经过联网权威复核与纠错的术语"""

    raw: str
    corrected: str
    definition: str = ""
    source_url: str = ""
    confidence: float = 1.0


class ToolCallRecord(BaseModel):
    """Function Calling 工具调用审计记录"""

    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result_summary: str = ""


class RefinedTranscript(BaseModel):
    """第3层输出：Agent 清洗与权威复核后的原稿"""

    title: str
    summary: str = ""
    clean_segments: list[TranscriptSegment] = Field(default_factory=list)
    removed_ads: list[TranscriptSegment] = Field(default_factory=list)
    verified_terms: list[VerifiedTerm] = Field(default_factory=list)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)


class SkillSpec(BaseModel):
    """SKILL 规范元信息"""

    name: str
    description: str = ""
    skill_md_path: Path
    output_ext: str = ".md"


class SkillArtifact(BaseModel):
    """第4层单个 SKILL 的生成产物"""

    skill_name: str
    filename: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class LLMConfig(BaseModel):
    """LLM 客户端配置"""

    model: str = "gpt-4o-mini"
    base_url: str = "https://api.openai.com/v1"
    max_request_bytes: int = 120_000
    temperature: float = 0.2
