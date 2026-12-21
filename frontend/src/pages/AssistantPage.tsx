import { useZone } from "../zone";
import type {SensorSummary} from "../api";
import { Bot, ChevronRight, Image as ImageIcon, Send, Server } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { apiRequest, type Evidence, type PagedResponse } from "../api";
import { EvidenceDrawer } from "../components/EvidenceDrawer";
import { StatusBadge } from "../components/StatusBadge";
import { useImageObjectUrl } from "../hooks/useImageObjectUrl";


interface Readiness {
  status: "ready" | "degraded";
  database: boolean;
  ollama: boolean;
  text_model: boolean;
  vision_model: boolean;
}

interface ImageOption {
  id: string;
  external_id: string;
  original_label: string | null;
}

interface DegradedTool {
  tool_name: string;
  status: string;
  error: string | null;
}

interface TraceItem {
  tool_name: string;
  status: string;
  duration_ms?: number;
}

interface AskResponse {
  session_id: string;
  answer: string;
  evidence: Evidence;
  degraded_tools: DegradedTool[];
  tool_trace: TraceItem[];
}


function readinessText(readiness: Readiness | null): string {
  if (!readiness) return "正在检查本地服务";
  if (readiness.status === "ready") return "本地模型与服务就绪";
  if (!readiness.database) return "数据库暂不可用";
  if (!readiness.ollama) return "Ollama 暂不可用，将使用其他证据回答";
  return "部分模型未就绪，将按可用证据回答";
}


