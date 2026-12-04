from __future__ import annotations

import json
import re
from pathlib import Path

from core.llm import LLMClient, strip_think_tags
from models import RefinedTranscript, SkillArtifact, SkillSpec

_FENCE_RE = re.compile(r"^```(?:markdown|md|json)?\s*\n(.*?)\n```\s*$", re.DOTALL | re.IGNORECASE)

_OUTPUT_EXT_MAP: dict[str, str] = {
    "markdown_note": ".md",
    "processon_mindmap": ".md",
    "concept_card": ".json",
    "knowledge_graph": ".json",
}


class SkillRegistry:
    """动态扫描并加载 synthesizer/skills/* 下的 SKILL.md 规范。"""

    def __init__(self, skills_dir: Path | None = None) -> None:
        self.skills_dir = skills_dir or (Path(__file__).parent / "skills")

    def discover(self) -> list[SkillSpec]:
        specs: list[SkillSpec] = []
        if not self.skills_dir.exists():
            return specs
        for child in sorted(self.skills_dir.iterdir()):
            skill_md = child / "SKILL.md"
            if child.is_dir() and skill_md.exists():
                specs.append(
                    SkillSpec(
                        name=child.name,
                        description=skill_md.read_text(encoding="utf-8").splitlines()[0].lstrip("# "),
                        skill_md_path=skill_md,
                        output_ext=_OUTPUT_EXT_MAP.get(child.name, ".md"),
                    )
                )
        return specs


def synthesize_knowledge(
    refined: RefinedTranscript,
    output_dir: Path | None = None,
    llm_client: LLMClient | None = None,
) -> list[SkillArtifact]:
    """第 4 层主入口：基于 SkillRegistry 规范生成四维知识产物并落盘。"""
    if not refined.clean_segments:
        raise ValueError("原稿分段为空，无法生成知识产物（已拦截，防止大模型凭标题编造内容）。")

    client = llm_client or LLMClient()
    specs = SkillRegistry().discover()

    transcript_text = "\n".join(
        f"[{int(seg.start // 60):02d}:{int(seg.start % 60):02d}] {seg.speech_text}"
        + (f" (OCR: {seg.ocr_text})" if seg.ocr_text else "")
        for seg in refined.clean_segments
    )
    terms_json = json.dumps([t.model_dump() for t in refined.verified_terms], ensure_ascii=False)

    artifacts_dir = (output_dir or Path("output")) / "04_artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    artifacts: list[SkillArtifact] = []
    for spec in specs:
        skill_instruction = spec.skill_md_path.read_text(encoding="utf-8")
        prompt = (
            f"请严格遵循以下 SKILL 规范生成产物：\n{skill_instruction}\n\n"
            f"视频标题：{refined.title}\n"
            f"核心摘要：{refined.summary}\n"
            f"权威核验术语：{terms_json}\n"
            f"精炼原稿：\n{transcript_text}"
        )
        raw_output = client.chat([{"role": "user", "content": prompt}])
        content = strip_think_tags(raw_output)
        m = _FENCE_RE.match(content)
        if m:
            content = m.group(1).strip()
        filename = f"{spec.name}{spec.output_ext}"

        target_path = artifacts_dir / filename
        tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
        tmp_path.write_text(content, encoding="utf-8")
        tmp_path.replace(target_path)

        artifacts.append(
            SkillArtifact(
                skill_name=spec.name,
                filename=filename,
                content=content,
                metadata={"path": str(target_path)},
            )
        )

    return artifacts


__all__ = ["SkillRegistry", "synthesize_knowledge"]
