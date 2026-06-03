import type { GeoEvent } from "../timelineTypes";
import { fetchJson } from "./api";

export type DuckPointVisibility = "draft" | "published" | "hidden";
export type DuckPointStatus = "unverified" | "verified" | "disputed" | "false";

export type DuckNewsItem = {
  news_id?: string;
  source_name: string;
  url: string;
  published_at: string;
  summary: string;
};

export type DuckPoint = {
  point_id: string;
  title: string;
  description: string;
  latitude: number;
  longitude: number;
  status: DuckPointStatus;
  visibility: DuckPointVisibility;
  event_time: string;
  location_text: string | null;
  point_type: string;
  news: DuckNewsItem[];
  created_at: string;
  updated_at: string;
};

export type DuckPointPayload = {
  title: string;
  description: string;
  latitude: number;
  longitude: number;
  status: DuckPointStatus;
  visibility: DuckPointVisibility;
  event_time: string;
  location_text: string | null;
  point_type: string;
  news: DuckNewsItem[];
};

export type DuckPointPositionPayload = {
  latitude: number;
  longitude: number;
};

export const DUCK_ADMIN_TOKEN_STORAGE_KEY = "duck-search-admin-token";

export async function fetchPublicDuckPoints() {
  return fetchJson<DuckPoint[]>("/v1/duck/points");
}

export async function fetchAdminDuckPoints(token: string) {
  return fetchJson<DuckPoint[]>("/v1/duck/admin/points", {
    headers: adminHeaders(token)
  });
}

export async function verifyDuckAdminToken(token: string) {
  return fetchJson<{ status: string }>("/v1/duck/admin/session", {
    headers: adminHeaders(token)
  });
}

export async function createDuckPoint(token: string, payload: DuckPointPayload) {
  return fetchJson<DuckPoint>("/v1/duck/admin/points", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...adminHeaders(token)
    },
    body: JSON.stringify(payload)
  });
}

export async function updateDuckPoint(token: string, pointId: string, payload: Partial<DuckPointPayload>) {
  return fetchJson<DuckPoint>(`/v1/duck/admin/points/${pointId}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...adminHeaders(token)
    },
    body: JSON.stringify(payload)
  });
}

export async function updateDuckPointPosition(
  token: string,
  pointId: string,
  payload: DuckPointPositionPayload
) {
  return fetchJson<DuckPoint>(`/v1/duck/admin/points/${pointId}/position`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...adminHeaders(token)
    },
    body: JSON.stringify(payload)
  });
}

export function duckPointToEvent(point: DuckPoint): GeoEvent {
  return {
    event_id: point.point_id,
    title: point.title,
    summary: point.description,
    category: "disaster",
    event_type: point.point_type,
    event_subtype: null,
    event_time: point.event_time,
    report_time: point.news[0]?.published_at ?? point.event_time,
    location_text: point.location_text ?? point.title,
    country: "China",
    admin_area: "Wuhan",
    geometry: { type: "Point", coordinates: [point.longitude, point.latitude] },
    uncertainty_radius_km: uncertaintyRadius(point.point_type),
    location_precision_level: "exact_coordinate",
    location_confidence: confidenceForStatus(point.status),
    event_confidence: confidenceForStatus(point.status),
    source_count: point.news.length,
    sources: point.news.map((news) => ({
      source_name: news.source_name,
      url: news.url,
      published_at: news.published_at,
      source_type: "news",
      summary: news.summary
    })),
    affected_objects: ["duck_flock"],
    object_ids: [],
    observation_ids: [],
    related_markets: [],
    status: point.status,
    human_review_required: point.status !== "verified",
    provenance: null
  };
}

export function sortDuckEvents(events: GeoEvent[]) {
  return events.slice().sort((a, b) => new Date(b.event_time).getTime() - new Date(a.event_time).getTime());
}

export function adminHeaders(token: string) {
  return { Authorization: `Bearer ${token}` };
}

function confidenceForStatus(status: DuckPointStatus) {
  if (status === "verified") return 0.92;
  if (status === "disputed") return 0.48;
  if (status === "false") return 0.2;
  return 0.72;
}

function uncertaintyRadius(pointType: string) {
  if (pointType === "duck_origin") return 3;
  if (pointType === "suspected_area") return 2.5;
  if (pointType === "recovery_progress") return 12;
  return 1.2;
}
