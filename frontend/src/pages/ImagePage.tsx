import { useEffect, useState } from "react";

import { apiRequest, type PagedResponse } from "../api";
import { EmptyState } from "../components/EmptyState";
import { ImageLightbox, type ImageRecord } from "../components/ImageLightbox";
import { PageHeader } from "../components/PageHeader";
import { Pagination } from "../components/Pagination";
import { StatusBadge } from "../components/StatusBadge";
import { useImageObjectUrl } from "../hooks/useImageObjectUrl";


interface ThumbnailProps {
  image: ImageRecord;
  onOpen: () => void;
}


function ImageThumbnail({ image, onOpen }: ThumbnailProps) {
  const { objectUrl, error } = useImageObjectUrl(image.external_id);
  return (
    <button
      className="image-thumbnail"
      type="button"
      onClick={onOpen}
      aria-label={`查看图像 ${image.external_id}`}
    >
      {objectUrl ? (
        <img src={objectUrl} alt={image.original_label ?? image.external_id} />
      ) : (
        <span>{error || "正在加载图像…"}</span>
      )}
    </button>
  );
}


export function ImagePage() {
  const [items, setItems] = useState<ImageRecord[]>([]);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [label, setLabel] = useState("");
  const [sourceType, setSourceType] = useState("public");
  const [visionStatus, setVisionStatus] = useState("");
  const [activeIndex, setActiveIndex] = useState<number | null>(null);
  const pageSize = 12;

  useEffect(() => {
    let current = true;
    const query = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
      source_type: sourceType,
    });
    if (label.trim()) query.set("label", label.trim());
    if (visionStatus) query.set("vision_status", visionStatus);
    setError("");
    apiRequest<PagedResponse<ImageRecord>>(`/images?${query.toString()}`)
      .then((response) => {
        if (!current) return;
        setItems(response.items);
        setTotal(response.total);
      })
      .catch((reason: Error) => {if (current) setError(reason.message);});
    return () => {current = false;};
  }, [label, page, sourceType, visionStatus]);

  function updateLabel(value: string) {
    setPage(1);
    setLabel(value);
  }

  return (
    <div className="page-stack">
      <PageHeader
        context="公共图像库"
        title="从图像到可核查的视觉证据"
        description="缩略图来自受保护的本地文件接口。点击图像可查看来源、许可、校验和与视觉模型观察。"
        actions={<span className="data-tag">{total} 张</span>}
      />
      <section className="filter-bar panel" aria-label="图像筛选">
        <label>
          类别检索
          <input
            value={label}
            onChange={(event) => updateLabel(event.target.value)}
            placeholder="例如 leaf、yellow"
          />
        </label>
        <label>
          来源
          <select
            value={sourceType}
            onChange={(event) => {
              setPage(1);
              setSourceType(event.target.value);
            }}
          >
            <option value="">全部来源</option>
            <option value="public">公共数据</option>
            <option value="mock">模拟数据</option>
            <option value="derived">派生数据</option>
          </select>
        </label>
        <label>
          视觉状态
          <select
            value={visionStatus}
            onChange={(event) => {
              setPage(1);
              setVisionStatus(event.target.value);
            }}
          >
            <option value="">全部状态</option>
            <option value="succeeded">分析成功</option>
            <option value="failed">分析失败</option>
            <option value="running">分析中</option>
          </select>
        </label>
      </section>
      {error && <div className="form-error">{error}</div>}
      {!items.length && !error && (
        <EmptyState
          title="没有匹配的图像"
          description="调整类别、来源或视觉状态后重新查看。"
        />
      )}
      {items.length > 0 && (
        <div className="image-grid">
          {items.map((item, index) => (
            <article className="image-card" key={item.id}>
              <ImageThumbnail image={item} onOpen={() => setActiveIndex(index)} />
              <div>
                <strong>{item.original_label ?? "未命名图像"}</strong>
                <p>{item.caption ?? "尚无观察描述"}</p>
                <small>
                  {item.external_id} · {item.license}
                </small>
              </div>
              {item.vision_status && (
                <StatusBadge status={item.vision_status} />
              )}
            </article>
          ))}
        </div>
      )}
      <Pagination
        page={page}
        pageSize={pageSize}
        total={total}
        onPageChange={setPage}
      />
      {activeIndex !== null && (
        <ImageLightbox
          images={items}
          activeIndex={activeIndex}
          onClose={() => setActiveIndex(null)}
          onChange={setActiveIndex}
        />
      )}
    </div>
  );
}
