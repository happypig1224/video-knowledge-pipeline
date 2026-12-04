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
  Inbox,
} from 'lucide-react';

type PipelineStage = 'idle' | 'running' | 'done';
type SkillTab = 'markdown_note' | 'processon_mindmap' | 'concept_card' | 'knowledge_graph';

interface TranscriptSegment {
  index: number;
  start: number;
  end: number;
  speech_text: string;
  ocr_text: string;
}

interface VerifiedTerm {
  raw: string;
  corrected: string;
  definition: string;
  source_url: string;
  confidence: number;
}

interface SkillArtifact {
  skill_name: string;
  filename: string;
  content: string;
}

interface PipelineResult {
  title: string;
  summary: string;
  clean_segments: TranscriptSegment[];
  removed_ads: TranscriptSegment[];
  verified_terms: VerifiedTerm[];
  artifacts: SkillArtifact[];
}

const STAGES = [
  { id: 'adapters', step: '01', title: 'Source Adapter', subtitle: '平台适配与字幕直拉' },
  { id: 'extractors', step: '02', title: 'Multimodal Extractor', subtitle: 'ASR / 关键帧 OCR 对齐' },
  { id: 'refiner', step: '03', title: 'Agent Refiner', subtitle: '联网权威复核与纠错' },
  { id: 'synthesizer', step: '04', title: 'SKILL Synthesizer', subtitle: '四维知识产物生成' },
];

const formatTime = (sec: number) => {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
};

