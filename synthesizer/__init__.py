from __future__ import annotations

from pathlib import Path

from models import RefinedTranscript, SkillArtifact


def synthesize_knowledge(
    refined: RefinedTranscript,
    output_dir: Path,
    skills: list[str] | None = None,
) -> list[SkillArtifact]:
    """
    第4层：知识生成与 SKILL 调度
    按需加载 markdown_note / processon_mindmap / concept_card / knowledge_graph
    """
    raise NotImplementedError("TODO: 实现 synthesize_knowledge SKILL 引擎")
