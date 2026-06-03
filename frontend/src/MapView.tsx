import { useEffect, useMemo, useRef, useState } from "react";

import { objectIconMarkup } from "./ObjectIcon";
import type { GeoEvent, GeoObject, GeoObjectType, ObjectObservation } from "./timelineTypes";
import { objectTypeLabels, pointCoordinates } from "./timelineTypes";

type Props = {
  events: GeoEvent[];
  timelineEvents: GeoEvent[];
  objects: GeoObject[];
  observations: ObjectObservation[];
  currentTime: number | null;
  selectedId: string | null;
  onSelect: (eventId: string) => void;
};

declare global {
  interface Window {
    L?: any;
  }
}

type LeafletLayers = {
  zones: any;
  routes: any;
  tracks: any;
  events: any;
  objects: any;
};

type ObjectSnapshot = {
  key: string;
  object: GeoObject;
  observation: ObjectObservation;
  nextObservation: ObjectObservation | null;
  currentEvent: GeoEvent;
  nextEvent: GeoEvent | null;
  currentPosition: [number, number];
  progress: number;
  trail: [number, number][];
};

const routeLines = [
  [
    [29.9668, 32.5498],
    [21.4858, 39.1925],
    [16.1, 41.2],
    [12.6235, 43.3386],
    [12.2, 47.1],
    [11.3, 50.45]
  ],
  [
    [9.082, -79.543],
    [27.9506, -82.4572],
    [29.9511, -90.0715],
    [29.7604, -95.3698]
  ],
  [
    [51.9244, 4.4792],
    [46.4825, 30.7233],
    [45.8, 31.4]
  ]
];

function eventLevel(event: GeoEvent) {
  if (event.human_review_required) return "critical";
  if (event.event_confidence >= 0.82) return "high";
  if (event.status === "verified") return "info";
  return "watch";
}

function eventColor(event: GeoEvent) {
  return {
    critical: "#e65f5c",
    high: "#df7d47",
    watch: "#e4b653",
    info: "#8fbd70"
  }[eventLevel(event)];
}

function objectColor(type: GeoObjectType) {
  return {
    vessel: "#56c7b5",
    port: "#e4b653",
    corridor: "#9ec7f1",
    facility: "#d3d0bd",
    energy_asset: "#d2afef",
    weather_system: "#82b8e9",
    conflict_zone: "#e65f5c",
    logistics_node: "#8fbd70",
    transport_route: "#8fbd70",
    market_topic: "#d3d0bd",
    source_actor: "#d3d0bd",
    unknown: "#d3d0bd"
  }[type];
}

