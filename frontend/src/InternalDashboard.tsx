import { useEffect, useMemo, useState } from "react";

import EventTimeline from "./EventTimeline";
import EventCard, { type EventObjectLink } from "./EventCard";
import MapView from "./MapView";
import { ObjectIcon } from "./ObjectIcon";
import type {
  CandidateEvidenceCluster,
  CandidateQueueItem,
  CandidateStatus,
  EventProvenance,
  GeoEvent,
  GeoObject,
  ObjectObservation,
  SourceRefreshBatchResult,
  SourceRefreshDryRunResult,
  SourceRefreshResult,
  SourceRefreshRun,
  SourceScheduledRefreshResult,
  SourceScheduleItem,
  TimelineBundle
} from "./timelineTypes";
import { objectTypeLabels } from "./timelineTypes";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

type MatchResult = {
  event_id: string;
  title: string;
  event_type: string;
  location_text: string;
  event_confidence: number;
  location_confidence: number;
  relevance_score: number;
  signal_direction: string;
  explanation: string;
};

type ObjectCatalogItem = {
  object: GeoObject;
  observation: ObjectObservation;
  event: GeoEvent;
  time: number;
};

type SourceAuditItem = {
  candidate: CandidateQueueItem;
  canonicalEvent: GeoEvent | null;
  marketMatch: MatchResult | null;
  researchJobs: ResearchJob[];
  researchReports: ResearchReport[];
  researchEvidence: AuditResearchEvidenceRef[];
  sourceAging: AuditAgingSummary;
  recommendation: AuditRecommendation;
};

type ProvenanceFilter = "all" | "seed_sample" | "extracted_candidate";
type CandidateStatusFilter = "all" | CandidateStatus;

type AuditAgingStatus = "fresh" | "current" | "stale" | "unknown";

type AuditAgingSummary = {
  status: AuditAgingStatus;
  label: string;
  observedAt: string | null;
  ageHours: number | null;
  reason: string;
};

type AuditRecommendationAction = "use" | "monitor" | "refresh" | "review" | "research";

type AuditRecommendation = {
  action: AuditRecommendationAction;
  label: string;
  reason: string;
};

type AuditActionStatus = "completed" | "failed";

type AuditActionLogEntry = {
  action_id: string;
  raw_id: string;
  action: AuditRecommendationAction;
  recommendation_label: string;
  status: AuditActionStatus;
  result_message: string | null;
  error: string | null;
  event_id: string | null;
  source_id: string | null;
  research_job_id: string | null;
  created_at: string;
  metadata: Record<string, unknown>;
};

type AuditActionLogSummary = {
  total_count: number;
  completed_count: number;
  failed_count: number;
  raw_source_count: number;
  action_counts: Record<string, number>;
  status_counts: Record<string, number>;
  latest_action_at: string | null;
};

type AuditLogActionFilter = "all" | AuditRecommendationAction;
type AuditLogStatusFilter = "all" | AuditActionStatus;

type AuditResearchEvidenceRef = {
  sourceKind: "job" | "brief";
  sourceId: string;
  sourceStatus: string;
  evidenceId: string;
  claim: string;
  summary: string;
  eventId: string | null;
  signalDirection: string;
  confidence: number;
  relevanceScore: number;
  citationCount: number;
  sourceUrlCount: number;
  citations: AuditCitationRef[];
  sourceUrls: string[];
  aging: AuditAgingSummary;
  recommendation: AuditRecommendation;
};

type AuditCitationRef = {
  citationId: string;
  sourceName: string;
  title: string | null;
  url: string;
  sourceType: string;
  publishedAt: string | null;
  snippet: string | null;
  aging: AuditAgingSummary;
};

type ResearchEvidenceItem = {
  evidence_id: string;
  claim: string;
  summary: string;
  event_id: string | null;
  relevance_score: number;
  confidence: number;
  signal_direction: string;
  citation_ids: string[];
  provenance: EventProvenance | null;
};

type ResearchCitation = {
  citation_id: string;
  source_name: string;
  url: string;
  title: string | null;
  source_type: string;
  published_at: string | null;
  snippet: string | null;
};

type ResearchResult = {
  evidence: ResearchEvidenceItem[];
  citations: ResearchCitation[];
};

type ResearchJob = {
  job_id: string;
  status: "pending" | "running" | "completed" | "failed";
  result: ResearchResult | null;
};

type ResearchReportEvidenceRow = {
  evidence_id: string;
  claim: string;
  summary: string;
  event_id: string | null;
  relevance_score: number;
  confidence: number;
  signal_direction: string;
  citation_ids: string[];
  source_urls: string[];
  provenance: EventProvenance | null;
};

type ResearchReport = {
  report_id: string;
  review_status: string;
  evidence: ResearchReportEvidenceRow[];
  citations: ResearchCitation[];
};

type ResearchReportListItem = {
  report_id: string;
};