export function App() {
  const [url, setUrl] = useState('');
  const [stage, setStage] = useState<PipelineStage>('idle');
  const [activeTab, setActiveTab] = useState<SkillTab>('markdown_note');
  const [showAds, setShowAds] = useState(false);
  const [copied, setCopied] = useState(false);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [liveData, setLiveData] = useState<PipelineResult | null>(null);

  useEffect(() => {
    fetch('http://localhost:8000/api/health')
      .then((r) => setBackendOnline(r.ok))
      .catch(() => setBackendOnline(false));
  }, []);

  const detectedPlatform = !url.trim()
    ? '待输入'
    : url.includes('bilibili.com') || url.includes('b23.tv')
    ? 'Bilibili'
    : url.includes('weixin') || url.includes('channels')
    ? '微信视频号'
    : '本地媒体';

  const runPipeline = async () => {
    if (!url.trim()) return;
    setApiError(null);
    setStage('running');
    try {
      const resp = await fetch('http://localhost:8000/api/pipeline/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: url.trim() }),
      });
      if (!resp.ok) {
        const errBody = await resp.json().catch(() => ({}));
        throw new Error(errBody.detail || `HTTP ${resp.status}`);
      }
      const data: PipelineResult = await resp.json();
      setLiveData(data);
      setStage('done');
    } catch (err) {
      setApiError(err instanceof Error ? err.message : '后端接口调用失败');
      setStage('idle');
    }
  };

  const currentArtifact = liveData?.artifacts.find((a) => a.skill_name === activeTab);

  const handleCopy = () => {
    if (!currentArtifact?.content) return;
    navigator.clipboard.writeText(currentArtifact.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleExport = () => {
    if (!currentArtifact) return;
    const blob = new Blob([currentArtifact.content], { type: 'text/plain;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = currentArtifact.filename;
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const displayedSegments = liveData
    ? showAds
      ? [...liveData.clean_segments, ...liveData.removed_ads].sort((a, b) => a.index - b.index)
      : liveData.clean_segments
    : [];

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
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border font-medium ${
                backendOnline
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-rose-50 text-rose-700 border-rose-200'
              }`}
            >
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  backendOnline ? 'bg-emerald-500' : 'bg-rose-500'
                }`}
              />
              {backendOnline === null ? '检测后端中...' : backendOnline ? '后端已连接' : '后端未连接'}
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
                输入 B 站链接或本地已解密视频路径，实时调用后端四层管道完成原稿提取、联网纠错与知识生成
              </p>
            </div>
            <span className="inline-flex items-center text-xs px-2.5 py-1 rounded bg-blue-50 text-blue-700 border border-blue-200 font-medium self-start sm:self-auto">
              识别来源：{detectedPlatform}
            </span>
          </div>

          <div className="flex flex-col sm:flex-row gap-2.5">
            <div className="relative flex-1">
              <Link2 className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="粘贴 B 站 BV 链接（如 https://www.bilibili.com/video/BV...）或本地 MP4 路径..."
                className="w-full h-10 pl-9 pr-3.5 rounded-md bg-white border border-slate-300 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-600/15 transition-all"
              />
            </div>

            <button
              onClick={runPipeline}
              disabled={stage === 'running' || !url.trim()}
              className="h-10 px-5 rounded-md bg-blue-600 hover:bg-blue-700 active:bg-blue-800 disabled:opacity-50 text-sm font-medium text-white flex items-center justify-center gap-2 transition-colors cursor-pointer shrink-0"
            >
              {stage === 'running' ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>提炼中...</span>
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
            <div className="mt-3 px-3 py-2 rounded-md bg-rose-50 border border-rose-200 text-xs text-rose-700">
              执行失败：{apiError}
            </div>
          )}
        </section>

        {/* 四层管道状态条 */}
        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
          {STAGES.map((s) => (
            <div
              key={s.id}
              className={`enterprise-card rounded-lg p-4 flex flex-col justify-between transition-all ${
                stage === 'running' ? 'border-blue-400' : stage === 'idle' ? 'opacity-70' : ''
              }`}
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-mono font-semibold px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                      {s.step}
                    </span>
                    <span className="text-xs font-semibold text-slate-800">{s.title}</span>
                  </div>
                  {stage === 'running' && <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />}
                  {stage === 'done' && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                  {stage === 'idle' && <Clock className="w-4 h-4 text-slate-300" />}
                </div>
                <div className="text-xs font-medium text-slate-700">{s.subtitle}</div>
              </div>
              <div className="mt-3 pt-2 border-t border-slate-100 text-[11px] font-mono text-slate-500">
                状态：{stage === 'running' ? '处理中' : stage === 'done' ? '已完成' : '待命'}
              </div>
            </div>
          ))}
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
              {liveData && (
                <button
                  onClick={() => setShowAds(!showAds)}
                  className={`text-xs px-2.5 py-1 rounded border transition-colors cursor-pointer ${
                    showAds
                      ? 'bg-amber-50 border-amber-200 text-amber-700 font-medium'
                      : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {showAds ? '隐藏已剥离广告' : `显示已剥离广告 (${liveData.removed_ads.length})`}
                </button>
              )}
            </div>

            <div className="p-4 space-y-3 h-[520px] overflow-y-auto">
              {!liveData ? (
                <div className="h-full flex flex-col items-center justify-center text-slate-400 text-xs gap-2">
                  <Inbox className="w-8 h-8 text-slate-300" />
                  <span>暂无原稿数据，请输入链接并点击「开始提炼」</span>
                </div>
              ) : (
                <>
                  {liveData.verified_terms.length > 0 && (
                    <div className="p-3 rounded-md bg-slate-50 border border-slate-200 space-y-2">
                      <div className="text-xs font-semibold text-slate-700">
                        Function Calling 联网复核术语 ({liveData.verified_terms.length})
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {liveData.verified_terms.map((t) => (
                          <a
                            key={t.corrected}
                            href={t.source_url || '#'}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1.5 text-[11px] px-2 py-1 rounded bg-white border border-slate-200 hover:border-blue-400 transition-colors"
                          >
                            <span className="line-through text-slate-400">{t.raw}</span>
                            <span className="text-slate-400">→</span>
                            <span className="text-blue-700 font-medium">{t.corrected}</span>
                            {t.source_url && <ExternalLink className="w-2.5 h-2.5 text-slate-400" />}
                          </a>
                        ))}
                      </div>
                    </div>
                  )}

                  {displayedSegments.map((seg) => {
                    const isAd = liveData.removed_ads.some((ad) => ad.index === seg.index);
                    return (
                      <div
                        key={seg.index}
                        className={`p-3.5 rounded-md border ${
                          isAd ? 'bg-amber-50/50 border-amber-200' : 'bg-white border-slate-200'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1.5">
                          <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                            {formatTime(seg.start)} - {formatTime(seg.end)}
                          </span>
                          {isAd && (
                            <span className="inline-flex items-center gap-1 text-[11px] text-amber-700 font-medium">
                              <ShieldAlert className="w-3 h-3" />
                              已识别并剥离广告
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-700 leading-relaxed">{seg.speech_text}</p>
                        {seg.ocr_text && (
                          <div className="mt-2 px-2.5 py-1.5 rounded bg-slate-50 border border-slate-200 text-[11px] font-mono text-slate-600">
                            [OCR] {seg.ocr_text}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </>
              )}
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
                        active ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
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
                  disabled={!currentArtifact}
                  className="h-8 px-3 rounded-md bg-white hover:bg-slate-50 disabled:opacity-40 border border-slate-200 text-xs text-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer"
                >
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copied ? '已复制' : '复制'}</span>
                </button>
                <button
                  onClick={handleExport}
                  disabled={!currentArtifact}
                  className="h-8 px-3 rounded-md bg-white hover:bg-slate-50 disabled:opacity-40 border border-slate-200 text-xs text-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>导出</span>
                </button>
              </div>
            </div>

            <div className="p-6 h-[520px] overflow-y-auto bg-white">
              {!liveData ? (
                <div className="h-full flex flex-col items-center justify-center text-slate-400 text-xs gap-2">
                  <Inbox className="w-8 h-8 text-slate-300" />
                  <span>等待后端生成四维知识产物</span>
                </div>
              ) : activeTab === 'markdown_note' ? (
                <article className="space-y-3 text-sm text-slate-700 leading-relaxed">
                  {(currentArtifact?.content || '').split('\n').map((line, i) => {
                    const trimmed = line.trim();
                    if (!trimmed || trimmed === '---') return <hr key={i} className="border-slate-100 my-2" />;
                    if (trimmed.startsWith('# '))
                      return <h2 key={i} className="text-lg font-bold text-slate-900 pb-1 border-b border-slate-100">{trimmed.slice(2)}</h2>;
                    if (trimmed.startsWith('## '))
                      return <h3 key={i} className="text-base font-semibold text-slate-900 pt-2">{trimmed.slice(3)}</h3>;
                    if (trimmed.startsWith('### '))
                      return <h4 key={i} className="text-sm font-semibold text-blue-700 pt-1">{trimmed.slice(4)}</h4>;
                    if (trimmed.startsWith('- '))
                      return <li key={i} className="ml-4 list-disc text-xs text-slate-700">{trimmed.slice(2).replace(/\*\*(.*?)\*\*/g, '$1')}</li>;
                    return <p key={i} className="text-xs text-slate-700">{trimmed.replace(/\*\*(.*?)\*\*/g, '$1')}</p>;
                  })}
                </article>
              ) : activeTab === 'processon_mindmap' ? (
                <div className="space-y-2">
                  {(currentArtifact?.content || '').split('\n').map((line, i) => {
                    const t = line.trim();
                    if (!t) return null;
                    if (t.startsWith('# '))
                      return <div key={i} className="px-3.5 py-2 rounded-md bg-blue-600 text-white text-sm font-semibold">{t.slice(2)}</div>;
                    if (t.startsWith('## '))
                      return <div key={i} className="ml-4 pl-3 border-l-2 border-blue-300 py-1 text-xs font-semibold text-slate-900">{t.slice(3)}</div>;
                    if (t.startsWith('### '))
                      return <div key={i} className="ml-8 pl-3 border-l-2 border-slate-200 py-0.5 text-xs font-medium text-blue-700">{t.slice(4)}</div>;
                    return <div key={i} className="ml-12 text-xs text-slate-600 py-0.5">• {t.replace(/^[-*]\s*/, '')}</div>;
                  })}
                </div>
              ) : activeTab === 'concept_card' ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                  {(() => {
                    try {
                      const raw = (currentArtifact?.content || '[]').replace(/^```json\s*/i, '').replace(/```$/, '');
                      const cards = JSON.parse(raw);
                      return Array.isArray(cards) ? cards.map((c: { term?: string; definition?: string; context_timestamp?: string }, idx: number) => (
                        <div key={idx} className="p-4 rounded-md bg-slate-50 border border-slate-200 space-y-2">
                          <div className="flex items-center justify-between">
                            <span className="text-sm font-semibold text-slate-900">{c.term || '概念'}</span>
                            {c.context_timestamp && (
                              <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200">
                                {c.context_timestamp}
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-slate-600 leading-relaxed">{c.definition}</p>
                        </div>
                      )) : null;
                    } catch {
                      return <pre className="whitespace-pre-wrap text-xs text-slate-700">{currentArtifact?.content}</pre>;
                    }
                  })()}
                </div>
              ) : (
                <div className="space-y-2.5">
                  {(() => {
                    try {
                      const raw = (currentArtifact?.content || '{}').replace(/^```json\s*/i, '').replace(/```$/, '');
                      const data = JSON.parse(raw);
                      const triples = data.triples || [];
                      return triples.map((t: { subject: string; predicate: string; object: string }, idx: number) => (
                        <div key={idx} className="flex items-center justify-between p-3 rounded-md bg-slate-50 border border-slate-200 text-xs gap-2">
                          <span className="px-2.5 py-1 rounded bg-white border border-slate-200 text-slate-800 font-medium">{t.subject}</span>
                          <span className="text-slate-500 font-mono shrink-0">── {t.predicate} ──▶</span>
                          <span className="px-2.5 py-1 rounded bg-blue-50 border border-blue-200 text-blue-700 font-medium">{t.object}</span>
                        </div>
                      ));
                    } catch {
                      return <pre className="whitespace-pre-wrap text-xs text-slate-700">{currentArtifact?.content}</pre>;
                    }
                  })()}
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