function escapeHtml(value: string | number | null | undefined) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export default function MapView({
  events,
  timelineEvents,
  objects,
  observations,
  currentTime,
  selectedId,
  onSelect
}: Props) {
  const mapNodeRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<any>(null);
  const layersRef = useRef<LeafletLayers | null>(null);
  const [mapError, setMapError] = useState<string | null>(null);

  const viewKey = useMemo(() => {
    const eventKey = timelineEvents
      .map((event) => `${event.event_id}:${pointCoordinates(event.geometry)?.join(",") ?? "missing"}`)
      .join("|");
    const observationKey = observations
      .map((observation) => `${observation.observation_id}:${pointCoordinates(observation.geometry)?.join(",") ?? "missing"}`)
      .join("|");
    return `${eventKey}::${observationKey}`;
  }, [observations, timelineEvents]);

  useEffect(() => {
    if (!mapNodeRef.current || mapRef.current) return;

    const L = window.L;
    if (!L) {
      setMapError("Leaflet asset missing");
      return;
    }

    const map = L.map(mapNodeRef.current, {
      center: [16.1, 43.2],
      zoom: 4,
      minZoom: 2,
      maxZoom: 12,
      zoomControl: true,
      attributionControl: true,
      worldCopyJump: true
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 12,
      attribution: "&copy; OpenStreetMap contributors"
    })
      .on("tileerror", () => setMapError("Base map tiles unavailable"))
      .addTo(map);

    layersRef.current = {
      routes: L.layerGroup().addTo(map),
      zones: L.layerGroup().addTo(map),
      tracks: L.layerGroup().addTo(map),
      events: L.layerGroup().addTo(map),
      objects: L.layerGroup().addTo(map)
    };
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layersRef.current = null;
    };
  }, []);

  useEffect(() => {
    const L = window.L;
    const map = mapRef.current;
    const layers = layersRef.current;
    if (!L || !map || !layers) return;

    Object.values(layers).forEach((layer) => layer.clearLayers());

    const objectById = new Map(objects.map((object) => [object.object_id, object]));
    const eventById = new Map(timelineEvents.map((event) => [event.event_id, event]));
    const observationsByEvent = groupObservationsByEvent(observations);

    routeLines.forEach((route) => {
      L.polyline(route, {
        color: "#56c7b5",
        weight: 2,
        opacity: 0.68,
        dashArray: "8 10",
        interactive: false
      }).addTo(layers.routes);
    });

    events.forEach((event) => {
      const center = eventPosition(event);
      if (!center) return;

      const color = eventColor(event);
      const selected = event.event_id === selectedId;
      const eventObservations = observationsByEvent.get(event.event_id) ?? [];

      L.circle(center, {
        radius: Math.max(12000, (event.uncertainty_radius_km ?? 24) * 1000),
        color,
        weight: selected ? 3 : 1.5,
        opacity: selected ? 0.86 : 0.46,
        fillColor: color,
        fillOpacity: selected ? 0.2 : 0.11,
        dashArray: event.status === "verified" ? null : "7 7",
        interactive: false
      }).addTo(layers.zones);

      const eventMarker = L.marker(center, {
        icon: L.divIcon({
          className: "event-div-icon",
          html: `<div class="event-pin ${eventLevel(event)} ${selected ? "selected" : ""}"><span></span></div>`,
          iconSize: [30, 30],
          iconAnchor: [15, 15]
        })
      })
        .bindTooltip(`${event.title} / ${event.location_text}`, {
          direction: "top",
          offset: [0, -12]
        })
        .bindPopup(eventPopup(event, eventObservations, objectById));

      eventMarker.on("click", () => onSelect(event.event_id));
      eventMarker.addTo(layers.events);
    });

    buildObjectSnapshots(objects, observations, eventById, currentTime).forEach((snapshot) => {
      const {
        object,
        observation,
        nextObservation,
        currentPosition,
        currentEvent,
        nextEvent,
        trail,
        progress
      } = snapshot;
      const label = objectTypeLabels[object.object_type];
      const color = objectColor(object.object_type);
      const isSelected = currentEvent.event_id === selectedId;

      if (trail.length > 1) {
        L.polyline(trail, {
          color,
          weight: isSelected ? 2.5 : 1.5,
          opacity: isSelected ? 0.72 : 0.42,
          dashArray: nextObservation ? "7 8" : null,
          interactive: false
        }).addTo(layers.tracks);
      }

      const objectMarker = L.marker(currentPosition, {
        icon: L.divIcon({
          className: "object-div-icon",
          html: `<div class="object-chip ${object.object_type} ${nextObservation ? "moving" : ""} ${isSelected ? "selected" : ""}">${objectIconMarkup(object.object_type, object.label)}</div>`,
          iconSize: [30, 30],
          iconAnchor: [15, 15]
        })
      })
        .bindTooltip(`${label}: ${object.label}${nextObservation ? ` / moving ${Math.round(progress * 100)}%` : ""}`, {
          direction: "right",
          offset: [10, 0]
        })
        .bindPopup(objectPopup(object, observation, nextObservation, nextEvent, progress));

      objectMarker.on("click", () => onSelect(currentEvent.event_id));
      objectMarker.addTo(layers.objects);
    });
  }, [currentTime, events, objects, observations, onSelect, selectedId, timelineEvents]);

  useEffect(() => {
    const L = window.L;
    const map = mapRef.current;
    if (!L || !map) return;

    const positions = [
      ...timelineEvents.map(eventPosition),
      ...observations.map(observationPosition)
    ].filter((position): position is [number, number] => position !== null);

    if (!positions.length) return;

    const bounds = L.latLngBounds(positions);
    if (bounds.isValid()) {
      map.fitBounds(bounds, { padding: [42, 42], maxZoom: 6 });
    }
  }, [viewKey, observations, timelineEvents]);

  return (
    <div className="map-canvas">
      <div ref={mapNodeRef} className="risk-map" />
      {mapError ? <div className="map-fallback">{mapError}</div> : null}
      <div className="map-legend">
        <span><i className="legend-dot critical" />Review</span>
        <span><i className="legend-dot high" />High confidence</span>
        <span><i className="legend-dot watch" />Unverified</span>
        <span><i className="legend-line" />Object track</span>
      </div>
    </div>
  );
}

function groupObservationsByEvent(observations: ObjectObservation[]) {
  const grouped = new Map<string, ObjectObservation[]>();

  observations.forEach((observation) => {
    const eventObservations = grouped.get(observation.event_id) ?? [];
    eventObservations.push(observation);
    grouped.set(observation.event_id, eventObservations);
  });

  return grouped;
}

function eventPosition(event: GeoEvent): [number, number] | null {
  const coordinates = pointCoordinates(event.geometry);
  if (!coordinates) return null;

  const [lon, lat] = coordinates;
  return [lat, lon];
}

function observationPosition(observation: ObjectObservation): [number, number] | null {
  const coordinates = pointCoordinates(observation.geometry);
  if (!coordinates) return null;

  const [lon, lat] = coordinates;
  return [lat, lon];
}

