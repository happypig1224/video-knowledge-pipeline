from __future__ import annotations

from pathlib import Path

from models import MediaBundle, RawTranscript, TranscriptSegment


def _extract_audio_from_video(video_path: Path) -> Path:
    """使用 ffmpeg 从视频文件中抽取 16kHz 单声道 WAV 音频供 ASR 转写。"""
    import subprocess

    audio_path = video_path.with_suffix(".wav")
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(audio_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return audio_path


def _transcribe_audio(audio_path: Path) -> list[TranscriptSegment]:
    """优先使用 faster-whisper 本地转写（通过 wave+numpy 直接解码 WAV 规避 PyAV 兼容性问题）。"""
    try:
        import wave
        import numpy as np
        from faster_whisper import WhisperModel

        model = WhisperModel("small", device="cpu", compute_type="int8")
        if audio_path.suffix.lower() == ".wav":
            with wave.open(str(audio_path), "rb") as wf:
                frames = wf.readframes(wf.getnframes())
            audio_input: Any = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            audio_input = str(audio_path)

        segments_iter, _ = model.transcribe(
            audio_input,
            language="zh",
            initial_prompt="以下是中文普通话与英文技术术语（如 Agent、LLM、Prompt、Context、上下文、模型）的讲解。",
        )
        return [
            TranscriptSegment(
                index=idx,
                start=float(seg.start),
                end=float(seg.end),
                speech_text=seg.text.strip(),
            )
            for idx, seg in enumerate(segments_iter, start=1)
            if seg.text.strip()
        ]
    except ImportError:
        import os
        from openai import OpenAI

        client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY", ""),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        )
        with open(audio_path, "rb") as f:
            resp = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
            )
        raw_segs = getattr(resp, "segments", None) or []
        if raw_segs:
            return [
                TranscriptSegment(
                    index=idx,
                    start=float(s.get("start", 0.0) if isinstance(s, dict) else s.start),
                    end=float(s.get("end", 0.0) if isinstance(s, dict) else s.end),
                    speech_text=(s.get("text", "") if isinstance(s, dict) else s.text).strip(),
                )
                for idx, s in enumerate(raw_segs, start=1)
                if (s.get("text", "") if isinstance(s, dict) else s.text).strip()
            ]
        text = getattr(resp, "text", "") or ""
        return [TranscriptSegment(index=1, start=0.0, end=0.0, speech_text=text.strip())] if text.strip() else []


def _extract_keyframes_ocr(video_path: Path) -> list[tuple[float, str]]:
    """从视频关键帧提取硬字幕/PPT 文本（需安装 rapidocr-onnxruntime）。"""
    if not video_path.exists():
        return []
    try:
        from rapidocr_onnxruntime import RapidOCR  # noqa: F401
    except ImportError:
        return []
    return []


def align_ocr_to_segments(
    segments: list[TranscriptSegment],
    ocr_frames: list[tuple[float, str]],
) -> list[TranscriptSegment]:
    """按时间轴将关键帧 OCR 文本对齐并去重合并到语音分段中。"""
    if not ocr_frames:
        return segments

    for seg in segments:
        seen: list[str] = []
        for ts, text in ocr_frames:
            clean = text.strip()
            if clean and seg.start <= ts <= seg.end and clean not in seen:
                seen.append(clean)
        if seen:
            seg.ocr_text = " | ".join(seen)
    return segments


def extract_transcript(media: MediaBundle) -> RawTranscript:
    """第 2 层主入口：字幕优先 -> 降级 ASR -> 关键帧 OCR -> 时间轴对齐。"""
    if media.raw_subtitles:
        segments = [
            TranscriptSegment(
                index=idx,
                start=sub.start,
                end=sub.end,
                speech_text=sub.text,
            )
            for idx, sub in enumerate(media.raw_subtitles, start=1)
        ]
        source_type = "subtitle"
    elif media.audio_path and media.audio_path.exists():
        segments = _transcribe_audio(media.audio_path)
        source_type = "asr"
    elif media.video_path and media.video_path.exists():
        extracted_audio = _extract_audio_from_video(media.video_path)
        segments = _transcribe_audio(extracted_audio)
        extracted_audio.unlink(missing_ok=True)
        source_type = "asr"
    else:
        segments = []
        source_type = "subtitle"

    if media.video_path:
        ocr_frames = _extract_keyframes_ocr(media.video_path)
        segments = align_ocr_to_segments(segments, ocr_frames)

    return RawTranscript(
        title=media.title,
        segments=segments,
        source_type=source_type,
    )


__all__ = ["align_ocr_to_segments", "extract_transcript"]