export default function InternalDashboard() {
  const [timeline, setTimeline] = useState<TimelineBundle | null>(null);
  const [candidates, setCandidates] = useState<CandidateQueueItem[]>([]);
  const [candidateClusters, setCandidateClusters] = useState<CandidateEvidenceCluster[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [candidateError, setCandidateError] = useState<string | null>(null);
  const [decisionBusyId, setDecisionBusyId] = useState<string | null>(null);
  const [refreshBusy, setRefreshBusy] = useState(false);
  const [scheduledRefreshBusy, setScheduledRefreshBusy] = useState(false);
  const [refreshResult, setRefreshResult] = useState<SourceRefreshResult | null>(null);
  const [refreshBatchResult, setRefreshBatchResult] = useState<SourceRefreshBatchResult | null>(null);
  const [scheduledRefreshResult, setScheduledRefreshResult] = useState<SourceScheduledRefreshResult | null>(null);
  const [refreshRuns, setRefreshRuns] = useState<SourceRefreshRun[]>([]);
  const [refreshRunError, setRefreshRunError] = useState<string | null>(null);
  const [sourceSchedule, setSourceSchedule] = useState<SourceScheduleItem[]>([]);
  const [sourceScheduleError, setSourceScheduleError] = useState<string | null>(null);
  const [sourceDryRun, setSourceDryRun] = useState<SourceRefreshDryRunResult | null>(null);
  const [sourceDryRunError, setSourceDryRunError] = useState<string | null>(null);
  const [researchJobs, setResearchJobs] = useState<ResearchJob[]>([]);
  const [researchReports, setResearchReports] = useState<ResearchReport[]>([]);
  const [researchEvidenceBusy, setResearchEvidenceBusy] = useState(false);
  const [researchEvidenceError, setResearchEvidenceError] = useState<string | null>(null);
  const [auditActionBusyId, setAuditActionBusyId] = useState<string | null>(null);
  const [auditActionMessage, setAuditActionMessage] = useState<string | null>(null);
  const [auditActionError, setAuditActionError] = useState<string | null>(null);
  const [auditActionLogs, setAuditActionLogs] = useState<AuditActionLogEntry[]>([]);
  const [auditActionSummary, setAuditActionSummary] = useState<AuditActionLogSummary | null>(null);
  const [auditActionLogError, setAuditActionLogError] = useState<string | null>(null);
  const [auditLogRawIdFilter, setAuditLogRawIdFilter] = useState("");
  const [auditLogActionFilter, setAuditLogActionFilter] = useState<AuditLogActionFilter>("all");
  const [auditLogStatusFilter, setAuditLogStatusFilter] = useState<AuditLogStatusFilter>("all");
  const [expandedAuditActionId, setExpandedAuditActionId] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [typeFilter, setTypeFilter] = useState("all");
  const [provenanceFilter, setProvenanceFilter] = useState<ProvenanceFilter>("all");
  const [candidateStatusFilter, setCandidateStatusFilter] = useState<CandidateStatusFilter>("all");
  const [rawIdFilter, setRawIdFilter] = useState("");
  const [selectedTime, setSelectedTime] = useState<number | null>(null);
  const [expandedAuditRawId, setExpandedAuditRawId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"events" | "objects" | "candidates" | "audit" | "detail" | "market">("events");
  const [marketQuestion, setMarketQuestion] = useState(
    "Will the Red Sea shipping crisis worsen this month?"
  );
  const [matches, setMatches] = useState<MatchResult[]>([]);

  function refreshTimeline() {
    return fetch(`${API_BASE}/v1/timeline`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Timeline API returned ${response.status}`);
        }
        return response.json() as Promise<TimelineBundle>;
      })
      .then((payload) => {
        setTimeline(payload);
        setLoadError(null);
      })
      .catch((error: unknown) => {
        setTimeline(null);
        setLoadError(error instanceof Error ? error.message : "Timeline API request failed");
      });
  }

  function refreshCandidates() {
    return fetch(`${API_BASE}/v1/sources/candidates/queue`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Candidate API returned ${response.status}`);
        }
        return response.json() as Promise<CandidateQueueItem[]>;
      })
      .then((payload) => {
        setCandidates(payload);
        setCandidateError(null);
      })
      .catch((error: unknown) => {
        setCandidates([]);
        setCandidateError(error instanceof Error ? error.message : "Candidate API request failed");
      });
  }

  function refreshCandidateClusters() {
    return fetch(`${API_BASE}/v1/sources/candidates/clusters`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Candidate cluster API returned ${response.status}`);
        }
        return response.json() as Promise<CandidateEvidenceCluster[]>;
      })
      .then((payload) => {
        setCandidateClusters(payload);
        setCandidateError(null);
      })
      .catch((error: unknown) => {
        setCandidateClusters([]);
        setCandidateError(error instanceof Error ? error.message : "Candidate cluster API request failed");
      });
  }

  function refreshSourceRuns() {
    return fetch(`${API_BASE}/v1/sources/refresh/runs?limit=5`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Refresh history API returned ${response.status}`);
        }
        return response.json() as Promise<SourceRefreshRun[]>;
      })
      .then((payload) => {
        setRefreshRuns(payload);
        setRefreshRunError(null);
      })
      .catch((error: unknown) => {
        setRefreshRuns([]);
        setRefreshRunError(error instanceof Error ? error.message : "Refresh history request failed");
      });
  }

  function refreshSourceSchedule() {
    return fetch(`${API_BASE}/v1/sources/schedule`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Source schedule API returned ${response.status}`);
        }
        return response.json() as Promise<SourceScheduleItem[]>;
      })
      .then((payload) => {
        setSourceSchedule(payload);
        setSourceScheduleError(null);
      })
      .catch((error: unknown) => {
        setSourceSchedule([]);
        setSourceScheduleError(error instanceof Error ? error.message : "Source schedule request failed");
      });
  }

  function refreshSourceDryRun() {
    return fetch(`${API_BASE}/v1/sources/refresh/dry-run?limit=10`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Source dry-run API returned ${response.status}`);
        }
        return response.json() as Promise<SourceRefreshDryRunResult>;
      })
      .then((payload) => {
        setSourceDryRun(payload);
        setSourceDryRunError(null);
      })
      .catch((error: unknown) => {
        setSourceDryRun(null);
        setSourceDryRunError(error instanceof Error ? error.message : "Source dry-run request failed");
      });
  }

  function refreshResearchEvidence() {
    setResearchEvidenceBusy(true);
    return Promise.all([
      fetch(`${API_BASE}/v1/research/jobs?limit=10`).then((response) => {
        if (!response.ok) {
          throw new Error(`Research Jobs API returned ${response.status}`);
        }
        return response.json() as Promise<ResearchJob[]>;
      }),
      fetch(`${API_BASE}/v1/research/reports?limit=10`)
        .then((response) => {
          if (!response.ok) {
            throw new Error(`Research Reports API returned ${response.status}`);
          }
          return response.json() as Promise<ResearchReportListItem[]>;
        })
        .then((items) =>
          Promise.all(
            items.map((item) =>
              fetch(`${API_BASE}/v1/research/reports/${item.report_id}`).then((response) => {
                if (!response.ok) {
                  throw new Error(`Research Report detail API returned ${response.status}`);
                }
                return response.json() as Promise<ResearchReport>;
              })
            )
          )
        )
    ])
      .then(([jobs, reports]) => {
        setResearchJobs(jobs);
        setResearchReports(reports);
        setResearchEvidenceError(null);
      })
      .catch((error: unknown) => {
        setResearchJobs([]);
        setResearchReports([]);
        setResearchEvidenceError(error instanceof Error ? error.message : "Research evidence request failed");
      })
      .finally(() => setResearchEvidenceBusy(false));
  }

  function auditActionLogParams(limit?: number) {
    const params = new URLSearchParams();
    if (limit) params.set("limit", String(limit));
    const rawIdQuery = auditLogRawIdFilter.trim();
    if (rawIdQuery) params.set("raw_id", rawIdQuery);
    if (auditLogActionFilter !== "all") params.set("action", auditLogActionFilter);
    if (auditLogStatusFilter !== "all") params.set("status", auditLogStatusFilter);
    return params;
  }

  function refreshAuditActionLogs() {
    const params = auditActionLogParams(8);
    return fetch(`${API_BASE}/v1/audit/actions?${params.toString()}`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Audit action log API returned ${response.status}`);
        }
        return response.json() as Promise<AuditActionLogEntry[]>;
      })
      .then((payload) => {
        setAuditActionLogs(payload);
        setAuditActionLogError(null);
      })
      .catch((error: unknown) => {
        setAuditActionLogs([]);
        setAuditActionLogError(error instanceof Error ? error.message : "Audit action log request failed");
      });
  }

  function refreshAuditActionSummary() {
    const params = auditActionLogParams();
    return fetch(`${API_BASE}/v1/audit/actions/summary?${params.toString()}`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Audit action summary API returned ${response.status}`);
        }
        return response.json() as Promise<AuditActionLogSummary>;
      })
      .then((payload) => {
        setAuditActionSummary(payload);
        setAuditActionLogError(null);
      })
      .catch((error: unknown) => {
        setAuditActionSummary(null);
        setAuditActionLogError(error instanceof Error ? error.message : "Audit action summary request failed");
      });
  }

  useEffect(() => {
    refreshTimeline();
    refreshCandidates();
    refreshCandidateClusters();
    refreshSourceRuns();
    refreshSourceSchedule();
    refreshSourceDryRun();
    refreshResearchEvidence();
  }, []);

  useEffect(() => {
    refreshAuditActionLogs();
    refreshAuditActionSummary();
  }, [auditLogActionFilter, auditLogRawIdFilter, auditLogStatusFilter]);

  const events = timeline?.events ?? [];
  const objects = timeline?.objects ?? [];
  const observations = timeline?.observations ?? [];

  const eventById = useMemo(() => {
    return new Map(events.map((event) => [event.event_id, event]));
  }, [events]);

  const objectById = useMemo(() => {
    return new Map(objects.map((object) => [object.object_id, object]));
  }, [objects]);

  const observationById = useMemo(() => {
    return new Map(observations.map((observation) => [observation.observation_id, observation]));
  }, [observations]);

  const eventTypes = useMemo(() => {
    const scopedEvents =
      categoryFilter === "all"
        ? events
        : events.filter((event) => event.category === categoryFilter);
    return Array.from(new Set(scopedEvents.map((event) => event.event_type))).sort();
  }, [categoryFilter, events]);

  const categories = useMemo(() => {
    return ["all"].concat(Array.from(new Set(events.map((event) => event.category))).sort());
  }, [events]);

  const filteredEvents = useMemo(() => {
    const rawIdQuery = rawIdFilter.trim().toLowerCase();

    return events.filter((event) => {
      const matchesCategory = categoryFilter === "all" || event.category === categoryFilter;
      const matchesType = typeFilter === "all" || event.event_type === typeFilter;
      const matchesProvenance =
        provenanceFilter === "all" || eventProvenanceType(event) === provenanceFilter;
      const matchesCandidateStatus =
        candidateStatusFilter === "all" ||
        event.provenance?.candidate_status === candidateStatusFilter;
      const matchesRawId =
        !rawIdQuery || (event.provenance?.raw_id?.toLowerCase().includes(rawIdQuery) ?? false);

      return matchesCategory && matchesType && matchesProvenance && matchesCandidateStatus && matchesRawId;
    });
  }, [candidateStatusFilter, categoryFilter, events, provenanceFilter, rawIdFilter, typeFilter]);

  const filteredEventIds = useMemo(() => {
    return new Set(filteredEvents.map((event) => event.event_id));
  }, [filteredEvents]);

  const filteredObservations = useMemo(() => {
    return observations.filter((observation) => filteredEventIds.has(observation.event_id));
  }, [filteredEventIds, observations]);

  const timelineRange = useMemo(() => {
    if (!filteredEvents.length) return null;
    const times = filteredEvents.map((event) => new Date(event.event_time).getTime());
    return {
      min: Math.min(...times),
      max: Math.max(...times)
    };
  }, [filteredEvents]);

  useEffect(() => {
    if (!timelineRange) {
      setSelectedTime(null);
      return;
    }

    setSelectedTime((current) => {
      if (current === null || current < timelineRange.min || current > timelineRange.max) {
        return timelineRange.max;
      }
      return current;
    });
  }, [timelineRange]);

  const currentTime = selectedTime ?? timelineRange?.max ?? null;

  const currentEvents = useMemo(() => {
    if (currentTime === null) return [];
    return filteredEvents.filter((event) => new Date(event.event_time).getTime() <= currentTime);
  }, [currentTime, filteredEvents]);

  const selectedEvent =
    currentEvents.find((event) => event.event_id === selectedId) ??
    currentEvents[currentEvents.length - 1] ??
    filteredEvents[0];

  const objectCatalog = useMemo(() => {
    return buildCurrentObjectCatalog(filteredObservations, objectById, eventById, currentTime);
  }, [currentTime, eventById, filteredObservations, objectById]);

  const selectedEventObjectLinks = useMemo<EventObjectLink[]>(() => {
    if (!selectedEvent) return [];
    return selectedEvent.observation_ids.flatMap((observationId) => {
      const observation = observationById.get(observationId);
      if (!observation) return [];

      const object = objectById.get(observation.object_id);
      if (!object) return [];

      return [{ object, observation }];
    });
  }, [objectById, observationById, selectedEvent]);

  const metrics = useMemo(() => {
    const avgConfidence = currentEvents.length
      ? Math.round(
          (currentEvents.reduce((sum, event) => sum + event.event_confidence, 0) /
            currentEvents.length) *
            100
        )
      : 0;
    return {
      events: currentEvents.length,
      objects: objectCatalog.length,
      review: currentEvents.filter((event) => event.human_review_required).length,
      confidence: avgConfidence,
      candidates: candidates.filter((item) => item.status === "candidate").length,
      fresh: candidates.filter((item) => item.freshness_status === "new" || item.freshness_status === "updated").length,
      clusters: candidateClusters.length
    };
  }, [candidateClusters.length, candidates, currentEvents, objectCatalog.length]);

  const sourceAuditItems = useMemo<SourceAuditItem[]>(() => {
    const matchByEventId = new Map(matches.map((match) => [match.event_id, match]));
    const jobsByRawId = groupResearchJobsByRawId(researchJobs);
    const reportsByRawId = groupResearchReportsByRawId(researchReports);
    const evidenceByRawId = groupResearchEvidenceByRawId(researchJobs, researchReports);

    return candidates.map((candidate) => {
      const eventId = candidate.candidate.event.event_id;
      const researchEvidence = evidenceByRawId.get(candidate.raw_id) ?? [];
      const sourceAging = buildSourceAging(candidate);
      return {
        candidate,
        canonicalEvent: eventById.get(eventId) ?? null,
        marketMatch: matchByEventId.get(eventId) ?? null,
        researchJobs: jobsByRawId.get(candidate.raw_id) ?? [],
        researchReports: reportsByRawId.get(candidate.raw_id) ?? [],
        researchEvidence,
        sourceAging,
        recommendation: buildSourceRecommendation(candidate, sourceAging, researchEvidence.length)
      };
    });
  }, [candidates, eventById, matches, researchJobs, researchReports]);

  const visibleCandidates = useMemo(() => {
    const rawIdQuery = rawIdFilter.trim().toLowerCase();
    return candidates.filter((candidate) => {
      const matchesStatus =
        candidateStatusFilter === "all" || candidate.status === candidateStatusFilter;
      const matchesRawId =
        !rawIdQuery || candidate.raw_id.toLowerCase().includes(rawIdQuery);
      return matchesStatus && matchesRawId;
    });
  }, [candidateStatusFilter, candidates, rawIdFilter]);

  useEffect(() => {
    setTypeFilter("all");
  }, [categoryFilter]);

  function runMarketMatch() {
    fetch(`${API_BASE}/v1/markets/match_events`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        platform: "polymarket",
        market_question: marketQuestion,
        time_window_hours: 72,
        min_relevance_score: 0.5
      })
    })
      .then((response) => response.json())
      .then((payload) => setMatches(payload.matched_events ?? []))
      .catch(() => setMatches([]));
  }

  function selectEventAtTime(eventId: string) {
    const event = filteredEvents.find((item) => item.event_id === eventId);
    if (event) {
      setSelectedTime(new Date(event.event_time).getTime());
    }
    setSelectedId(eventId);
  }

  function updateCandidateDecision(item: CandidateQueueItem, status: Exclude<CandidateStatus, "candidate">) {
    setDecisionBusyId(item.raw_id);
    fetch(`${API_BASE}/v1/sources/candidates/${item.raw_id}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        status,
        reason: status === "accepted" ? "Accepted from candidate panel" : "Rejected from candidate panel"
      })
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Decision API returned ${response.status}`);
        }
        return response.json();
      })
      .then(() => Promise.all([refreshCandidates(), refreshCandidateClusters(), refreshTimeline()]))
      .then(() => {
        if (status === "accepted") {
          setSelectedId(item.candidate.event.event_id);
          setSelectedTime(new Date(item.candidate.event.event_time).getTime());
          setActiveTab("detail");
        }
      })
      .catch((error: unknown) => {
        setCandidateError(error instanceof Error ? error.message : "Candidate decision failed");
      })
      .finally(() => setDecisionBusyId(null));
  }

  function refreshSourceData() {
    setRefreshBusy(true);
    setCandidateError(null);
    fetch(`${API_BASE}/v1/sources/refresh/batch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        limit: 10
      })
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Refresh API returned ${response.status}`);
        }
        return response.json() as Promise<SourceRefreshBatchResult>;
      })
      .then((payload) => {
        setRefreshBatchResult(payload);
        setRefreshResult(payload.results[0] ?? null);
        return Promise.all([
          refreshCandidates(),
          refreshCandidateClusters(),
          refreshTimeline(),
          refreshSourceRuns(),
          refreshSourceSchedule(),
          refreshSourceDryRun()
        ]);
      })
      .catch((error: unknown) => {
        setCandidateError(error instanceof Error ? error.message : "Source refresh failed");
        refreshSourceRuns();
        refreshSourceSchedule();
        refreshSourceDryRun();
      })
      .finally(() => setRefreshBusy(false));
  }

  function executeScheduledRefresh() {
    setScheduledRefreshBusy(true);
    setCandidateError(null);
    fetch(`${API_BASE}/v1/sources/refresh/scheduled`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        limit: 10
      })
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Scheduled refresh API returned ${response.status}`);
        }
        return response.json() as Promise<SourceScheduledRefreshResult>;
      })
      .then((payload) => {
        setScheduledRefreshResult(payload);
        setRefreshBatchResult(payload.batch);
        setRefreshResult(payload.batch?.results[0] ?? null);
        setSourceDryRun(payload.dry_run);
        return Promise.all([
          refreshCandidates(),
          refreshCandidateClusters(),
          refreshTimeline(),
          refreshSourceRuns(),
          refreshSourceSchedule(),
          refreshSourceDryRun()
        ]);
      })
      .catch((error: unknown) => {
        setCandidateError(error instanceof Error ? error.message : "Scheduled source refresh failed");
        refreshSourceRuns();
        refreshSourceSchedule();
        refreshSourceDryRun();
      })
      .finally(() => setScheduledRefreshBusy(false));
  }

  function executeAuditRecommendation(item: SourceAuditItem) {
    const action = item.recommendation.action;
    setAuditActionMessage(null);
    setAuditActionError(null);

    if (action === "review") {
      const message = `Focused candidate queue on ${item.candidate.raw_id}.`;
      setRawIdFilter(item.candidate.raw_id);
      setProvenanceFilter("extracted_candidate");
      setCandidateStatusFilter(item.candidate.status);
      setActiveTab("candidates");
      setAuditActionMessage(message);
      recordAuditAction(item, "completed", message);
      return;
    }

    if (action === "use" || action === "monitor") {
      const message =
        action === "use"
          ? `Opened canonical event detail for ${item.candidate.raw_id}.`
          : `Focused monitor context for ${item.candidate.raw_id}.`;
      setRawIdFilter(item.candidate.raw_id);
      setProvenanceFilter("extracted_candidate");
      setCandidateStatusFilter(item.candidate.status);
      if (item.canonicalEvent) {
        setSelectedId(item.canonicalEvent.event_id);
        setSelectedTime(new Date(item.canonicalEvent.event_time).getTime());
        setActiveTab("detail");
      }
      setAuditActionMessage(message);
      recordAuditAction(item, "completed", message);
      return;
    }

    if (action === "research") {
      runAuditResearch(item);
      return;
    }

    if (action === "refresh") {
      refreshAuditSource(item);
    }
  }

  function runAuditResearch(item: SourceAuditItem) {
    setAuditActionBusyId(item.candidate.raw_id);
    fetch(`${API_BASE}/v1/research/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: buildAuditResearchQuery(item),
        provider: "mock",
        max_evidence_items: 5,
        require_citations: true,
        use_web_search: false,
        search_context_size: "low"
      })
    })
      .then(async (response) => {
        if (!response.ok) {
          const payload = await response.json().catch(() => null);
          const detail = payload && typeof payload.detail === "string" ? payload.detail : `Research API returned ${response.status}`;
          throw new Error(detail);
        }
        return response.json() as Promise<ResearchJob>;
      })
      .then((job) =>
        refreshResearchEvidence().then(() => {
          const message = `Created mock research job ${shortIdentifier(job.job_id)} for ${item.candidate.raw_id}.`;
          setExpandedAuditRawId(item.candidate.raw_id);
          setAuditActionMessage(message);
          return recordAuditAction(item, "completed", message, null, { research_job_id: job.job_id });
        })
      )
      .catch((error: unknown) => {
        const message = error instanceof Error ? error.message : "Audit research action failed";
        setAuditActionError(message);
        recordAuditAction(item, "failed", null, message);
      })
      .finally(() => setAuditActionBusyId(null));
  }

  function refreshAuditSource(item: SourceAuditItem) {
    const sourceId = rawSourceRegistryId(item);
    setAuditActionBusyId(item.candidate.raw_id);
    const request = sourceId
      ? fetch(`${API_BASE}/v1/sources/refresh`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ source_id: sourceId, limit: 10 })
        }).then((response) => {
          if (!response.ok) {
            throw new Error(`Source refresh API returned ${response.status}`);
          }
          return response.json() as Promise<SourceRefreshResult>;
        })
      : fetch(`${API_BASE}/v1/sources/refresh/batch`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ limit: 10 })
        }).then((response) => {
          if (!response.ok) {
            throw new Error(`Batch refresh API returned ${response.status}`);
          }
          return response.json() as Promise<SourceRefreshBatchResult>;
        });

    request
      .then((payload) => {
        let message: string;
        let sourceId: string | null = null;
        if ("batch_id" in payload) {
          setRefreshBatchResult(payload);
          setRefreshResult(payload.results[0] ?? null);
          message = `Ran batch refresh because ${item.candidate.raw_id} has no source_id metadata.`;
        } else {
          setRefreshResult(payload);
          sourceId = payload.source_id;
          message = `Refreshed source ${payload.source_id} for ${item.candidate.raw_id}.`;
        }
        setAuditActionMessage(message);
        return Promise.all([
          refreshCandidates(),
          refreshCandidateClusters(),
          refreshTimeline(),
          refreshSourceRuns(),
          refreshSourceSchedule(),
          refreshSourceDryRun(),
          refreshResearchEvidence()
        ]).then(() => recordAuditAction(item, "completed", message, null, { source_id: sourceId }));
      })
      .catch((error: unknown) => {
        const message = error instanceof Error ? error.message : "Audit refresh action failed";
        setAuditActionError(message);
        recordAuditAction(item, "failed", null, message, { source_id: sourceId });
        refreshSourceRuns();
        refreshSourceSchedule();
        refreshSourceDryRun();
      })
      .finally(() => setAuditActionBusyId(null));
  }

  function recordAuditAction(
    item: SourceAuditItem,
    status: AuditActionStatus,
    resultMessage: string | null,
    error: string | null = null,
    related: { source_id?: string | null; research_job_id?: string | null } = {}
  ) {
    return fetch(`${API_BASE}/v1/audit/actions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        raw_id: item.candidate.raw_id,
        action: item.recommendation.action,
        recommendation_label: item.recommendation.label,
        status,
        result_message: resultMessage,
        error,
        event_id: item.canonicalEvent?.event_id ?? item.candidate.candidate.event.event_id,
        source_id: related.source_id ?? rawSourceRegistryId(item),
        research_job_id: related.research_job_id ?? null,
        metadata: {
          candidate_status: item.candidate.status,
          recommendation_reason: item.recommendation.reason
        }
      })
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Audit action log API returned ${response.status}`);
        }
        return response.json() as Promise<AuditActionLogEntry>;
      })
      .then((entry) => {
        setAuditActionLogError(null);
        setExpandedAuditActionId(entry.action_id);
        return Promise.all([refreshAuditActionLogs(), refreshAuditActionSummary()]);
      })
      .catch((logError: unknown) => {
        setAuditActionLogError(logError instanceof Error ? logError.message : "Audit action log write failed");
      });
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true" />
          <div>
            <h1>Duck-Search Ops</h1>
            <p>Event-to-object geospatial intelligence console</p>
          </div>
        </div>
        <div className="metrics" aria-label="Current event metrics">
          <div className="metric">
            <span className="metric-value">{metrics.events}</span>
            <span className="metric-label">Events</span>
          </div>
          <div className="metric">
            <span className="metric-value">{metrics.objects}</span>
            <span className="metric-label">Objects</span>
          </div>
          <div className="metric">
            <span className="metric-value">{metrics.review}</span>
            <span className="metric-label">Review</span>
          </div>
          <div className="metric">
            <span className="metric-value">{metrics.confidence}%</span>
            <span className="metric-label">Avg conf.</span>
          </div>
          <div className="metric">
            <span className="metric-value">{metrics.fresh}</span>
            <span className="metric-label">Fresh</span>
          </div>
          <div className="metric">
            <span className="metric-value">{metrics.clusters}</span>
            <span className="metric-label">Groups</span>
          </div>
        </div>
      </header>

      <section className="workspace">
        <section className="map-panel" aria-label="Event map">
          <div className="map-toolbar">
            <div className="segmented" role="tablist" aria-label="Event category">
              {categories.map((category) => (
                <button
                  className={category === categoryFilter ? "segmented-button active" : "segmented-button"}
                  key={category}
                  type="button"
                  onClick={() => setCategoryFilter(category)}
                >
                  {category === "all" ? "All" : category}
                </button>
              ))}
            </div>
            <div className="toolbar-actions">
              {loadError ? <span className="api-status error" title={loadError}>Timeline API error</span> : null}
              <label className="inline-select" htmlFor="type-filter">
                <span>Type</span>
                <select
                  id="type-filter"
                  value={typeFilter}
                  onChange={(event) => setTypeFilter(event.target.value)}
                >
                  <option value="all">All types</option>
                  {eventTypes.map((eventType) => (
                    <option key={eventType} value={eventType}>
                      {eventType}
                    </option>
                  ))}
                </select>
              </label>
              <label className="inline-select" htmlFor="provenance-filter">
                <span>Lineage</span>
                <select
                  id="provenance-filter"
                  value={provenanceFilter}
                  onChange={(event) => setProvenanceFilter(event.target.value as ProvenanceFilter)}
                >
                  <option value="all">All lineage</option>
                  <option value="seed_sample">Seed sample</option>
                  <option value="extracted_candidate">Extracted candidate</option>
                </select>
              </label>
              <label className="inline-select" htmlFor="candidate-status-filter">
                <span>Status</span>
                <select
                  id="candidate-status-filter"
                  value={candidateStatusFilter}
                  onChange={(event) => setCandidateStatusFilter(event.target.value as CandidateStatusFilter)}
                >
                  <option value="all">All status</option>
                  <option value="accepted">Accepted</option>
                  <option value="candidate">Candidate</option>
                  <option value="rejected">Rejected</option>
                </select>
              </label>
              <label className="inline-select raw-id-filter" htmlFor="raw-id-filter">
                <span>Raw ID</span>
                <input
                  id="raw-id-filter"
                  placeholder="raw_demo..."
                  value={rawIdFilter}
                  onChange={(event) => setRawIdFilter(event.target.value)}
                />
              </label>
              <button
                className="filter-reset-button"
                type="button"
                onClick={() => {
                  setProvenanceFilter("all");
                  setCandidateStatusFilter("all");
                  setRawIdFilter("");
                }}
              >
                Reset
              </button>
            </div>
          </div>

          <MapView
            events={currentEvents}
            timelineEvents={filteredEvents}
            objects={objects}
            observations={filteredObservations}
            currentTime={currentTime}
            selectedId={selectedEvent?.event_id ?? null}
            onSelect={setSelectedId}
          />

          <EventTimeline
            events={filteredEvents}
            selectedId={selectedEvent?.event_id ?? null}
            currentTime={currentTime}
            onSelect={selectEventAtTime}
            onTimeChange={setSelectedTime}
          />
        </section>

        <aside className="side-panel" aria-label="Event operations">
          <nav className="side-tabs" aria-label="Views">
            {(["events", "objects", "candidates", "audit", "detail", "market"] as const).map((tab) => (
              <button
                className={tab === activeTab ? "side-tab active" : "side-tab"}
                key={tab}
                type="button"
                onClick={() => setActiveTab(tab)}
              >
                {tab}
              </button>
            ))}
          </nav>

          <section className={activeTab === "events" ? "side-content" : "side-content hidden"}>
            <div className="section-head">
              <h2>Event Queue</h2>
              <span className="queue-count">{currentEvents.length} active / {filteredEvents.length} total</span>
            </div>
            <div className="list" aria-label="Event list">
              {currentEvents.slice(0, 24).map((event) => (
                <button
                  className={event.event_id === selectedEvent?.event_id ? "item-card event-row selected" : "item-card event-row"}
                  key={event.event_id}
                  onClick={() => {
                    setSelectedId(event.event_id);
                    setActiveTab("detail");
                  }}
                >
                  <span className="item-top">
                    <span>
                      <strong className="item-title">{event.title}</strong>
                      <small className="item-subtitle">
                        {event.location_text} / {event.event_type}
                      </small>
                      <small className="item-lineage">
                        {event.provenance?.candidate_status ?? eventProvenanceType(event)}
                        {event.provenance?.raw_id ? ` / ${event.provenance.raw_id}` : ""}
                      </small>
                    </span>
                    <span className={`badge ${event.human_review_required ? "critical" : event.status === "verified" ? "info" : "watch"}`}>
                      {Math.round(event.event_confidence * 100)}%
                    </span>
                  </span>
                </button>
              ))}
            </div>
          </section>

          <section className={activeTab === "objects" ? "side-content" : "side-content hidden"}>
            <div className="section-head">
              <h2>Object Layer</h2>
              <span className="queue-count">{objectCatalog.length} objects</span>
            </div>
            <div className="object-list">
              {objectCatalog.slice(0, 42).map((item) => (
                <button
                  className="object-row"
                  key={item.observation.observation_id}
                  type="button"
                  onClick={() => {
                    setSelectedId(item.event.event_id);
                    setSelectedTime(new Date(item.event.event_time).getTime());
                    setActiveTab("detail");
                  }}
                >
                  <ObjectIcon label={item.object.label} type={item.object.object_type} />
                  <span>
                    <strong>{item.object.label}</strong>
                    <small>
                      {objectTypeLabels[item.object.object_type]} / {item.observation.location_text ?? item.event.location_text}
                    </small>
                    <small className="object-state">{item.observation.state}</small>
                  </span>
                </button>
              ))}
            </div>
          </section>

          <section className={activeTab === "detail" ? "side-content" : "side-content hidden"}>
            {selectedEvent ? <EventCard event={selectedEvent} objectLinks={selectedEventObjectLinks} /> : null}
          </section>

          <section className={activeTab === "audit" ? "side-content" : "side-content hidden"}>
            <div className="section-head">
              <div>
                <h2>Source Audit</h2>
                <span className="queue-count">{sourceAuditItems.length} raw sources</span>
              </div>
              <div className="source-action-buttons">
                <button
                  className="refresh-button"
                  type="button"
                  disabled={researchEvidenceBusy}
                  onClick={refreshResearchEvidence}
                >
                  {researchEvidenceBusy ? "Loading" : "Refresh evidence"}
                </button>
              </div>
            </div>
            {researchEvidenceError ? <p className="inline-error">{researchEvidenceError}</p> : null}
            {auditActionError ? <p className="inline-error">{auditActionError}</p> : null}
            {auditActionLogError ? <p className="inline-error">{auditActionLogError}</p> : null}
            {auditActionMessage ? <p className="refresh-note">{auditActionMessage}</p> : null}
            <div className="audit-action-log" aria-label="Recent audit actions">
              {auditActionSummary ? (
                <div className="audit-action-summary" aria-label="Audit action summary">
                  <span>
                    <strong>{auditActionSummary.total_count}</strong>
                    <small>Actions</small>
                  </span>
                  <span className="completed">
                    <strong>{auditActionSummary.completed_count}</strong>
                    <small>Completed</small>
                  </span>
                  <span className="failed">
                    <strong>{auditActionSummary.failed_count}</strong>
                    <small>Failed</small>
                  </span>
                  <span>
                    <strong>{auditActionSummary.raw_source_count}</strong>
                    <small>Raw sources</small>
                  </span>
                  <span>
                    <strong>{auditActionSummary.latest_action_at ? shortDateTime(auditActionSummary.latest_action_at) : "None"}</strong>
                    <small>Latest</small>
                  </span>
                </div>
              ) : null}
              <div className="audit-action-log-controls" aria-label="Audit action filters">
                <input
                  type="search"
                  value={auditLogRawIdFilter}
                  onChange={(event) => setAuditLogRawIdFilter(event.target.value)}
                  placeholder="Filter raw id"
                  aria-label="Filter audit actions by raw id"
                />
                <select
                  value={auditLogActionFilter}
                  onChange={(event) => setAuditLogActionFilter(event.target.value as AuditLogActionFilter)}
                  aria-label="Filter audit actions by action"
                >
                  <option value="all">All actions</option>
                  <option value="review">Review</option>
                  <option value="use">Use</option>
                  <option value="monitor">Monitor</option>
                  <option value="refresh">Refresh</option>
                  <option value="research">Research</option>
                </select>
                <select
                  value={auditLogStatusFilter}
                  onChange={(event) => setAuditLogStatusFilter(event.target.value as AuditLogStatusFilter)}
                  aria-label="Filter audit actions by status"
                >
                  <option value="all">All status</option>
                  <option value="completed">Completed</option>
                  <option value="failed">Failed</option>
                </select>
                <button
                  type="button"
                  onClick={() => {
                    setAuditLogRawIdFilter("");
                    setAuditLogActionFilter("all");
                    setAuditLogStatusFilter("all");
                    setExpandedAuditActionId(null);
                  }}
                >
                  Reset
                </button>
              </div>
              {auditActionLogs.length ? (
                auditActionLogs.map((log) => (
                  <div className="audit-action-log-item" key={log.action_id}>
                    <button
                      className="audit-action-log-row"
                      type="button"
                      aria-expanded={expandedAuditActionId === log.action_id}
                      onClick={() =>
                        setExpandedAuditActionId((current) => (current === log.action_id ? null : log.action_id))
                      }
                    >
                      <span className={`recommendation-badge ${log.action}`}>{log.action}</span>
                      <strong>{log.raw_id}</strong>
                      <small>{log.status} / {shortDateTime(log.created_at)}</small>
                      <p>{log.result_message ?? log.error ?? log.recommendation_label}</p>
                    </button>
                    {expandedAuditActionId === log.action_id ? (
                      <pre className="audit-action-log-detail">{formatAuditActionLogDetail(log)}</pre>
                    ) : null}
                  </div>
                ))
              ) : (
                <p className="empty-state">No audit actions match the active filters.</p>
              )}
            </div>
            <div className="source-audit-list" aria-label="Source to event audit chain">
              {sourceAuditItems.map((item) => (
                <article className="source-audit-card" key={item.candidate.raw_id}>
                  <div className="source-audit-head">
                    <div>
                      <strong>{item.candidate.candidate.raw_source.title ?? item.candidate.candidate.event.title}</strong>
                      <small>{item.candidate.raw_id} / {item.candidate.candidate.raw_source.source_name}</small>
                    </div>
                    <span className={`status-badge ${item.candidate.status}`}>{item.candidate.status}</span>
                  </div>
                  <div className="audit-flow">
                    <span className="audit-step complete">Raw</span>
                    <span className="audit-step complete">Candidate</span>
                    <span className={item.canonicalEvent ? "audit-step complete" : "audit-step"}>Canonical</span>
                    <span className={item.marketMatch ? "audit-step complete" : "audit-step"}>Market</span>
                    <span className={item.researchEvidence.length ? "audit-step complete" : "audit-step"}>Research</span>
                  </div>
                  <div className="candidate-meta">
                    <span>{item.candidate.candidate.event.event_type}</span>
                    <span>{item.candidate.candidate.event.location_text}</span>
                    <span>{item.candidate.candidate.objects.length} objects</span>
                    <span>{item.candidate.candidate.observations.length} observations</span>
                    <span>{Math.round(item.candidate.candidate.extraction_confidence * 100)}% extraction</span>
                  </div>
                  <div className="audit-aging-row">
                    <span className={`aging-badge ${item.sourceAging.status}`}>{item.sourceAging.label}</span>
                    <span className={`recommendation-badge ${item.recommendation.action}`}>{item.recommendation.label}</span>
                    <span>{item.sourceAging.reason}</span>
                    <span>{item.recommendation.reason}</span>
                    {item.candidate.last_seen_at ? <span>Last seen {shortDateTime(item.candidate.last_seen_at)}</span> : null}
                  </div>
                  {item.canonicalEvent ? (
                    <p className="audit-note">
                      Canonical event: {item.canonicalEvent.event_id} / {Math.round(item.canonicalEvent.event_confidence * 100)}% confidence
                    </p>
                  ) : (
                    <p className="audit-note muted">Not present in canonical event surfaces.</p>
                  )}
                  {item.marketMatch ? (
                    <p className="audit-note">
                      Current market match: {Math.round(item.marketMatch.relevance_score * 100)}% / {item.marketMatch.signal_direction}
                    </p>
                  ) : null}
                  {item.researchJobs.length || item.researchReports.length ? (
                    <>
                      <p className="audit-note">
                        Research evidence: {item.researchEvidence.length} evidence item(s) from {item.researchJobs.length} job(s) / {item.researchReports.length} saved brief(s)
                      </p>
                      <div className="audit-evidence-list" aria-label="Research evidence references">
                        {item.researchJobs.slice(0, 2).map((job) => (
                          <span className="audit-evidence-chip" key={job.job_id}>
                            Job {shortIdentifier(job.job_id)} / {job.status}
                          </span>
                        ))}
                        {item.researchReports.slice(0, 2).map((report) => (
                          <span className="audit-evidence-chip" key={report.report_id}>
                            Brief {shortIdentifier(report.report_id)} / {report.review_status}
                          </span>
                        ))}
                      </div>
                    </>
                  ) : (
                    <p className="audit-note muted">No recent Research Job or saved brief evidence found for this raw source.</p>
                  )}
                  {expandedAuditRawId === item.candidate.raw_id ? (
                    <div className="audit-evidence-detail" aria-label="Research evidence detail">
                      {item.researchEvidence.map((evidence) => (
                        <div className="audit-evidence-row" key={`${evidence.sourceKind}-${evidence.sourceId}-${evidence.evidenceId}`}>
                          <div className="audit-evidence-row-head">
                            <span className="audit-evidence-source">
                              {evidence.sourceKind} {shortIdentifier(evidence.sourceId)}
                            </span>
                            <span>{evidence.sourceStatus}</span>
                          </div>
                          <strong>{evidence.claim}</strong>
                          <p>{evidence.summary}</p>
                          <div className="audit-evidence-meta">
                            <span className={`aging-badge ${evidence.aging.status}`}>{evidence.aging.label}</span>
                            <span className={`recommendation-badge ${evidence.recommendation.action}`}>{evidence.recommendation.label}</span>
                            <span>{evidence.signalDirection}</span>
                            <span>{Math.round(evidence.confidence * 100)}% confidence</span>
                            <span>{Math.round(evidence.relevanceScore * 100)}% relevance</span>
                            <span>{evidence.eventId ?? "no event id"}</span>
                            <span>{evidence.citationCount} citations</span>
                            {evidence.sourceUrlCount ? <span>{evidence.sourceUrlCount} urls</span> : null}
                          </div>
                          <p className="audit-recommendation-note">{evidence.recommendation.reason}</p>
                          {evidence.citations.length ? (
                            <div className="audit-citation-list" aria-label="Evidence citations">
                              {evidence.citations.map((citation) => (
                                <div className="audit-citation-item" key={`${evidence.sourceId}-${evidence.evidenceId}-${citation.citationId}`}>
                                  <div>
                                    <strong>{citation.title ?? citation.sourceName}</strong>
                                    <small>
                                      {citation.sourceName} / {citation.sourceType} / {citation.aging.reason}
                                    </small>
                                  </div>
                                  {citation.url ? (
                                    <a href={citation.url} target="_blank" rel="noreferrer">
                                      {shortUrl(citation.url)}
                                    </a>
                                  ) : (
                                    <span>{citation.citationId}</span>
                                  )}
                                  {citation.snippet ? <p>{citation.snippet}</p> : null}
                                </div>
                              ))}
                            </div>
                          ) : null}
                          {evidence.sourceUrls.length ? (
                            <div className="audit-source-url-list" aria-label="Evidence source urls">
                              {evidence.sourceUrls.map((url) => (
                                <a href={url} target="_blank" rel="noreferrer" key={`${evidence.sourceId}-${evidence.evidenceId}-${url}`}>
                                  {shortUrl(url)}
                                </a>
                              ))}
                            </div>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  ) : null}
                  <div className="audit-actions">
                    <button
                      type="button"
                      onClick={() => {
                        setRawIdFilter(item.candidate.raw_id);
                        setProvenanceFilter("extracted_candidate");
                        setCandidateStatusFilter(item.candidate.status);
                        if (item.canonicalEvent) {
                          setSelectedId(item.canonicalEvent.event_id);
                          setSelectedTime(new Date(item.canonicalEvent.event_time).getTime());
                        }
                      }}
                    >
                      Filter
                    </button>
                    <button
                      type="button"
                      disabled={!item.canonicalEvent}
                      onClick={() => {
                        if (!item.canonicalEvent) return;
                        setSelectedId(item.canonicalEvent.event_id);
                        setSelectedTime(new Date(item.canonicalEvent.event_time).getTime());
                        setActiveTab("detail");
                      }}
                    >
                      Detail
                    </button>
                    <button
                      type="button"
                      disabled={!item.researchEvidence.length}
                      onClick={() => {
                        setExpandedAuditRawId((current) =>
                          current === item.candidate.raw_id ? null : item.candidate.raw_id
                        );
                      }}
                    >
                      Evidence
                    </button>
                    <button
                      type="button"
                      disabled={auditActionBusyId === item.candidate.raw_id}
                      onClick={() => executeAuditRecommendation(item)}
                    >
                      {auditActionBusyId === item.candidate.raw_id
                        ? "Working"
                        : recommendationCommandLabel(item.recommendation)}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </section>

          <section className={activeTab === "candidates" ? "side-content" : "side-content hidden"}>
            <div className="section-head">
              <div>
                <h2>Candidates</h2>
                <span className="queue-count">{candidateSummary(visibleCandidates)}</span>
              </div>
              <div className="source-action-buttons">
                <button
                  className="refresh-button"
                  type="button"
                  disabled={scheduledRefreshBusy || refreshBusy}
                  onClick={executeScheduledRefresh}
                >
                  {scheduledRefreshBusy ? "Running" : "Run due"}
                </button>
                <button
                  className="refresh-button"
                  type="button"
                  disabled={refreshBusy || scheduledRefreshBusy}
                  onClick={refreshSourceData}
                >
                  {refreshBusy ? "Refreshing" : "Refresh all"}
                </button>
              </div>
            </div>
            {candidateError ? <p className="inline-error">{candidateError}</p> : null}
            {scheduledRefreshResult ? (
              <p className={scheduledRefreshResult.batch?.failed_count ? "refresh-note warning" : "refresh-note"}>
                Scheduled: {scheduledRefreshResult.executed_count}/{scheduledRefreshResult.due_count} due sources executed / {scheduledRefreshResult.skipped_count} skipped
              </p>
            ) : null}
            {refreshBatchResult ? (
              <p className={refreshBatchResult.failed_count ? "refresh-note warning" : "refresh-note"}>
                {refreshBatchResult.completed_count}/{refreshBatchResult.requested_count} sources refreshed / {refreshBatchResult.failed_count} failed
              </p>
            ) : null}
            {refreshResult ? (
              <p className="refresh-note">
                {refreshResult.fetched_count} fetched / {refreshResult.new_count} new / {refreshResult.updated_count} updated / {refreshResult.seen_count} seen
              </p>
            ) : null}
            {sourceScheduleError ? <p className="inline-error">{sourceScheduleError}</p> : null}
            <div className="source-schedule-list" aria-label="Source schedule plan">
              {sourceSchedule.length ? (
                sourceSchedule.map((item) => (
                  <article className={`source-schedule-card ${item.schedule_status}`} key={item.source_id}>
                    <div>
                      <strong>{item.name}</strong>
                      <small>
                        {item.connector} / {item.update_frequency ?? "manual"} / {item.automation_status} / {item.last_run_status ?? "no runs"}
                      </small>
                    </div>
                    <span>{item.schedule_status}</span>
                    <p>
                      {item.next_refresh_at ? `Next ${shortDateTime(item.next_refresh_at)}` : item.message}
                      {item.last_refreshed_at ? ` / Last ${shortDateTime(item.last_refreshed_at)}` : ""}
                      {item.human_review_required ? " / Review required" : ""}
                    </p>
                  </article>
                ))
              ) : (
                <p className="empty-state">No source schedule entries.</p>
              )}
            </div>
            {sourceDryRunError ? <p className="inline-error">{sourceDryRunError}</p> : null}
            {sourceDryRun ? (
              <div className="source-dry-run-panel" aria-label="Scheduled refresh dry run">
                <div className="source-dry-run-head">
                  <strong>{sourceDryRun.due_count} would refresh</strong>
                  <span>{sourceDryRun.skipped_count} skipped</span>
                </div>
                <div className="source-dry-run-list">
                  {sourceDryRun.items.map((item) => (
                    <span className={item.would_refresh ? "will-refresh" : ""} key={item.source_id}>
                      {item.source_id} / {item.schedule_status}
                    </span>
                  ))}
                </div>
              </div>
            ) : null}
            {refreshRunError ? <p className="inline-error">{refreshRunError}</p> : null}
            <div className="refresh-run-list" aria-label="Source refresh run history">
              {refreshRuns.length ? (
                refreshRuns.map((run) => (
                  <article className={`refresh-run-card ${run.status}`} key={run.run_id}>
                    <div>
                      <strong>{run.source_id}</strong>
                      <small>
                        {run.connector ?? "unknown connector"} / {shortDateTime(run.completed_at)} / {run.duration_ms}ms
                      </small>
                    </div>
                    <span>{run.status}</span>
                    {run.result ? (
                      <p>
                        {run.result.fetched_count} fetched / {run.result.new_count} new / {run.result.updated_count} updated / {run.result.seen_count} seen
                      </p>
                    ) : run.error ? (
                      <p>{run.error}</p>
                    ) : null}
                  </article>
                ))
              ) : (
                <p className="empty-state">No refresh runs recorded yet.</p>
              )}
            </div>
            <div className="cluster-list" aria-label="Candidate evidence groups">
              {candidateClusters.slice(0, 6).map((cluster) => (
                <article className={cluster.candidate_count > 1 ? "cluster-card merged" : "cluster-card"} key={cluster.cluster_id}>
                  <div className="cluster-card-head">
                    <strong>{cluster.representative.candidate.event.title}</strong>
                    <span>{cluster.candidate_count} src</span>
                  </div>
                  <small>
                    {cluster.event_type} / {cluster.location_text} / {cluster.event_date}
                  </small>
                  <div className="candidate-meta">
                    <span>{Math.round(cluster.average_event_confidence * 100)}% event</span>
                    <span>{Math.round(cluster.average_location_confidence * 100)}% location</span>
                    <span>{cluster.source_names.length} sources</span>
                  </div>
                </article>
              ))}
            </div>
            <div className="candidate-list" aria-label="Candidate queue">
              {visibleCandidates.map((item) => (
                <article className="candidate-card" key={item.raw_id}>
                  <div className="candidate-card-head">
                    <span className="candidate-badges">
                      <span className={`status-badge ${item.status}`}>{item.status}</span>
                      <span className={`freshness-badge ${item.freshness_status}`}>{item.freshness_status}</span>
                    </span>
                    <span className="candidate-confidence">
                      {Math.round(item.candidate.extraction_confidence * 100)}%
                    </span>
                  </div>
                  <strong>{item.candidate.raw_source.title ?? item.candidate.event.title}</strong>
                  <small>
                    {item.candidate.event.event_type} / {item.candidate.event.location_text}
                  </small>
                  <p>{item.candidate.event.summary}</p>
                  <div className="candidate-meta">
                    <span>{item.candidate.objects.length} objects</span>
                    <span>{item.candidate.observations.length} observations</span>
                    {item.seen_count ? <span>{item.seen_count} fetches</span> : null}
                    {item.last_seen_at ? <span>{shortDateTime(item.last_seen_at)}</span> : null}
                  </div>
                  {item.reason ? <p className="candidate-reason">{item.reason}</p> : null}
                  <div className="decision-actions">
                    <button
                      className="decision-button accept"
                      type="button"
                      disabled={decisionBusyId === item.raw_id || item.status === "accepted"}
                      onClick={() => updateCandidateDecision(item, "accepted")}
                    >
                      Accept
                    </button>
                    <button
                      className="decision-button reject"
                      type="button"
                      disabled={decisionBusyId === item.raw_id || item.status === "rejected"}
                      onClick={() => updateCandidateDecision(item, "rejected")}
                    >
                      Reject
                    </button>
                  </div>
                </article>
              ))}
              {!visibleCandidates.length ? <p className="empty-state">No candidates match the active lineage filters.</p> : null}
            </div>
          </section>

          <section className={activeTab === "market" ? "side-content" : "side-content hidden"}>
            <div className="section-head">
              <h2>Market Match</h2>
              <span className="queue-count">{matches.length} matches</span>
            </div>
            <label htmlFor="market-question">Market question</label>
            <textarea
              id="market-question"
              value={marketQuestion}
              onChange={(event) => setMarketQuestion(event.target.value)}
              rows={5}
            />
            <button className="primary-button" onClick={runMarketMatch}>
              Match events
            </button>
            <div className="match-list">
              {matches.slice(0, 5).map((match) => (
                <article className="item-card match-item" key={match.event_id}>
                  <strong className="item-title">{match.title}</strong>
                  <span className="item-subtitle">
                    {Math.round(match.relevance_score * 100)}% / {match.signal_direction}
                  </span>
                  <p>{match.explanation}</p>
                </article>
              ))}
            </div>
          </section>
        </aside>
      </section>
    </main>
  );
}

function candidateSummary(candidates: CandidateQueueItem[]) {
  const waiting = candidates.filter((item) => item.status === "candidate").length;
  const accepted = candidates.filter((item) => item.status === "accepted").length;
  const rejected = candidates.filter((item) => item.status === "rejected").length;
  const fresh = candidates.filter((item) => item.freshness_status === "new" || item.freshness_status === "updated").length;
  return `${waiting} waiting / ${fresh} fresh / ${accepted} accepted / ${rejected} rejected`;
}

function eventProvenanceType(event: GeoEvent) {
  return event.provenance?.provenance_type ?? "seed_sample";
}

function groupResearchJobsByRawId(jobs: ResearchJob[]) {
  const jobsByRawId = new Map<string, ResearchJob[]>();
  jobs.forEach((job) => {
    job.result?.evidence.forEach((evidence) => {
      const rawId = evidence.provenance?.raw_id;
      if (!rawId) return;
      const existing = jobsByRawId.get(rawId) ?? [];
      if (!existing.some((item) => item.job_id === job.job_id)) {
        jobsByRawId.set(rawId, existing.concat(job));
      }
    });
  });
  return jobsByRawId;
}

function groupResearchReportsByRawId(reports: ResearchReport[]) {
  const reportsByRawId = new Map<string, ResearchReport[]>();
  reports.forEach((report) => {
    report.evidence.forEach((evidence) => {
      const rawId = evidence.provenance?.raw_id;
      if (!rawId) return;
      const existing = reportsByRawId.get(rawId) ?? [];
      if (!existing.some((item) => item.report_id === report.report_id)) {
        reportsByRawId.set(rawId, existing.concat(report));
      }
    });
  });
  return reportsByRawId;
}

function groupResearchEvidenceByRawId(jobs: ResearchJob[], reports: ResearchReport[]) {
  const evidenceByRawId = new Map<string, AuditResearchEvidenceRef[]>();
  const append = (rawId: string | null | undefined, evidence: AuditResearchEvidenceRef) => {
    if (!rawId) return;
    const existing = evidenceByRawId.get(rawId) ?? [];
    evidenceByRawId.set(rawId, existing.concat(evidence));
  };

  jobs.forEach((job) => {
    const citationsById = buildCitationMap(job.result?.citations ?? []);
    job.result?.evidence.forEach((evidence) => {
      const citations = resolveCitationRefs(evidence.citation_ids, citationsById);
      const sourceUrls = uniqueStrings(citations.map((citation) => citation.url).filter(Boolean));
      const aging = buildEvidenceAging(evidence.provenance, citations);
      const recommendation = buildEvidenceRecommendation(aging, citations.length, sourceUrls.length);
      append(evidence.provenance?.raw_id, {
        sourceKind: "job",
        sourceId: job.job_id,
        sourceStatus: job.status,
        evidenceId: evidence.evidence_id,
        claim: evidence.claim,
        summary: evidence.summary,
        eventId: evidence.event_id,
        signalDirection: evidence.signal_direction,
        confidence: evidence.confidence,
        relevanceScore: evidence.relevance_score,
        citationCount: evidence.citation_ids.length,
        sourceUrlCount: sourceUrls.length,
        citations,
        sourceUrls,
        aging,
        recommendation
      });
    });
  });

  reports.forEach((report) => {
    const citationsById = buildCitationMap(report.citations);
    report.evidence.forEach((evidence) => {
      const citations = resolveCitationRefs(evidence.citation_ids, citationsById);
      const sourceUrls = uniqueStrings(
        evidence.source_urls.concat(citations.map((citation) => citation.url)).filter(Boolean)
      );
      const aging = buildEvidenceAging(evidence.provenance, citations);
      const recommendation = buildEvidenceRecommendation(aging, citations.length, sourceUrls.length);
      append(evidence.provenance?.raw_id, {
        sourceKind: "brief",
        sourceId: report.report_id,
        sourceStatus: report.review_status,
        evidenceId: evidence.evidence_id,
        claim: evidence.claim,
        summary: evidence.summary,
        eventId: evidence.event_id,
        signalDirection: evidence.signal_direction,
        confidence: evidence.confidence,
        relevanceScore: evidence.relevance_score,
        citationCount: evidence.citation_ids.length,
        sourceUrlCount: sourceUrls.length,
        citations,
        sourceUrls,
        aging,
        recommendation
      });
    });
  });

  return evidenceByRawId;
}

function buildCitationMap(citations: ResearchCitation[]) {
  return new Map(citations.map((citation) => [citation.citation_id, citation]));
}

function resolveCitationRefs(citationIds: string[], citationsById: Map<string, ResearchCitation>) {
  return citationIds.map((citationId) => {
    const citation = citationsById.get(citationId);
    return {
      citationId,
      sourceName: citation?.source_name ?? "Unknown source",
      title: citation?.title ?? null,
      url: citation?.url ?? "",
      sourceType: citation?.source_type ?? "other",
      publishedAt: citation?.published_at ?? null,
      snippet: citation?.snippet ?? null,
      aging: buildAgingSummary(citation?.published_at ?? null, "Citation")
    };
  });
}

function uniqueStrings(values: string[]) {
  return Array.from(new Set(values));
}

function buildSourceAging(candidate: CandidateQueueItem) {
  const rawSource = candidate.candidate.raw_source;
  if (rawSource.published_at) return buildAgingSummary(rawSource.published_at, "Published");
  if (rawSource.crawled_at) return buildAgingSummary(rawSource.crawled_at, "Crawled");
  if (candidate.last_seen_at) return buildAgingSummary(candidate.last_seen_at, "Last seen");
  return buildAgingSummary(candidate.first_seen_at, "First seen");
}

function buildEvidenceAging(provenance: EventProvenance | null, citations: AuditCitationRef[]) {
  if (provenance?.published_at) return buildAgingSummary(provenance.published_at, "Evidence source");
  if (provenance?.crawled_at) return buildAgingSummary(provenance.crawled_at, "Evidence crawled");

  const citationTimes = citations
    .map((citation) => citation.publishedAt)
    .filter((value): value is string => Boolean(value))
    .sort((a, b) => new Date(b).getTime() - new Date(a).getTime());
  return buildAgingSummary(citationTimes[0] ?? null, "Newest citation");
}

function buildSourceRecommendation(
  candidate: CandidateQueueItem,
  aging: AuditAgingSummary,
  researchEvidenceCount: number
): AuditRecommendation {
  if (candidate.status === "candidate") {
    return {
      action: "review",
      label: "Review candidate",
      reason: "Candidate is still waiting for human acceptance or rejection."
    };
  }

  if (candidate.status === "rejected") {
    return {
      action: "review",
      label: "Keep rejected",
      reason: "Rejected candidates should not be used as canonical research evidence."
    };
  }

  if (aging.status === "stale") {
    return {
      action: "refresh",
      label: "Refresh source",
      reason: "Source is stale; re-fetch or re-search before relying on it."
    };
  }

  if (aging.status === "unknown") {
    return {
      action: "review",
      label: "Check timestamp",
      reason: "No usable source timestamp; inspect the raw source before use."
    };
  }

  if (!researchEvidenceCount) {
    return {
      action: "research",
      label: "Run research",
      reason: "Accepted source has not reached the research evidence layer yet."
    };
  }

  if (aging.status === "current") {
    return {
      action: "monitor",
      label: "Monitor",
      reason: "Source is usable but no longer fresh; refresh if the decision is time-sensitive."
    };
  }

  return {
    action: "use",
    label: "Use",
    reason: "Source is fresh and already connected to research evidence."
  };
}

function buildEvidenceRecommendation(
  aging: AuditAgingSummary,
  citationCount: number,
  sourceUrlCount: number
): AuditRecommendation {
  if (aging.status === "stale") {
    return {
      action: "refresh",
      label: "Re-run research",
      reason: "Evidence is stale; repeat search or research before using the claim."
    };
  }

  if (aging.status === "unknown") {
    return {
      action: "review",
      label: "Verify manually",
      reason: "Evidence has no reliable timestamp; inspect citations before use."
    };
  }

  if (!citationCount && !sourceUrlCount) {
    return {
      action: "review",
      label: "Add citation",
      reason: "Evidence has no citation or source URL; verify support before use."
    };
  }

  if (aging.status === "current") {
    return {
      action: "monitor",
      label: "Monitor",
      reason: "Evidence is current but aging; refresh if the market question depends on latest status."
    };
  }

  return {
    action: "use",
    label: "Use",
    reason: "Evidence is fresh and has inspectable citation or source support."
  };
}

function recommendationCommandLabel(recommendation: AuditRecommendation) {
  if (recommendation.action === "review") return "Review";
  if (recommendation.action === "refresh") return "Refresh";
  if (recommendation.action === "research") return "Research";
  if (recommendation.action === "monitor") return "Monitor";
  return "Open";
}

function buildAuditResearchQuery(item: SourceAuditItem) {
  const event = item.candidate.candidate.event;
  const rawSource = item.candidate.candidate.raw_source;
  return [
    `Investigate whether this GEO event still matters: ${event.title}`,
    `Location: ${event.location_text}`,
    `Event type: ${event.event_type}`,
    `Summary: ${event.summary}`,
    rawSource.title ? `Raw source title: ${rawSource.title}` : null,
    rawSource.url ? `Raw source URL: ${rawSource.url}` : null
  ]
    .filter((value): value is string => Boolean(value))
    .join("\n");
}

function rawSourceRegistryId(item: SourceAuditItem) {
  const value = item.candidate.candidate.raw_source.raw_metadata.source_id;
  return typeof value === "string" && value.trim() ? value : null;
}

function buildAgingSummary(value: string | null | undefined, labelPrefix: string): AuditAgingSummary {
  if (!value) {
    return {
      status: "unknown",
      label: "Unknown age",
      observedAt: null,
      ageHours: null,
      reason: `${labelPrefix} time unavailable`
    };
  }

  const observedAt = new Date(value);
  if (Number.isNaN(observedAt.getTime())) {
    return {
      status: "unknown",
      label: "Unknown age",
      observedAt: value,
      ageHours: null,
      reason: `${labelPrefix} time invalid`
    };
  }

  const ageHours = Math.max(0, (Date.now() - observedAt.getTime()) / 36e5);
  const status = agingStatus(ageHours);
  return {
    status,
    label: agingLabel(status),
    observedAt: value,
    ageHours,
    reason: `${labelPrefix} ${shortDateTime(value)} / ${formatAge(ageHours)} old`
  };
}

function agingStatus(ageHours: number): AuditAgingStatus {
  if (ageHours <= 48) return "fresh";
  if (ageHours <= 168) return "current";
  return "stale";
}

function agingLabel(status: AuditAgingStatus) {
  if (status === "fresh") return "Fresh";
  if (status === "current") return "Current";
  if (status === "stale") return "Stale";
  return "Unknown age";
}

function formatAge(ageHours: number) {
  if (ageHours < 1) return "<1h";
  if (ageHours < 48) return `${Math.round(ageHours)}h`;
  return `${Math.round(ageHours / 24)}d`;
}

function shortDateTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(undefined, {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  });
}

function shortIdentifier(value: string) {
  return value.length <= 10 ? value : value.slice(0, 10);
}

function shortUrl(value: string) {
  try {
    const url = new URL(value);
    return url.hostname.replace(/^www\./, "");
  } catch {
    return value.length <= 36 ? value : `${value.slice(0, 33)}...`;
  }
}

function formatAuditActionLogDetail(log: AuditActionLogEntry) {
  return JSON.stringify(
    {
      action_id: log.action_id,
      event_id: log.event_id,
      source_id: log.source_id,
      research_job_id: log.research_job_id,
      recommendation: log.recommendation_label,
      error: log.error,
      metadata: log.metadata
    },
    null,
    2
  );
}

function buildCurrentObjectCatalog(
  observations: ObjectObservation[],
  objectById: Map<string, GeoObject>,
  eventById: Map<string, GeoEvent>,
  currentTime: number | null
): ObjectCatalogItem[] {
  const activeTime = currentTime ?? Number.POSITIVE_INFINITY;
  const latestByObjectId = new Map<string, ObjectCatalogItem>();

  observations.forEach((observation) => {
    const observedAt = new Date(observation.observed_at).getTime();
    if (observedAt > activeTime) return;

    const object = objectById.get(observation.object_id);
    const event = eventById.get(observation.event_id);
    if (!object || !event) return;

    const previous = latestByObjectId.get(observation.object_id);
    if (!previous || observedAt >= previous.time) {
      latestByObjectId.set(observation.object_id, {
        object,
        observation,
        event,
        time: observedAt
      });
    }
  });

  return Array.from(latestByObjectId.values()).sort((a, b) => b.time - a.time);
}
