from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from extractors import align_ocr_to_segments, extract_transcript
from models import MediaBundle, Platform, SubtitleLine, TranscriptSegment


def test_extract_transcript_prefers_subtitles_and_skips_asr(tmp_path: Path):
    media = MediaBundle(
        platform=Platform.BILIBILI,
        url="https://www.bilibili.com/video/BV1xx",
        title="字幕测试视频",
        raw_subtitles=[
            SubtitleLine(start=0.0, end=4.0, text="第一句字幕"),
            SubtitleLine(start=4.0, end=8.0, text="第二句字幕"),
        ],
        work_dir=tmp_path,
    )

    with patch("extractors._transcribe_audio") as mock_asr:
        raw = extract_transcript(media)

    mock_asr.assert_not_called()
    assert raw.source_type == "subtitle"
    assert len(raw.segments) == 2
    assert raw.segments[0].index == 1
    assert raw.segments[1].speech_text == "第二句字幕"


def test_extract_transcript_falls_back_to_asr_when_no_subtitles(tmp_path: Path):
    audio = tmp_path / "audio.mp3"
    audio.write_bytes(b"fake_audio")
    media = MediaBundle(
        platform=Platform.BILIBILI,
        url="https://www.bilibili.com/video/BV1yy",
        title="ASR测试视频",
        audio_path=audio,
        work_dir=tmp_path,
    )

    mock_segments = [
        TranscriptSegment(index=1, start=0.0, end=5.0, speech_text="ASR 识别第一句"),
    ]
    with patch("extractors._transcribe_audio", return_value=mock_segments) as mock_asr:
        raw = extract_transcript(media)

    mock_asr.assert_called_once_with(audio)
    assert raw.source_type == "asr"
    assert len(raw.segments) == 1
    assert raw.segments[0].speech_text == "ASR 识别第一句"


def test_align_ocr_to_segments_deduplicates_and_merges_by_timestamp():
    segments = [
        TranscriptSegment(index=1, start=0.0, end=5.0, speech_text="讲解架构"),
        TranscriptSegment(index=2, start=5.0, end=10.0, speech_text="讲解数据模型"),
    ]
    ocr_frames = [
        (1.0, "Pipeline Architecture"),
        (3.0, "Pipeline Architecture"),  # 同一段内重复，应去重
        (6.5, "Pydantic Models"),
    ]

    aligned = align_ocr_to_segments(segments, ocr_frames)
    assert aligned[0].ocr_text == "Pipeline Architecture"
    assert aligned[1].ocr_text == "Pydantic Models"
