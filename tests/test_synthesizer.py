from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from models import RefinedTranscript, TranscriptSegment, VerifiedTerm
from synthesizer import SkillRegistry, synthesize_knowledge


def test_skill_registry_discovers_all_four_skills():
    specs = SkillRegistry().discover()
    names = {s.name for s in specs}
    assert names == {
        "markdown_note",
        "processon_mindmap",
        "concept_card",
        "knowledge_graph",
    }


def test_synthesize_knowledge_generates_and_saves_artifacts(tmp_path: Path):
    refined = RefinedTranscript(
        title="Agentic Workflow 实战",
        summary="讲解 Tool Calling 与 json_repair。",
        clean_segments=[
            TranscriptSegment(index=1, start=0.0, end=5.0, speech_text="今天讲 Tool Calling 机制"),
        ],
        verified_terms=[
            VerifiedTerm(raw="tool calling", corrected="Tool Calling", definition="工具调用", confidence=0.99),
        ],
    )

    mock_llm = MagicMock()
    mock_llm.chat.side_effect = [
        "# Markdown 笔记\n\n讲解 Tool Calling [00:00]",
        "# Agentic Workflow 实战\n## Tool Calling [00:00]",
        '[{"term": "Tool Calling", "definition": "工具调用"}]',
        '{"triples": [{"subject": "Tool Calling", "predicate": "依赖", "object": "Schema"}]}',
    ]

    artifacts = synthesize_knowledge(refined, output_dir=tmp_path, llm_client=mock_llm)
    assert len(artifacts) == 4
    artifacts_dir = tmp_path / "04_artifacts"
    assert artifacts_dir.exists()
    for art in artifacts:
        assert (artifacts_dir / art.filename).exists()
