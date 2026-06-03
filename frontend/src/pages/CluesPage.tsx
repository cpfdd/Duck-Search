import { useEffect, useMemo, useRef, useState } from "react";

import DuckClueDetail from "../components/DuckClueDetail";
import DuckClueStream from "../components/DuckClueStream";
import PublicSiteNav from "../components/PublicSiteNav";
import type { GeoEvent } from "../timelineTypes";
import { useDuckEvents } from "../utils/useDuckEvents";

const CLUE_PAGE_SIZE = 3;

function markerColor(event: GeoEvent) {
  if (event.status === "verified") return "#f3b64f";
  if (event.event_type === "suspected_area") return "#6da6ff";
  if (event.event_type === "duck_origin") return "#ff7b57";
  if (event.event_type === "recovery_progress") return "#7dd19b";
  return "#e7ede8";
}

export default function CluesPage() {
  const { events, loading, error } = useDuckEvents();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [hoveredEventId, setHoveredEventId] = useState<string | null>(null);
  const [clueAutoPlay, setClueAutoPlay] = useState(false);
  const [cluePageIndex, setCluePageIndex] = useState(0);
  const lastPagedSelectionRef = useRef<string | null>(null);

  const renderedClueEvents = useMemo(() => {
    return events.slice().sort((a, b) => {
      const score = (event: GeoEvent) => {
        if (event.event_id === selectedId) return 2;
        if (event.status === "verified") return 1;
        return 0;
      };
      return score(b) - score(a);
    });
  }, [events, selectedId]);

  const selectedEvent = renderedClueEvents.find((event) => event.event_id === selectedId) ?? renderedClueEvents[0] ?? null;
  const cluePageCount = Math.max(1, Math.ceil(renderedClueEvents.length / CLUE_PAGE_SIZE));
  const currentCluePageIndex = Math.min(cluePageIndex, cluePageCount - 1);
  const cluePageEvents = renderedClueEvents.slice(
    currentCluePageIndex * CLUE_PAGE_SIZE,
    currentCluePageIndex * CLUE_PAGE_SIZE + CLUE_PAGE_SIZE
  );

  useEffect(() => {
    if (!selectedId && renderedClueEvents.length) {
      setSelectedId(renderedClueEvents[0].event_id);
    }
  }, [renderedClueEvents, selectedId]);

  useEffect(() => {
    if (!clueAutoPlay || renderedClueEvents.length <= 1) return;
    const intervalId = window.setInterval(() => {
      const currentIndex = renderedClueEvents.findIndex((event) => event.event_id === selectedId);
      const nextIndex = currentIndex >= 0 ? (currentIndex + 1) % renderedClueEvents.length : 0;
      const nextEvent = renderedClueEvents[nextIndex];
      if (nextEvent) setSelectedId(nextEvent.event_id);
    }, 3600);

    return () => window.clearInterval(intervalId);
  }, [clueAutoPlay, renderedClueEvents, selectedId]);

  useEffect(() => {
    if (cluePageIndex > cluePageCount - 1) {
      setCluePageIndex(cluePageCount - 1);
    }
  }, [cluePageCount, cluePageIndex]);

  useEffect(() => {
    if (!selectedEvent) return;
    const selectionKey = selectedEvent.event_id;
    if (lastPagedSelectionRef.current === selectionKey) return;
    const targetIndex = renderedClueEvents.findIndex((event) => event.event_id === selectedEvent.event_id);
    if (targetIndex < 0) return;
    const nextPageIndex = Math.floor(targetIndex / CLUE_PAGE_SIZE);
    lastPagedSelectionRef.current = selectionKey;
    if (nextPageIndex !== cluePageIndex) {
      setCluePageIndex(nextPageIndex);
    }
  }, [cluePageIndex, renderedClueEvents, selectedEvent]);

  function handleCluePageChange(nextPageIndex: number) {
    if (nextPageIndex < 0 || nextPageIndex >= cluePageCount) return;
    setCluePageIndex(nextPageIndex);
  }

  return (
    <main className="public-page-shell">
      <PublicSiteNav />
      <div className="public-page-body">
        {loading || error ? (
          <div className={error ? "public-data-state error" : "public-data-state"}>
            {error ? `后台线索加载失败：${error}` : "正在从后台加载线索列表..."}
          </div>
        ) : null}
        <section className="duck-clues-page-grid">
          <DuckClueStream
            clueView="all"
            clueAutoPlay={clueAutoPlay}
            renderedClueEvents={renderedClueEvents}
            cluePageEvents={cluePageEvents}
            cluePageCount={cluePageCount}
            currentCluePageIndex={currentCluePageIndex}
            selectedEventId={selectedId}
            hoveredEventId={hoveredEventId}
            relatedClueEventIds={new Set()}
            markerColor={markerColor}
            onStartAutoPlay={() => setClueAutoPlay(true)}
            onStopAutoPlay={() => setClueAutoPlay(false)}
            onPageChange={handleCluePageChange}
            onSelect={setSelectedId}
            onHoverChange={setHoveredEventId}
          />
          <DuckClueDetail selectedEvent={selectedEvent} />
        </section>
      </div>
    </main>
  );
}
