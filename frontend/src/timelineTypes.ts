export type Geometry = {
  type: string;
  coordinates: any;
};

export type Source = {
  source_name: string;
  url: string;
  published_at: string;
  source_type: string;
  summary?: string;
};

export type RelatedMarket = {
  platform: string;
  market_id: string | null;
  market_title: string;
  relevance_score: number;
  signal_direction: string;
};

export type EventProvenance = {
  provenance_type: "seed_sample" | "extracted_candidate";
  raw_id: string | null;
  source_name: string | null;
  source_type: string | null;
  source_url: string | null;
  published_at: string | null;
  crawled_at: string | null;
  candidate_status: string | null;
  decision_reason: string | null;
  decided_at: string | null;
  extraction_confidence: number | null;
  extraction_notes: string[];
};

export type GeoEvent = {
  event_id: string;
  title: string;
  summary: string;
  category: string;
  event_type: string;
  event_subtype: string | null;
  event_time: string;
  report_time: string;
  location_text: string;
  country: string | null;
  admin_area: string | null;
  geometry: Geometry;
  uncertainty_radius_km: number | null;
  location_precision_level: string;
  location_confidence: number;
  event_confidence: number;
  source_count: number;
  sources: Source[];
  affected_objects: string[];
  object_ids: string[];
  observation_ids: string[];
  related_markets: RelatedMarket[];
  status: string;
  human_review_required: boolean;
  provenance: EventProvenance | null;
};

export type GeoObjectType =
  | "vessel"
  | "port"
  | "corridor"
  | "facility"
  | "energy_asset"
  | "weather_system"
  | "conflict_zone"
  | "logistics_node"
  | "transport_route"
  | "market_topic"
  | "source_actor"
  | "unknown";

export type GeoObject = {
  object_id: string;
  label: string;
  object_type: GeoObjectType;
  aliases: string[];
  description: string | null;
  first_seen_at: string | null;
  last_seen_at: string | null;
  metadata: Record<string, unknown>;
};

export type ObjectObservation = {
  observation_id: string;
  object_id: string;
  event_id: string;
  observed_at: string;
  state: string;
  location_text: string | null;
  geometry: Geometry | null;
  location_confidence: number;
  observation_confidence: number;
  evidence_text: string;
  source_ids: string[];
  metadata: Record<string, unknown>;
};

export type RawSourceItem = {
  raw_id: string;
  source_name: string;
  source_type: string;
  url: string | null;
  title: string | null;
  body: string | null;
  language: string;
  published_at: string | null;
  crawled_at: string | null;
  raw_metadata: Record<string, unknown>;
};

export type TimelineBundle = {
  start_time: string | null;
  end_time: string | null;
  events: GeoEvent[];
  objects: GeoObject[];
  observations: ObjectObservation[];
  raw_sources: RawSourceItem[];
};

export type ExtractedEventCandidate = {
  raw_source: RawSourceItem;
  event: GeoEvent;
  objects: GeoObject[];
  observations: ObjectObservation[];
  extraction_confidence: number;
  extraction_notes: string[];
  human_review_required: boolean;
};

export type CandidateStatus = "candidate" | "accepted" | "rejected";

export type CandidateQueueItem = {
  raw_id: string;
  status: CandidateStatus;
  reason: string | null;
  decided_at: string | null;
  freshness_status: "new" | "updated" | "seen" | "unknown";
  first_seen_at: string | null;
  last_seen_at: string | null;
  seen_count: number;
  candidate: ExtractedEventCandidate;
};

export type CandidateEvidenceCluster = {
  cluster_id: string;
  cluster_key: string;
  event_type: string;
  location_text: string;
  event_date: string;
  candidate_count: number;
  raw_ids: string[];
  source_names: string[];
  status_counts: Record<string, number>;
  freshness_counts: Record<string, number>;
  first_event_time: string;
  last_event_time: string;
  average_event_confidence: number;
  average_location_confidence: number;
  representative: CandidateQueueItem;
};

export type SourceRefreshResult = {
  source_id: string;
  connector: string;
  fetched_count: number;
  new_count: number;
  updated_count: number;
  seen_count: number;
  generated_candidate_count: number;
  total_raw_source_count: number;
  total_candidate_count: number;
  output_path: string;
  refreshed_at: string;
  raw_ids: string[];
};

export type SourceRefreshRun = {
  run_id: string;
  source_id: string;
  connector: string | null;
  query: string | null;
  requested_limit: number;
  status: "completed" | "failed";
  started_at: string;
  completed_at: string;
  duration_ms: number;
  error: string | null;
  result: SourceRefreshResult | null;
};

export type SourceRefreshBatchError = {
  source_id: string;
  error_type: string;
  message: string;
};

export type SourceRefreshBatchResult = {
  batch_id: string;
  started_at: string;
  completed_at: string;
  duration_ms: number;
  requested_count: number;
  completed_count: number;
  failed_count: number;
  results: SourceRefreshResult[];
  errors: SourceRefreshBatchError[];
};

export type SourceAutomationStatus =
  | "manual_only"
  | "scheduled_ready"
  | "scheduled"
  | "paused"
  | "blocked";

export type SourceReliabilityTier = "high" | "medium" | "low" | "unknown";

export type SourceScheduleItem = {
  source_id: string;
  name: string;
  connector: string;
  enabled: boolean;
  update_frequency: string | null;
  automation_status: SourceAutomationStatus;
  reliability_tier: SourceReliabilityTier;
  human_review_required: boolean;
  automation_notes: string | null;
  schedule_status: "manual" | "due" | "not_due" | "disabled" | "unknown_frequency";
  due: boolean;
  interval_seconds: number | null;
  last_run_status: "completed" | "failed" | null;
  last_refreshed_at: string | null;
  last_error: string | null;
  next_refresh_at: string | null;
  message: string;
};

export type SourceRefreshDryRunItem = {
  source_id: string;
  name: string;
  connector: string;
  update_frequency: string | null;
  automation_status: SourceAutomationStatus;
  human_review_required: boolean;
  schedule_status: SourceScheduleItem["schedule_status"];
  would_refresh: boolean;
  query: string | null;
  requested_limit: number;
  reason: string;
};

export type SourceRefreshDryRunResult = {
  generated_at: string;
  requested_limit: number;
  due_count: number;
  skipped_count: number;
  items: SourceRefreshDryRunItem[];
};

export type SourceScheduledRefreshResult = {
  generated_at: string;
  requested_limit: number;
  due_count: number;
  executed_count: number;
  skipped_count: number;
  dry_run: SourceRefreshDryRunResult;
  batch: SourceRefreshBatchResult | null;
};

export const objectTypeLabels: Record<GeoObjectType, string> = {
  vessel: "Vessel",
  port: "Port",
  corridor: "Corridor",
  facility: "Facility",
  energy_asset: "Energy",
  weather_system: "Weather",
  conflict_zone: "Conflict",
  logistics_node: "Logistics",
  transport_route: "Route",
  market_topic: "Market",
  source_actor: "Source",
  unknown: "Unknown"
};

export function pointCoordinates(geometry: Geometry | null | undefined): [number, number] | null {
  if (!geometry || geometry.type !== "Point") return null;
  if (!Array.isArray(geometry.coordinates) || geometry.coordinates.length < 2) return null;

  const [lon, lat] = geometry.coordinates;
  if (typeof lon !== "number" || typeof lat !== "number") return null;
  return [lon, lat];
}
