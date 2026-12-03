from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app
from models import (
    MediaBundle,
    Platform,
    RawTranscript,
    RefinedTranscript,
    SkillArtifact,
    TranscriptSegment,
    VerifiedTerm,
)

client = TestClient(app)


def test_health_check():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_run_pipeline_endpoint(tmp_path: Path):
    fake_media = MediaBundle(
        platform=Platform.BILIBILI,
        url="https://www.bilibili.com/video/BV1xx",
        title="FastAPI 联调测试",
        work_dir=tmp_path,
    )
    fake_raw = RawTranscript(
        title="FastAPI 联调测试",
        segments=[TranscriptSegment(index=1, start=0.0, end=4.0, speech_text="测试原稿")],
    )
    fake_refined = RefinedTranscript(
        title="FastAPI 联调测试",
        summary="测试摘要",
        clean_segments=[TranscriptSegment(index=1, start=0.0, end=4.0, speech_text="测试原稿")],
        removed_ads=[],
        verified_terms=[VerifiedTerm(raw="fastapi", corrected="FastAPI", confidence=0.99)],
    )
    fake_artifacts = [
        SkillArtifact(skill_name="markdown_note", filename="markdown_note.md", content="# 测试笔记"),
    ]

    with (
        patch("api.get_adapter") as mock_get_adapter,
        patch("api.extract_transcript", return_value=fake_raw),
        patch("api.refine_transcript", return_value=fake_refined),
        patch("api.synthesize_knowledge", return_value=fake_artifacts),
    ):
        mock_get_adapter.return_value.fetch.return_value = fake_media
        resp = client.post("/api/pipeline/run", json={"url": "https://www.bilibili.com/video/BV1xx"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["title"] == "FastAPI 联调测试"
    assert body["summary"] == "测试摘要"
    assert len(body["verified_terms"]) == 1
    assert body["artifacts"][0]["skill_name"] == "markdown_note"


def test_run_pipeline_cleans_up_downloaded_mp4_in_work_dir(tmp_path: Path):
    work_dir = tmp_path / "job_1"
    work_dir.mkdir()
    downloaded_mp4 = work_dir / "temp_video.mp4"
    downloaded_mp4.write_bytes(b"temp")

    fake_media = MediaBundle(
        platform=Platform.WECHAT_CHANNELS,
        url="https://channels.weixin.qq.com/web/pages/feed?id=123",
        title="清理测试",
        video_path=downloaded_mp4,
        work_dir=work_dir,
    )
    fake_raw = RawTranscript(title="清理测试", segments=[])
    fake_refined = RefinedTranscript(title="清理测试")

    with (
        patch("api.get_adapter") as mock_get_adapter,
        patch("api.extract_transcript", return_value=fake_raw),
        patch("api.refine_transcript", return_value=fake_refined),
        patch("api.synthesize_knowledge", return_value=[]),
    ):
        mock_get_adapter.return_value.fetch.return_value = fake_media
        resp = client.post("/api/pipeline/run", json={"url": "https://channels.weixin.qq.com/web/pages/feed?id=123"})

    assert resp.status_code == 200
    assert not downloaded_mp4.exists()