export function AssistantPage() {
  const {zone} = useZone();
  const [humidity, setHumidity] = useState<SensorSummary>();
  useEffect(() => {
    apiRequest<{items: SensorSummary[]}>('/zones/' + zone.id + '/sensor-summary')
      .then(data => setHumidity(data.items?.find(s => s.metric === "air_humidity")))
      .catch(() => setHumidity(undefined));
  }, [zone.id]);
  const [question, setQuestion] = useState(
    zone.name + "湿度很高，叶片有点发黄，昨天喷过叶面肥，要不要开风机？",
  );
  const [response, setResponse] = useState<AskResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [imageId, setImageId] = useState("");
  const [images, setImages] = useState<ImageOption[]>([]);
  const [readiness, setReadiness] = useState<Readiness | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [correctionText, setCorrectionText] = useState("不是浇水，是喷了叶面肥。");
  const [correcting, setCorrecting] = useState(false);
  const { objectUrl: selectedImageUrl, error: selectedImageError } =
    useImageObjectUrl(imageId || null);

  useEffect(() => {
    apiRequest<PagedResponse<ImageOption>>(
      "/images?page=1&page_size=20&source_type=public",
    )
      .then((imageResponse) => {
        setImages(imageResponse.items);
        setImageId("");
      })
      .catch((reason: Error) => setError(reason.message));
  }, []);

  useEffect(() => {
    apiRequest<Readiness>("/system/readiness")
      .then(setReadiness)
      .catch(() => setReadiness(null));
  }, []);

  async function submitQuestion(body: Record<string, unknown>) {
    const result = await apiRequest<AskResponse>("/assistant/ask", {
      method: "POST",
      body: JSON.stringify({
        zone_id: zone.id,
        use_model: readiness?.text_model === true,
        ...body,
      }),
    });
    setResponse(result);
    setDrawerOpen(false);
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await submitQuestion({
        question,
        image_id: imageId || null,
      });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "助手运行失败");
    } finally {
      setLoading(false);
    }
  }

  async function handleCorrection() {
    const eventRecord = response?.evidence.farm_events?.[0] as
      | { id?: string }
      | undefined;
    if (!response || !eventRecord?.id) {
      setError("当前证据中没有可修正的农事事件。");
      return;
    }
    setError("");
    setCorrecting(true);
    try {
      await submitQuestion({
        session_id: response.session_id,
        question: correctionText,
        image_id: null,
        corrects_event_id: eventRecord.id,
      });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "纠错失败");
    } finally {
      setCorrecting(false);
    }
  }

  const visionUnavailable = response?.degraded_tools?.some(
    (item) => item.tool_name === "analyze_tomato_leaf",
  );

  return (
    <div className="assistant-workspace">
      <aside className="assistant-context">
        <div className="context-heading">
          <span className="page-context">现场上下文</span>
          <h2>{zone.name}</h2>
          <p>{zone.stage} · 固定演示快照</p>
        </div>
        <div className="context-reading">
          <span>空气湿度 · 14 天均值</span>
          <strong>{humidity?.mean ?? "—"}</strong>
          <em>%</em>
          <small>有效读数 {humidity?.valid_count ?? "—"} / {humidity?.total_count ?? "—"}</small>
        </div>
        <dl>
          <dt>传感器</dt>
          <dd>模拟快照</dd>
          <dt>图像</dt>
          <dd>PlantDoc 公共数据</dd>
          <dt>控制模式</dt>
          <dd>仅生成模拟申请</dd>
        </dl>
        <div className={`service-state ${readiness?.status === "ready" ? "ready" : ""}`}>
          <span className="status-dot" />
          <div>
            <strong>{readinessText(readiness)}</strong>
            <small>Flask · PostgreSQL · Ollama · MCP</small>
          </div>
        </div>
      </aside>

      <section className="assistant-chat">
        <header className="chat-heading">
          <div>
            <span className="page-context">棚知 Agent</span>
            <h1>用证据回答温室问题</h1>
            <p>按问题检索本地记录和知识片段，缺失证据会单独标明。</p>
          </div>
          <span className="model-chip">{readiness?.text_model ? "Qwen3-4B" : "规则模式"}</span>
        </header>

        <div className="conversation">
          <article className="message system-message">
            <Bot size={18} />
            <div>
              <strong>工作方式</strong>
              <p>
                普通问题只读取传感器、图像和本地规范；只有明确要求记录或提交申请时才写入数据。任何设备动作都需要管理员批准。
              </p>
            </div>
          </article>

          {response && (
            <>
              <article className="user-message">
                <span>本次巡检问题</span>
                <p>{response.evidence.question ?? question}</p>
              </article>
              {visionUnavailable && (
                <div className="degraded-warning">
                  <span>视觉模型暂不可用，已使用其他证据回答</span>
                  <small>回答仍保留传感器、知识和缺失证据，必要时可稍后重试。</small>
                </div>
              )}
              <article className="message agent-message">
                <div className="message-meta">
                  <strong>棚知建议</strong>
                  <span className="model-chip">
                    v{response.evidence.audit_version ?? 1}
                  </span>
                  <StatusBadge
                    status={
                      response.evidence.status ?? "insufficient_evidence"
                    }
                  />
                </div>
                <p>{response.answer}</p>
                <div className="answer-actions">
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => setDrawerOpen(true)}
                    aria-label="打开证据抽屉"
                  >
                    查看证据与工具轨迹 <ChevronRight size={16} />
                  </button>
                  <Link
                    className="text-link"
                    to={`/admin/evidence/${response.session_id}`}
                  >
                    打开完整证据页
                  </Link>
                </div>
                {response.evidence.farm_events?.[0] && (
                  <div className="correction-box">
                    <label>
                      修正刚才的农事记录
                      <input
                        value={correctionText}
                        onChange={(event) =>
                          setCorrectionText(event.target.value)
                        }
                      />
                    </label>
                    <button
                      className="primary-button compact"
                      type="button"
                      disabled={correcting}
                      onClick={handleCorrection}
                    >
                      {correcting ? "正在重新取证…" : "提交修正并重新推理"}
                    </button>
                  </div>
                )}
              </article>
            </>
          )}
        </div>

        {error && <div className="form-error">{error}</div>}

        <form className="chat-composer" onSubmit={handleSubmit}>
          <div className="selected-image">
            <div className="selected-image-preview">
              {selectedImageUrl ? (
                <img src={selectedImageUrl} alt="当前选择的叶片图像" />
              ) : (
                <ImageIcon size={24} />
              )}
            </div>
            <div>
              <span>图像证据</span>
              <select
                aria-label="图像证据"
                value={imageId}
                onChange={(event) => setImageId(event.target.value)}
              >
                <option value="">不附加图像</option>
                {images.map((image) => (
                  <option key={image.id} value={image.external_id}>
                    {image.external_id} · {image.original_label ?? "未标注"}
                  </option>
                ))}
              </select>
              {selectedImageError && <small>{selectedImageError}</small>}
            </div>
          </div>
          <label>
            巡检问题
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              rows={3}
            />
          </label>
          <div className="composer-footer">
            <span>
              <Server size={14} /> {readiness?.text_model ? "使用本地模型与工具" : "规则模式 · 数据库工具可用"}
            </span>
            <button className="primary-button" disabled={loading} type="submit">
              {loading ? "正在取证…" : "开始取证"} <Send size={16} />
            </button>
          </div>
        </form>
      </section>

      {drawerOpen && response && (
        <EvidenceDrawer
          evidence={response.evidence}
          toolTrace={response.tool_trace}
          onClose={() => setDrawerOpen(false)}
        />
      )}
    </div>
  );
}
