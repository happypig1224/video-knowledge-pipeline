# Video Knowledge Pipeline

极简、单向的视频知识提炼管道：输入 **B站** 或 **微信视频号** 链接，自动完成多模态原稿提取、Agent 联网权威复核纠错，并通过插件化 **SKILL** 生成多维知识产物。

## 核心链路

1. **Source Adapter (`adapters/`)**：B站 / 微信视频号统一适配，产出 `MediaBundle`
2. **Extractor (`extractors/`)**：字幕优先 → 降级 ASR → 关键帧 OCR → 时间轴合并分段
3. **Refiner (`refiner/`)**：广告过滤 → 专名识别 → Tool Calling 联网搜索权威文档复核 → 智能纠错
4. **Synthesizer (`synthesizer/skills/`)**：基于 SKILL 规范生成知识点笔记、ProcessOn 思维导图、概念卡、知识图谱

## 快速开始

```bash
pip install -e .
python main.py "https://www.bilibili.com/video/BV..."
```
