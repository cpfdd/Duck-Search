import { useEffect, useRef, useState } from "react";

import type { GeoEvent } from "../timelineTypes";
import { pointCoordinates } from "../timelineTypes";
import { clueStatusLabel, clueTypeLabel, formatEventTime } from "../utils/clues";

declare global {
  interface Window {
    L?: any;
  }
}

function eventCoordinates(event: GeoEvent): [number, number] | null {
  const coordinates = pointCoordinates(event.geometry);
  if (!coordinates) return null;
  const [lon, lat] = coordinates;
  return [lat, lon];
}

function focusCoordinates(events: GeoEvent[]): [number, number][] {
  const coordinates = events
    .map((event) => eventCoordinates(event))
    .filter((item): item is [number, number] => item !== null);

  if (coordinates.length <= 2) return coordinates;

  const sortedLats = coordinates.map(([lat]) => lat).sort((a, b) => a - b);
  const sortedLons = coordinates.map(([, lon]) => lon).sort((a, b) => a - b);
  const medianLat = sortedLats[Math.floor(sortedLats.length / 2)];
  const medianLon = sortedLons[Math.floor(sortedLons.length / 2)];

  const clustered = coordinates.filter(
    ([lat, lon]) => Math.abs(lat - medianLat) <= 0.25 && Math.abs(lon - medianLon) <= 0.35
  );

  return clustered.length >= 3 ? clustered : coordinates;
}

type Props = {
  visibleEvents: GeoEvent[];
  selectedEvent: GeoEvent | null;
  selectedId: string | null;
  previewedEventId: string | null;
  relatedTimelineEvents: GeoEvent[];
  relatedTimelineEventIds: Set<string>;
  markerColor: (event: GeoEvent) => string;
  onSelect: (eventId: string) => void;
};