function eventPopup(
  event: GeoEvent,
  observations: ObjectObservation[],
  objectById: Map<string, GeoObject>
) {
  return `
    <h3 class="map-popup-title">${escapeHtml(event.title)}</h3>
    <p class="map-popup-meta">${escapeHtml(event.location_text)} / ${escapeHtml(event.status)}</p>
    <p class="map-popup-meta">${Math.round(event.event_confidence * 100)}% event confidence / ${Math.round(event.location_confidence * 100)}% location confidence</p>
    <p class="map-popup-text">${escapeHtml(event.summary)}</p>
    <div class="map-popup-objects">
      ${observations
        .slice(0, 6)
        .map((observation) => {
          const object = objectById.get(observation.object_id);
          if (!object) return "";
          return `<span>${escapeHtml(objectTypeLabels[object.object_type])}: ${escapeHtml(object.label)}</span>`;
        })
        .join("")}
    </div>
  `;
}

function buildObjectSnapshots(
  objects: GeoObject[],
  observations: ObjectObservation[],
  eventById: Map<string, GeoEvent>,
  currentTime: number | null
): ObjectSnapshot[] {
  const activeTime = currentTime ?? Number.POSITIVE_INFINITY;
  const objectById = new Map(objects.map((object) => [object.object_id, object]));
  const observationsByObject = new Map<string, ObjectObservation[]>();

  observations.forEach((observation) => {
    if (!observationPosition(observation)) return;

    const objectObservations = observationsByObject.get(observation.object_id) ?? [];
    objectObservations.push(observation);
    observationsByObject.set(observation.object_id, objectObservations);
  });

  return Array.from(observationsByObject.values())
    .map((objectObservations): ObjectSnapshot | null => {
      const sortedObservations = objectObservations
        .slice()
        .sort((a, b) => new Date(a.observed_at).getTime() - new Date(b.observed_at).getTime());
      const first = sortedObservations[0];
      if (!first) return null;

      const firstTime = new Date(first.observed_at).getTime();
      if (activeTime < firstTime) return null;

      let previous = first;
      let next: ObjectObservation | null = null;

      for (const observation of sortedObservations) {
        const observedAt = new Date(observation.observed_at).getTime();
        if (observedAt <= activeTime) {
          previous = observation;
        } else if (!next) {
          next = observation;
        }
      }

      const previousPosition = observationPosition(previous);
      if (!previousPosition) return null;

      const nextPosition = next ? observationPosition(next) : null;
      const previousTime = new Date(previous.observed_at).getTime();
      const nextTime = next ? new Date(next.observed_at).getTime() : previousTime;
      const progress =
        next && nextPosition && nextTime !== previousTime
          ? (activeTime - previousTime) / (nextTime - previousTime)
          : 0;
      const currentPosition = nextPosition
        ? interpolate(previousPosition, nextPosition, progress)
        : previousPosition;
      const trail = sortedObservations
        .filter((observation) => new Date(observation.observed_at).getTime() <= activeTime)
        .map(observationPosition)
        .filter((position): position is [number, number] => position !== null);

      if (nextPosition) {
        trail.push(currentPosition);
      }

      const object = objectById.get(previous.object_id);
      const currentEvent = eventById.get(previous.event_id);
      if (!object || !currentEvent) return null;

      return {
        key: previous.object_id,
        object,
        observation: previous,
        nextObservation: next,
        currentEvent,
        nextEvent: next ? eventById.get(next.event_id) ?? null : null,
        currentPosition,
        progress,
        trail
      };
    })
    .filter((snapshot): snapshot is ObjectSnapshot => snapshot !== null);
}

function interpolate(start: [number, number], end: [number, number], progress: number): [number, number] {
  return [
    start[0] + (end[0] - start[0]) * progress,
    start[1] + (end[1] - start[1]) * progress
  ];
}

function objectPopup(
  object: GeoObject,
  observation: ObjectObservation,
  nextObservation: ObjectObservation | null = null,
  nextEvent: GeoEvent | null = null,
  progress = 0
) {
  return `
    <h3 class="map-popup-title">${escapeHtml(object.label)}</h3>
    <p class="map-popup-meta">${escapeHtml(objectTypeLabels[object.object_type])} / ${escapeHtml(observation.location_text)}</p>
    <p class="map-popup-meta">${Math.round(observation.observation_confidence * 100)}% observation confidence / ${Math.round(observation.location_confidence * 100)}% location confidence</p>
    <p class="map-popup-text">${escapeHtml(observation.state)}</p>
    <p class="map-popup-text">${escapeHtml(observation.evidence_text)}</p>
    ${
      nextObservation
        ? `<p class="map-popup-meta">${Math.round(progress * 100)}% toward next stage: ${escapeHtml(nextEvent?.location_text ?? nextObservation.location_text)}</p>`
        : ""
    }
  `;
}
