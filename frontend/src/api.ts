import { getToken } from "./auth";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export class ApiRequestError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
  ) {
    super(message);
  }
}

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (init.body) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new ApiRequestError(
      payload.message ?? `Request failed with status ${response.status}`,
      response.status,
      payload.code,
    );
  }
  return payload as T;
}

export async function apiBlob(path: string): Promise<Blob> {
  const token = getToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, { headers });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new ApiRequestError(
      payload.message ?? `Request failed with status ${response.status}`,
      response.status,
      payload.code,
    );
  }
  return response.blob();
}

export interface PagedResponse<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
  pages: number;
}

export interface Greenhouse {
  id: string;
  greenhouse_code: string;
  name: string;
  location_label: string;
  source_type: string;
  zone_count: number;
}

export interface SensorSummary {
  metric: string;
  unit: string;
  total_count: number;
  valid_count: number;
  missing_count: number;
  offline_count: number;
  outlier_count: number;
  conflict_count: number;
  mean: number | null;
  min: number | null;
  max: number | null;
  latest_observed_at: string | null;
}

export interface SensorPoint {
  observed_at: string;
  value: number | null;
  unit: string;
  quality_flag: string;
  source_type: string;
}

export interface Evidence {
  question?: string;
  status?: string;
  confidence?: number | null;
  recommendation?: string;
  sensor_facts?: Array<Record<string, unknown>>;
  vision_facts?: Array<Record<string, unknown>>;
  knowledge_citations?: Array<Record<string, unknown>>;
  farm_events?: Array<Record<string, unknown>>;
  risk_facts?: Array<Record<string, unknown>>;
  missing_evidence?: string[];
  conflicting_evidence?: string[];
  audit_version?: number;
}
