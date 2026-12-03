import { useState, useEffect } from 'react';
import {
  Link2,
  Play,
  CheckCircle2,
  Loader2,
  FileText,
  Network,
  Layers,
  GitBranch,
  SearchCheck,
  ShieldAlert,
  Copy,
  Download,
  ExternalLink,
  Clock,
  Check,
  Video,
} from 'lucide-react';

type PipelineStage = 'idle' | 'adapters' | 'extractors' | 'refiner' | 'synthesizer' | 'done';
type SkillTab = 'markdown_note' | 'processon_mindmap' | 'concept_card' | 'knowledge_graph';

interface StageInfo {
  id: Exclude<PipelineStage, 'idle' | 'done'>;
  step: string;
  title: string;
  subtitle: string;
  detail: string;
  duration: string;
}

const STAGES: StageInfo[] = [
  {
    id: 'adapters',
    step: '01',
    title: 'Source Adapter',
    subtitle: '平台适配与字幕直拉',
    detail: 'WBI 字幕接口命中，跳过冗余视频下载',
    duration: '0.8s',
  },
  {
    id: 'extractors',
    step: '02',
    title: 'Multimodal Extractor',
    subtitle: 'ASR / 关键帧 OCR 对齐',
    detail: '时间轴合并完成，提取 14 条关键帧 OCR 文本',
    duration: '2.1s',
  },
  {
    id: 'refiner',
    step: '03',
    title: 'Agent Refiner',
    subtitle: '联网权威复核与纠错',
    detail: 'Tool Calling 核验 3 个专有名词，剥离 1 段口播广告',
    duration: '3.4s',
  },
  {
    id: 'synthesizer',
    step: '04',
    title: 'SKILL Synthesizer',
    subtitle: '四维知识产物生成',
    detail: '已生成笔记、ProcessOn 导图、概念卡与知识图谱',
    duration: '1.9s',
  },
];

const MOCK_SEGMENTS = [
  {
    index: 1,
    time: '00:00 - 00:38',
    speech: '今天我们来拆解一下 Agentic Workflow 中的 Tool Calling 机制，很多同学容易把它和普通的 API 调用混淆。',
    ocr: 'Agentic Workflow: Tool Calling vs REST API',
    isAd: false,
    correctedTerm: 'Tool Calling',
  },
  {
    index: 2,
    time: '00:39 - 01:12',
    speech: '顺便提一句，本期视频由某某云赞助，新用户注册输入优惠码可以领代金券。',
    ocr: '',
    isAd: true,
    correctedTerm: null,
  },
  {
    index: 3,
    time: '01:13 - 02:05',
    speech: '在实际工程里，像 Pydantic 和 json_repair 配合使用，可以极大降低大模型结构化输出解析失败的概率。',
    ocr: 'pydantic.BaseModel + json_repair.loads()',
    isAd: false,
    correctedTerm: 'json_repair',
  },
  {
    index: 4,
    time: '02:06 - 02:54',
    speech: '对于推理模型如 DeepSeek-R1，响应前会带有 think 标签，解析前需要先做正则剥离。',
    ocr: '<think>...</think> -> strip before parse',
    isAd: false,
    correctedTerm: 'DeepSeek-R1',
  },
];

const MOCK_TERMS = [
  { raw: 'tool calling', corrected: 'Tool Calling', conf: '99%', url: 'https://platform.openai.com/docs/guides/function-calling' },
  { raw: 'jason repair', corrected: 'json_repair', conf: '98%', url: 'https://github.com/mangiucugna/json_repair' },
  { raw: 'deepseek r1', corrected: 'DeepSeek-R1', conf: '100%', url: 'https://github.com/deepseek-ai/DeepSeek-R1' },
];