export default function DuckMapBoard({
  visibleEvents,
  selectedEvent,
  selectedId,
  previewedEventId,
  relatedTimelineEvents,
  relatedTimelineEventIds,
  markerColor,
  onSelect
}: Props) {
  const mapRef = useRef<any | null>(null);
  const layerRef = useRef<any | null>(null);
  const markerRefs = useRef<Map<string, any>>(new Map());
  const pendingPopupEventIdRef = useRef<string | null>(null);
  const initialViewportAppliedRef = useRef(false);
  const skipNextSelectionFlyRef = useRef(true);
  const [mapError, setMapError] = useState<string | null>(null);
  const [leafletReadyTick, setLeafletReadyTick] = useState(0);

  useEffect(() => {
    const mapNode = document.getElementById("duck-map");
    const L = window.L;

    if (!mapNode) return;
    if (!L) {
      setMapError("Map library is loading.");
      const retryId = window.setTimeout(() => setLeafletReadyTick((tick) => tick + 1), 150);
      return () => window.clearTimeout(retryId);
    }
    if (mapRef.current) return;

    let map: any | null = null;

    try {
      map = L.map(mapNode, {
        center: [30.67, 114.42],
        zoom: 9,
        minZoom: 4,
        maxZoom: 14,
        zoomControl: true,
        attributionControl: true
      });

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors"
      }).addTo(map);
    } catch (error) {
      setMapError(error instanceof Error ? error.message : "Map failed to initialize.");
      return;
    }

    mapRef.current = map;
    layerRef.current = L.layerGroup().addTo(map);
    setMapError(null);

    const resizeFrame = window.requestAnimationFrame(() => {
      if (mapRef.current !== map || !map?._mapPane) return;
      map.invalidateSize();
    });

    return () => {
      window.cancelAnimationFrame(resizeFrame);
      layerRef.current = null;
      mapRef.current = null;
      map?.remove();
    };
  }, [leafletReadyTick]);

  useEffect(() => {
    const map = mapRef.current;
    const layer = layerRef.current;
    const L = window.L;

    if (!map || !layer || !L) return;

    layer.clearLayers();
    markerRefs.current.clear();

    visibleEvents.forEach((event) => {
      const coordinates = pointCoordinates(event.geometry);
      if (!coordinates) return;
      const [lon, lat] = coordinates;
      const selected = event.event_id === selectedId;
      const previewed = event.event_id === previewedEventId;
      const related = relatedTimelineEventIds.has(event.event_id);
      const color = markerColor(event);
      const emphasized = selected || related || previewed;

      L.circle([lat, lon], {
        radius: Math.max(700, (event.uncertainty_radius_km ?? 1.2) * 1000),
        color,
        weight: selected ? 3 : previewed ? 2.6 : related ? 2.2 : 1.5,
        opacity: selected ? 0.88 : previewed ? 0.8 : related ? 0.72 : 0.52,
        fillColor: color,
        fillOpacity: selected ? 0.22 : previewed ? 0.18 : related ? 0.16 : 0.1,
        interactive: false
      }).addTo(layer);

      const marker = L.circleMarker([lat, lon], {
        radius: selected ? 11 : previewed ? 10 : related ? 9.5 : 8,
        color: "#08131d",
        weight: 2,
        fillColor: color,
        fillOpacity: 1,
        bubblingMouseEvents: false
      }).addTo(layer);
      markerRefs.current.set(event.event_id, marker);

      if (emphasized && !selected) {
        L.circleMarker([lat, lon], {
          radius: 13,
          color,
          weight: 1,
          fillColor: color,
          fillOpacity: 0.08,
          opacity: 0.5,
          interactive: false
        }).addTo(layer);
      }

      marker.bindTooltip(
        `
          <div class="duck-map-marker-label">
            <strong>${formatEventTime(event.event_time)}</strong>
            <span>${event.title}</span>
          </div>
        `,
        {
          direction: "top",
          offset: [0, -14],
          permanent: true,
          className: "duck-map-marker-tooltip"
        }
      );
      marker.bindPopup(
        `
          <div class="duck-map-popup-card">
            <span class="duck-map-popup-eyebrow">${clueTypeLabel(event.event_type)} / ${clueStatusLabel(event.status)}</span>
            <h3 class="duck-map-popup-title">${event.title}</h3>
            <p class="duck-map-popup-summary">${event.summary}</p>
            <div class="duck-map-popup-meta">
              <span>${event.location_text}</span>
              <span>${formatEventTime(event.event_time)}</span>
            </div>
            <small class="duck-map-popup-hint">Open the clue page for full details.</small>
          </div>
        `,
        {
          maxWidth: 320,
          className: "duck-map-popup"
        }
      );
      marker.on("click", () => {
        pendingPopupEventIdRef.current = event.event_id;
        onSelect(event.event_id);
      });
    });
    const pendingPopupEventId = pendingPopupEventIdRef.current;
    if (pendingPopupEventId) {
      const pendingMarker = markerRefs.current.get(pendingPopupEventId);
      if (pendingMarker) {
        pendingMarker.openPopup();
        pendingPopupEventIdRef.current = null;
      }
    }
  }, [markerColor, onSelect, previewedEventId, relatedTimelineEventIds, selectedId, visibleEvents]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !visibleEvents.length) return;

    const bounds = focusCoordinates(visibleEvents);
    if (!bounds.length) return;

    const fitFrame = window.requestAnimationFrame(() => {
      if (mapRef.current !== map || !map._mapPane) return;
      map.invalidateSize();
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 12, animate: false });
      initialViewportAppliedRef.current = true;
      skipNextSelectionFlyRef.current = true;
    });

    return () => window.cancelAnimationFrame(fitFrame);
  }, [visibleEvents]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map._mapPane || !selectedEvent || !initialViewportAppliedRef.current) return;

    if (skipNextSelectionFlyRef.current) {
      skipNextSelectionFlyRef.current = false;
      return;
    }

    const coordinates = eventCoordinates(selectedEvent);
    if (!coordinates) return;

    map.setView(coordinates, Math.max(map.getZoom(), 11), { animate: false });
  }, [selectedEvent]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !initialViewportAppliedRef.current) return;
    if (!relatedTimelineEvents.length) return;

    const bounds = focusCoordinates(relatedTimelineEvents);
    if (!bounds.length) return;

    if (!map._mapPane) return;
    map.invalidateSize();

    if (bounds.length === 1) {
      map.setView(bounds[0], Math.max(map.getZoom(), 11), { animate: false });
      return;
    }

    map.fitBounds(bounds, {
      padding: [60, 60],
      maxZoom: 12,
      animate: false
    });
  }, [relatedTimelineEvents]);

  return (
    <section className="duck-operational-board">
      <div className="duck-panel duck-map-stage duck-map-stage-board">
        <div className="duck-map-workspace">
          <div className="duck-map-wrap duck-map-wrap-integrated">
            <div className="duck-map-static-backdrop" aria-hidden="true">
              <span className="duck-map-river duck-map-river-main" />
              <span className="duck-map-river duck-map-river-branch" />
              <span className="duck-map-area-label duck-map-area-label-wuhan">Wuhan</span>
              <span className="duck-map-area-label duck-map-area-label-yangtze">Yangtze corridor</span>
              {visibleEvents.map((event) => {
                const coordinates = pointCoordinates(event.geometry);
                if (!coordinates) return null;
                const [lon, lat] = coordinates;
                const left = Math.min(94, Math.max(6, ((lon - 113.9) / 4.0) * 100));
                const top = Math.min(90, Math.max(8, ((31.0 - lat) / 0.8) * 100));
                return (
                  <span
                    key={`static-${event.event_id}`}
                    className={event.event_id === selectedId ? "duck-static-map-pin active" : "duck-static-map-pin"}
                    style={{ left: `${left}%`, top: `${top}%`, background: markerColor(event) }}
                  />
                );
              })}
            </div>
            <div id="duck-map" className="duck-map" />
            {mapError ? <div className="duck-map-fallback">{mapError}</div> : null}
          </div>
        </div>

        <div className="duck-map-legend duck-map-legend-bottom">
          <span><i className="duck-dot" style={{ background: "#ff7b57" }} />Event origin</span>
          <span><i className="duck-dot" style={{ background: "#f3b64f" }} />Verified clue</span>
          <span><i className="duck-dot" style={{ background: "#6da6ff" }} />Suspected area</span>
          <span><i className="duck-dot" style={{ background: "#7dd19b" }} />Recovery progress</span>
        </div>
      </div>
    </section>
  );
}
