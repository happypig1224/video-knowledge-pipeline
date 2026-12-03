from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class Platform(str, Enum):
    BILIBILI = "bilibili"
    WECHAT_CHANNELS = "wechat_channels"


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
    duration: float = 0.0
    video_path: Optional[Path] = None
    audio_path: Optional[Path] = None
    raw_subtitles: list[SubtitleLine] = Field(default_factory=list)
    work_dir: Path


class TranscriptSegment(BaseModel):
    """带时间轴的多模态原稿分段"""

    start: float
    end: float
    speech_text: str
    ocr_text: str = ""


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


class RefinedTranscript(BaseModel):
    """第3层输出：Agent 清洗与权威复核后的原稿"""

    title: str
    clean_segments: list[TranscriptSegment] = Field(default_factory=list)
    removed_ads: list[TranscriptSegment] = Field(default_factory=list)
    verified_terms: list[VerifiedTerm] = Field(default_factory=list)


class SkillArtifact(BaseModel):
    """第4层单个 SKILL 的生成产物"""

    skill_name: str
    filename: str
    content: str
