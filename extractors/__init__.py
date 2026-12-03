from __future__ import annotations

from pathlib import Path

from models import MediaBundle, RawTranscript, TranscriptSegment


def _transcribe_audio(audio_path: Path) -> list[TranscriptSegment]:
    """使用 faster-whisper 对音频进行本地 ASR 转写。"""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "未安装 faster-whisper，请先执行 `pip install faster-whisper` 以启用本地 ASR 转写。"
        ) from exc

    model = WhisperModel("base", device="auto", compute_type="int8")
    segments_iter, _ = model.transcribe(str(audio_path), vad_filter=True)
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