export function App() {
  const [url, setUrl] = useState('https://www.bilibili.com/video/BV1U7j7zQEeQ');
  const [stage, setStage] = useState<PipelineStage>('done');
  const [activeTab, setActiveTab] = useState<SkillTab>('markdown_note');
  const [showAds, setShowAds] = useState(false);
  const [copied, setCopied] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [liveData, setLiveData] = useState<{
    title: string;
    summary: string;
    clean_segments: Array<{ index: number; start: number; end: number; speech_text: string; ocr_text: string }>;
    removed_ads: Array<{ index: number; start: number; end: number; speech_text: string }>;
    verified_terms: Array<{ raw: string; corrected: string; source_url: string; confidence: number }>;
    artifacts: Array<{ skill_name: string; filename: string; content: string }>;
  } | null>(null);

  const detectedPlatform = url.includes('bilibili.com')
    ? 'Bilibili'
    : url.includes('weixin') || url.includes('channels')
    ? '微信视频号'
    : '未知来源';

  const runSimulation = async () => {
    if (!url.trim()) return;
    setApiError(null);
    setStage('adapters');
    try {
      const resp = await fetch('http://localhost:8000/api/pipeline/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });
      if (!resp.ok) {
        const errBody = await resp.json().catch(() => ({}));
        throw new Error(errBody.detail || `HTTP ${resp.status}`);
      }
      const data = await resp.json();
      setLiveData(data);
      setStage('done');
    } catch (err) {
      setApiError(err instanceof Error ? err.message : '后端接口调用失败，请确认已启动 uvicorn api:app');
      setStage('done');
    }
  };

  useEffect(() => {
    if (stage === 'idle' || stage === 'done') return;
    const order: PipelineStage[] = ['adapters', 'extractors', 'refiner', 'synthesizer', 'done'];
    const next = order[order.indexOf(stage) + 1];
    const timer = setTimeout(() => setStage(next), 900);
    return () => clearTimeout(timer);
  }, [stage]);

  const handleCopy = () => {
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const getStageStatus = (id: StageInfo['id']) => {
    if (stage === 'idle') return 'pending';
    if (stage === 'done') return 'completed';
    const order = ['adapters', 'extractors', 'refiner', 'synthesizer'];
    const currentIdx = order.indexOf(stage);
    const targetIdx = order.indexOf(id);
    if (targetIdx < currentIdx) return 'completed';
    if (targetIdx === currentIdx) return 'running';
    return 'pending';
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-900">
      {/* 顶部企业级导航栏 */}
      <header className="sticky top-0 z-30 bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-md bg-blue-600 flex items-center justify-center text-white">
              <Video className="w-4 h-4" />
            </div>
            <div className="flex items-center gap-2">
              <span className="font-semibold text-sm text-slate-900 tracking-tight">
                Video Knowledge Pipeline
              </span>
              <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">
                v0.1.0
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              服务就绪
            </span>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-5">
        {/* 任务输入区 */}
        <section className="enterprise-card rounded-lg p-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3.5">
            <div>
              <h1 className="text-base font-semibold text-slate-900">新建知识提炼任务</h1>
              <p className="text-xs text-slate-500 mt-0.5">
                支持 B 站、微信视频号链接，自动完成原稿提取、联网权威纠错与四维知识产物生成
              </p>
            </div>
            <span className="inline-flex items-center text-xs px-2.5 py-1 rounded bg-blue-50 text-blue-700 border border-blue-200 font-medium self-start sm:self-auto">
              识别平台：{detectedPlatform}
            </span>
          </div>

          <div className="flex flex-col sm:flex-row gap-2.5">
            <div className="relative flex-1">
              <Link2 className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="请输入 B 站 BV 链接或微信视频号链接..."
                className="w-full h-10 pl-9 pr-3.5 rounded-md bg-white border border-slate-300 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-600/15 transition-all"
              />
            </div>

            <button
              onClick={runSimulation}
              disabled={stage !== 'idle' && stage !== 'done'}
              className="h-10 px-5 rounded-md bg-blue-600 hover:bg-blue-700 active:bg-blue-800 disabled:opacity-60 text-sm font-medium text-white flex items-center justify-center gap-2 transition-colors cursor-pointer shrink-0"
            >
              {stage !== 'idle' && stage !== 'done' ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>执行中...</span>
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5 fill-current" />
                  <span>开始提炼</span>
                </>
              )}
            </button>
          </div>
          {apiError && (
            <div className="mt-3 px-3 py-2 rounded-md bg-amber-50 border border-amber-200 text-xs text-amber-800">
              接口提示：{apiError}（当前展示演示数据）
            </div>
          )}
        </section>

        {/* 四层管道状态条 */}
        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
          {STAGES.map((s) => {
            const status = getStageStatus(s.id);
            return (
              <div
                key={s.id}
                className={`enterprise-card rounded-lg p-4 transition-all duration-200 ${
                  status === 'running'
                    ? 'border-blue-500 ring-1 ring-blue-500/20'
                    : status === 'completed'
                    ? 'border-slate-200'
                    : 'opacity-60'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-mono font-semibold px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                      {s.step}
                    </span>
                    <span className="text-xs font-semibold text-slate-800">{s.title}</span>
                  </div>
                  {status === 'running' && <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />}
                  {status === 'completed' && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                  {status === 'pending' && <Clock className="w-4 h-4 text-slate-300" />}
                </div>
                <div className="text-xs font-medium text-slate-700">{s.subtitle}</div>
                <div className="text-xs text-slate-500 mt-1 line-clamp-2 leading-relaxed">
                  {status === 'completed' ? s.detail : status === 'running' ? '正在处理当前阶段...' : '等待上游输出'}
                </div>
                {status === 'completed' && (
                  <div className="mt-2.5 pt-2 border-t border-slate-100 text-[11px] font-mono text-slate-500 flex items-center justify-between">
                    <span>状态：完成</span>
                    <span>耗时 {s.duration}</span>
                  </div>
                )}
              </div>
            );
          })}
        </section>

        {/* 双栏知识工作台 */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* 左栏：多模态原稿与权威纠错 */}
          <div className="lg:col-span-5 enterprise-card rounded-lg flex flex-col overflow-hidden">
            <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/70 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <SearchCheck className="w-4 h-4 text-blue-600" />
                <h2 className="text-sm font-semibold text-slate-800">多模态原稿与权威纠错</h2>
              </div>
              <button
                onClick={() => setShowAds(!showAds)}
                className={`text-xs px-2.5 py-1 rounded border transition-colors cursor-pointer ${
                  showAds
                    ? 'bg-amber-50 border-amber-200 text-amber-700 font-medium'
                    : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                {showAds ? '隐藏已剥离广告' : '显示已剥离广告 (1)'}
              </button>
            </div>

            <div className="p-4 space-y-3 max-h-[540px] overflow-y-auto">
              {/* 联网复核术语表 */}
              <div className="p-3 rounded-md bg-slate-50 border border-slate-200 space-y-2">
                <div className="text-xs font-semibold text-slate-700">
                  Function Calling 联网复核术语 ({MOCK_TERMS.length})
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {MOCK_TERMS.map((t) => (
                    <a
                      key={t.corrected}
                      href={t.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 text-[11px] px-2 py-1 rounded bg-white border border-slate-200 hover:border-blue-400 transition-colors"
                    >
                      <span className="line-through text-slate-400">{t.raw}</span>
                      <span className="text-slate-400">→</span>
                      <span className="text-blue-700 font-medium">{t.corrected}</span>
                      <ExternalLink className="w-2.5 h-2.5 text-slate-400" />
                    </a>
                  ))}
                </div>
              </div>

              {/* 分段原稿列表 */}
              {MOCK_SEGMENTS.filter((seg) => showAds || !seg.isAd).map((seg) => (
                <div
                  key={seg.index}
                  className={`p-3.5 rounded-md border transition-colors ${
                    seg.isAd
                      ? 'bg-amber-50/50 border-amber-200'
                      : 'bg-white border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                      {seg.time}
                    </span>
                    {seg.isAd ? (
                      <span className="inline-flex items-center gap-1 text-[11px] text-amber-700 font-medium">
                        <ShieldAlert className="w-3 h-3" />
                        已识别并剥离广告
                      </span>
                    ) : seg.correctedTerm ? (
                      <span className="text-[11px] text-emerald-700 font-medium">
                        已校验：{seg.correctedTerm}
                      </span>
                    ) : null}
                  </div>
                  <p className="text-xs text-slate-700 leading-relaxed">{seg.speech}</p>
                  {seg.ocr && (
                    <div className="mt-2 px-2.5 py-1.5 rounded bg-slate-50 border border-slate-200 text-[11px] font-mono text-slate-600">
                      [OCR] {seg.ocr}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* 右栏：4 维 SKILL 产物预览 */}
          <div className="lg:col-span-7 enterprise-card rounded-lg flex flex-col overflow-hidden">
            <div className="px-4 py-2.5 border-b border-slate-200 bg-slate-50/70 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1 bg-slate-200/70 p-1 rounded-md">
                {[
                  { id: 'markdown_note', label: 'Markdown 笔记', icon: FileText },
                  { id: 'processon_mindmap', label: 'ProcessOn 导图', icon: Network },
                  { id: 'concept_card', label: '概念卡', icon: Layers },
                  { id: 'knowledge_graph', label: '知识图谱', icon: GitBranch },
                ].map((tab) => {
                  const Icon = tab.icon;
                  const active = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id as SkillTab)}
                      className={`flex items-center gap-1.5 px-3 py-1 rounded text-xs font-medium transition-all cursor-pointer ${
                        active
                          ? 'bg-white text-slate-900 shadow-xs'
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      <Icon className="w-3.5 h-3.5" />
                      <span>{tab.label}</span>
                    </button>
                  );
                })}
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={handleCopy}
                  className="h-8 px-3 rounded-md bg-white hover:bg-slate-50 border border-slate-200 text-xs text-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer"
                >
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copied ? '已复制' : '复制'}</span>
                </button>
                <button className="h-8 px-3 rounded-md bg-white hover:bg-slate-50 border border-slate-200 text-xs text-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer">
                  <Download className="w-3.5 h-3.5" />
                  <span>导出</span>
                </button>
              </div>
            </div>

            <div className="p-6 flex-1 max-h-[540px] overflow-y-auto bg-white">
              {liveData ? (
                <pre className="whitespace-pre-wrap text-xs text-slate-700 font-mono leading-relaxed">
                  {liveData.artifacts.find((a) => a.skill_name === activeTab)?.content ||
                    '当前技能暂无返回内容'}
                </pre>
              ) : activeTab === 'markdown_note' && (
                <article className="space-y-4 text-sm text-slate-700 leading-relaxed">
                  <h3 className="text-lg font-semibold text-slate-900">
                    Agentic Workflow 中的 Tool Calling 工程实践
                  </h3>
                  <div className="p-3.5 rounded-md bg-slate-50 border border-slate-200 text-xs text-slate-600">
                    <strong className="text-slate-900">核心摘要：</strong>
                    本视频系统拆解了大模型 Tool Calling 与传统 REST API 的本质差异，并给出了结合 Pydantic、json_repair 与推理模型 &lt;think&gt; 标签剥离的工业级容错方案。
                  </div>
                  <div className="space-y-1.5">
                    <h4 className="text-sm font-semibold text-slate-900">
                      1. Tool Calling 核心机制 <span className="font-mono text-xs text-blue-600 ml-1">[00:00]</span>
                    </h4>
                    <p className="text-xs text-slate-600">
                      模型并不直接执行外部函数，而是输出结构化的函数名与 JSON 参数，由宿主调度器（ToolExecutor）执行后回填上下文。
                    </p>
                  </div>
                  <div className="space-y-1.5">
                    <h4 className="text-sm font-semibold text-slate-900">
                      2. 结构化输出容错防线 <span className="font-mono text-xs text-blue-600 ml-1">[01:13]</span>
                    </h4>
                    <ul className="list-disc list-inside text-xs text-slate-600 space-y-1">
                      <li>使用 <code className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">Pydantic</code> 定义强类型契约。</li>
                      <li>配合 <code className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">json_repair</code> 修复大模型偶发的截断或脏 JSON。</li>
                      <li>针对 <code className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">DeepSeek-R1</code> 等推理模型，解析前先剥离 <code className="px-1.5 py-0.5 rounded bg-slate-100">&lt;think&gt;</code> 标签。</li>
                    </ul>
                  </div>
                </article>
              )}

              {activeTab === 'processon_mindmap' && (
                <div className="space-y-3">
                  <div className="text-xs text-slate-500">
                    已生成兼容 ProcessOn 导入的 Markdown 大纲与 POS 节点树：
                  </div>
                  <div className="p-4 rounded-md bg-slate-50 border border-slate-200 font-mono text-xs space-y-2 text-slate-700">
                    <div className="text-blue-700 font-semibold">Agentic Workflow 工程实践</div>
                    <div className="pl-4 border-l border-slate-300 space-y-1.5">
                      <div>├── 1. Tool Calling 机制 [00:00]</div>
                      <div className="pl-4 text-slate-500">└── 宿主调度器执行与上下文回填</div>
                      <div>├── 2. 结构化输出容错 [01:13]</div>
                      <div className="pl-4 text-slate-500">├── Pydantic 强类型契约</div>
                      <div className="pl-4 text-slate-500">└── json_repair 脏数据修复</div>
                      <div>└── 3. 推理模型适配 [02:06]</div>
                      <div className="pl-4 text-slate-500">└── DeepSeek-R1 &lt;think&gt; 标签剥离</div>
                    </div>
                  </div>
                </div>
              )}

              {activeTab === 'concept_card' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                  {MOCK_TERMS.map((t) => (
                    <div
                      key={t.corrected}
                      className="p-4 rounded-md bg-white border border-slate-200 hover:border-blue-300 transition-colors space-y-2"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-slate-900">{t.corrected}</span>
                        <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium">
                          置信度 {t.conf}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 leading-relaxed">
                        已通过联网权威检索核验，可用于 Anki / Obsidian 闪卡记忆与术语索引。
                      </p>
                    </div>
                  ))}
                </div>
              )}

              {activeTab === 'knowledge_graph' && (
                <div className="space-y-2.5">
                  <div className="text-xs text-slate-500 mb-2">
                    抽取核心实体-关系三元组（Entity - Relation - Entity）：
                  </div>
                  {[
                    ['Tool Calling', '依赖', 'Pydantic Schema'],
                    ['DeepSeek-R1', '前置处理', '<think> 标签剥离'],
                    ['json_repair', '保障', '结构化输出解析成功率'],
                  ].map(([s, p, o], idx) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between p-3 rounded-md bg-slate-50 border border-slate-200 text-xs"
                    >
                      <span className="px-2.5 py-1 rounded bg-white border border-slate-200 text-slate-800 font-medium">
                        {s}
                      </span>
                      <span className="text-slate-500 font-mono">── {p} ──▶</span>
                      <span className="px-2.5 py-1 rounded bg-blue-50 border border-blue-200 text-blue-700 font-medium">
                        {o}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
