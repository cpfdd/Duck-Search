import { useEffect, useMemo, useState } from "react";

import DuckMapBoard from "../components/DuckMapBoard";
import PublicSiteNav from "../components/PublicSiteNav";
import type { GeoEvent } from "../timelineTypes";
import { eventTimeline } from "../utils/publicContent";
import { useDuckEvents } from "../utils/useDuckEvents";

function markerColor(event: GeoEvent) {
  if (event.status === "verified") return "#f3b64f";
  if (event.event_type === "suspected_area") return "#6da6ff";
  if (event.event_type === "duck_origin") return "#ff7b57";
  if (event.event_type === "recovery_progress") return "#7dd19b";
  return "#e7ede8";
}

export default function PublicDuckPage() {
  const { events, loading, error } = useDuckEvents();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeTimelineId, setActiveTimelineId] = useState<string | null>(eventTimeline[0]?.id ?? null);
  const [typeFilter, setTypeFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  useEffect(() => {
    if (!events.length) {
      setSelectedId(null);
      return;
    }
    const initialEventId =
      eventTimeline[0]?.relatedEventIds?.find((eventId) => events.some((event) => event.event_id === eventId)) ??
      events[0]?.event_id ??
      null;
    setSelectedId(initialEventId);
  }, [events]);

  const visibleEvents = useMemo(() => {
    return events.filter((event) => {
      if (typeFilter !== "all" && event.event_type !== typeFilter) return false;
      if (statusFilter !== "all" && event.status !== statusFilter) return false;
      return true;
    });
  }, [events, statusFilter, typeFilter]);

  const selectedEvent =
    visibleEvents.find((event) => event.event_id === selectedId) ??
    visibleEvents[0] ??
    null;
  const activeTimelineItem = eventTimeline.find((item) => item.id === activeTimelineId) ?? eventTimeline[0] ?? null;
  const relatedTimelineEvents = visibleEvents.filter((event) =>
    activeTimelineItem?.relatedEventIds?.includes(event.event_id) ?? false
  );
  const relatedTimelineEventIds = new Set(relatedTimelineEvents.map((event) => event.event_id));
  const previewedEventId = selectedId;

  useEffect(() => {
    if (!selectedEvent) {
      setSelectedId(visibleEvents[0]?.event_id ?? null);
    }
  }, [selectedEvent, visibleEvents]);

  useEffect(() => {
    if (!selectedEvent) return;
    const matchedTimeline = eventTimeline.find((item) => item.relatedEventIds?.includes(selectedEvent.event_id));
    if (matchedTimeline && matchedTimeline.id !== activeTimelineId) {
      setActiveTimelineId(matchedTimeline.id);
    }
  }, [activeTimelineId, selectedEvent]);

  function handleClueSelect(eventId: string) {
    setSelectedId(eventId);
    const matchedTimeline = eventTimeline.find((item) => item.relatedEventIds?.includes(eventId));
    if (matchedTimeline) {
      setActiveTimelineId(matchedTimeline.id);
    }
  }

  return (
    <main className="public-page-shell">
      <PublicSiteNav />
      <div className="public-page-body">
        {loading || error ? (
          <div className={error ? "public-data-state error" : "public-data-state"}>
            {error ? `后台线索加载失败：${error}` : "正在从后台加载线索点位..."}
          </div>
        ) : null}
        <DuckMapBoard
          visibleEvents={visibleEvents}
          selectedEvent={selectedEvent}
          selectedId={selectedId}
          previewedEventId={previewedEventId}
          relatedTimelineEvents={relatedTimelineEvents}
          relatedTimelineEventIds={relatedTimelineEventIds}
          markerColor={markerColor}
          onSelect={handleClueSelect}
        />
      </div>
    </main>
  );
}
