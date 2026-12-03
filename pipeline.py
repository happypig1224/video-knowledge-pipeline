from __future__ import annotations

from pathlib import Path

from adapters import get_adapter
from extractors import extract_transcript
from models import SkillArtifact
from refiner import refine_transcript
from synthesizer import synthesize_knowledge


def run_pipeline(url: str, output_dir: Path | None = None) -> list[SkillArtifact]:
    """
    执行 4 层视频知识提炼主链路：
    1. Source Adapter -> MediaBundle
    2. Extractor      -> RawTranscript
    3. Refiner        -> RefinedTranscript
    4. Synthesizer    -> SkillArtifacts
    """
    adapter = get_adapter(url)
    media = adapter.fetch(url, output_dir=output_dir)
    try:
        raw_transcript = extract_transcript(media)
        refined = refine_transcript(raw_transcript)
        artifacts = synthesize_knowledge(refined, output_dir=media.work_dir)
        return artifacts
    finally:
        for path in (media.video_path, media.audio_path):
            if path and path.exists() and path.resolve().is_relative_to(media.work_dir.resolve()):
                path.unlink(missing_ok=True)
