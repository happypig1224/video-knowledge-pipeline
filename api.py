from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from adapters import get_adapter
from extractors import extract_transcript
from models import SkillArtifact, TranscriptSegment, VerifiedTerm
from refiner import refine_transcript
from synthesizer import synthesize_knowledge

app = FastAPI(title="Video Knowledge Pipeline API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PipelineRunRequest(BaseModel):
    url: str


class PipelineRunResponse(BaseModel):
    title: str
    summary: str
    clean_segments: list[TranscriptSegment]
    removed_ads: list[TranscriptSegment]
    verified_terms: list[VerifiedTerm]
    artifacts: list[SkillArtifact]


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


def _cleanup_temp_media(work_dir, video_path, audio_path) -> None:
    """仅清理下载到任务工作目录内的临时音视频文件，不误删用户外部源文件。"""
    for path in (video_path, audio_path):
        if path and path.exists():
            try:
                if path.resolve().is_relative_to(work_dir.resolve()):
                    path.unlink(missing_ok=True)
            except OSError:
                pass


@app.post("/api/pipeline/run", response_model=PipelineRunResponse)
def run_pipeline_api(req: PipelineRunRequest) -> PipelineRunResponse:
    media = None
    try:
        adapter = get_adapter(req.url)
        media = adapter.fetch(req.url)
        raw = extract_transcript(media)
        refined = refine_transcript(raw)
        artifacts = synthesize_knowledge(refined, output_dir=media.work_dir)
        return PipelineRunResponse(
            title=refined.title,
            summary=refined.summary,
            clean_segments=refined.clean_segments,
            removed_ads=refined.removed_ads,
            verified_terms=refined.verified_terms,
            artifacts=artifacts,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if media is not None:
            _cleanup_temp_media(media.work_dir, media.video_path, media.audio_path)
