import { ChevronLeft, ChevronRight, ExternalLink, X } from "lucide-react";
import { useEffect } from "react";

import { useImageObjectUrl } from "../hooks/useImageObjectUrl";
import { StatusBadge } from "./StatusBadge";


export interface ImageRecord {
  id: string;
  external_id: string;
  sha256: string;
  captured_at: string | null;
  original_label: string | null;
  caption: string | null;
  license: string;
  source_url: string;
  source_version: string;
  source_type: string;
  content_url: string;
  confidence: number | null;
  vision_status: string | null;
  vision_observation: unknown[] | null;
  vision_limitations: string | null;
}

interface ImageLightboxProps {
  images: ImageRecord[];
  activeIndex: number;
  onClose: () => void;
  onChange: (index: number) => void;
}


const SOURCE_TYPE_LABELS: Record<string, string> = {
  public: "公共图像数据",
  mock: "模拟图像数据",
  derived: "派生图像数据",
};


function readObservation(value: unknown): string {
  if (typeof value === "string") return value;
  if (value && typeof value === "object") {
    const record = value as Record<string, unknown>;
    for (const key of ["text", "observation", "summary", "label"]) {
      if (typeof record[key] === "string") return record[key];
    }
    return JSON.stringify(value);
  }
  return String(value ?? "无观察记录");
}


export function uniqueObservations(values: unknown[] | null): string[] {
  const observations: string[] = [];
  const seen = new Set<string>();

  for (const value of values ?? []) {
    for (const segment of readObservation(value).split(/[。；;\n]+/)) {
      const observation = segment.trim();
      const key = observation.replace(/\s+/g, " ").toLocaleLowerCase();
      if (!observation || seen.has(key)) continue;
      seen.add(key);
      observations.push(observation);
    }
  }

  return observations;
}


function sourceHost(sourceUrl: string): string {
  try {
    return new URL(sourceUrl).host;
  } catch {
    return "来源记录";
  }
}


function compactVersion(version: string): string {
  if (version.length <= 48) return version;
  return `${version.slice(0, 20)}…${version.slice(-12)}`;
}


export function ImageLightbox({
  images,
  activeIndex,
  onClose,
  onChange,
}: ImageLightboxProps) {
  const image = images[activeIndex];
  const { objectUrl, error } = useImageObjectUrl(image?.external_id ?? null);
  const observations = uniqueObservations(image?.vision_observation ?? null);
  const limitations = uniqueObservations([
    image?.vision_limitations ?? "仅作辅助观察，不进行病害确诊",
  ]);

  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
      if (event.key === "ArrowLeft" && activeIndex > 0) onChange(activeIndex - 1);
      if (event.key === "ArrowRight" && activeIndex < images.length - 1) {
        onChange(activeIndex + 1);
      }
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [activeIndex, images.length, onChange, onClose]);

  if (!image) return null;

  return (
    <div
      className="image-lightbox"
      role="dialog"
      aria-modal="true"
      aria-labelledby="image-detail-title"
    >
      <button className="lightbox-close" type="button" onClick={onClose} aria-label="关闭图像详情">
        <X size={20} />
      </button>
      {activeIndex > 0 && (
        <button
          className="lightbox-nav previous"
          type="button"
          onClick={() => onChange(activeIndex - 1)}
          aria-label="上一张图像"
        >
          <ChevronLeft size={22} />
        </button>
      )}
      {activeIndex < images.length - 1 && (
        <button
          className="lightbox-nav next"
          type="button"
          onClick={() => onChange(activeIndex + 1)}
          aria-label="下一张图像"
        >
          <ChevronRight size={22} />
        </button>
      )}
      <div className="image-lightbox-stage">
        {objectUrl ? (
          <img src={objectUrl} alt={image.original_label ?? image.external_id} />
        ) : (
          <p>{error || "正在读取图像…"}</p>
        )}
      </div>
      <aside className="image-lightbox-detail">
        <span className="page-context">{image.external_id}</span>
        <h2 id="image-detail-title">图像来源与视觉证据</h2>
        <p>{image.caption ?? image.original_label ?? "尚无描述"}</p>
        {image.vision_status && <StatusBadge status={image.vision_status} />}
        <dl>
          <dt>原始类别</dt>
          <dd>{image.original_label ?? "未标注"}</dd>
          <dt>采集时间</dt>
          <dd>{image.captured_at ?? "未提供"}</dd>
          <dt>视觉置信度</dt>
          <dd>{image.confidence ?? "无"}</dd>
          <dt>来源</dt>
          <dd>
            <a href={image.source_url} target="_blank" rel="noreferrer">
              打开图像来源 <ExternalLink size={13} />
            </a>
            <span className="detail-source-note">
              {SOURCE_TYPE_LABELS[image.source_type] ?? "图像来源"} ·{" "}
              {sourceHost(image.source_url)}
            </span>
          </dd>
          <dt>来源版本</dt>
          <dd className="version-value" title={image.source_version}>
            {compactVersion(image.source_version)}
          </dd>
          <dt>许可</dt>
          <dd>{image.license}</dd>
          <dt>SHA-256</dt>
          <dd className="hash-value" title={image.sha256}>
            {image.sha256}
          </dd>
          <dt>可见观察</dt>
          <dd>
            {observations.length ? (
              <ul className="observation-list">
                {observations.map((observation) => (
                  <li key={observation}>{observation}</li>
                ))}
              </ul>
            ) : (
              "暂无视觉观察"
            )}
          </dd>
          <dt>观察限制</dt>
          <dd>
            <ul className="observation-list">
              {limitations.map((limitation) => (
                <li key={limitation}>{limitation}</li>
              ))}
            </ul>
          </dd>
        </dl>
      </aside>
    </div>
  );
}
