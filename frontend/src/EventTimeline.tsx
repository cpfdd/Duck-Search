import type { GeoEvent } from "./timelineTypes";

type Props = {
  events: GeoEvent[];
  selectedId: string | null;
  currentTime: number | null;
  onSelect: (eventId: string) => void;
  onTimeChange: (time: number) => void;
};

const categoryClass: Record<string, string> = {
  maritime: "maritime",
  conflict: "conflict",
  disaster: "disaster",
  infrastructure: "infrastructure"
};

export default function EventTimeline({ events, selectedId, currentTime, onSelect, onTimeChange }: Props) {
  const sortedEvents = events
    .slice()
    .sort((a, b) => new Date(a.event_time).getTime() - new Date(b.event_time).getTime());
  const selectedEvent =
    sortedEvents.find((event) => event.event_id === selectedId) ??
    sortedEvents[sortedEvents.length - 1];
  const timestamps = sortedEvents.map((event) => new Date(event.event_time).getTime());
  const minTime = Math.min(...timestamps);
  const maxTime = Math.max(...timestamps);
  const duration = Math.max(1, maxTime - minTime);
  const activeTime = clamp(currentTime ?? maxTime, minTime, maxTime);
  const activeLeft = ((activeTime - minTime) / duration) * 100;
  const rangeStep = Math.max(60 * 1000, Math.floor(duration / 540));
  const activeEvents = sortedEvents.filter((event) => new Date(event.event_time).getTime() <= activeTime);

  if (!sortedEvents.length) {
    return (
      <section className="event-timeline" aria-label="Event timeline">
        <div className="timeline-head">
          <div>
            <h2>Timeline</h2>
            <span>No visible events</span>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="event-timeline" aria-label="Event timeline">
      <div className="timeline-head">
        <div>
          <h2>Timeline</h2>
          <span>
            {formatDate(minTime)} UTC - {formatDate(maxTime)} UTC
          </span>
        </div>
        <div className="timeline-selected">
          <span>Time cursor</span>
          <strong>{formatDate(activeTime)} UTC</strong>
        </div>
      </div>

      <div className="timeline-rail" role="list" aria-label="Events by time">
        <span className="timeline-line" />
        <span className="timeline-progress" style={{ width: `${activeLeft}%` }} />
        <span className="timeline-cursor" style={{ left: `${activeLeft}%` }} />
        {sortedEvents.map((event, index) => {
          const time = new Date(event.event_time).getTime();
          const left = ((time - minTime) / duration) * 100;
          const isSelected = event.event_id === selectedEvent?.event_id;
          const isFuture = time > activeTime;
          const lane = index % 3;
          const category = categoryClass[event.category] ?? "default";

          return (
            <button
              className={`timeline-node ${category} ${isSelected ? "selected" : ""} ${isFuture ? "future" : ""}`}
              key={event.event_id}
              role="listitem"
              style={{
                left: `${Math.max(1, Math.min(99, left))}%`,
                "--lane": lane
              } as React.CSSProperties}
              title={`${formatDate(time)} UTC / ${event.title}`}
              type="button"
              onClick={() => {
                onTimeChange(time);
                onSelect(event.event_id);
              }}
            >
              <span className="timeline-dot" />
              <span className="timeline-card">
                <strong>{formatHour(time)}</strong>
                <small>{event.location_text}</small>
              </span>
            </button>
          );
        })}
      </div>

      <div className="timeline-control-row">
        <input
          className="timeline-range"
          min={minTime}
          max={maxTime}
          step={rangeStep}
          type="range"
          value={activeTime}
          onChange={(event) => onTimeChange(Number(event.currentTarget.value))}
          aria-label="Timeline time cursor"
        />
        <output>{activeEvents.length} active events</output>
      </div>

      <div className="timeline-strip" aria-label="Active events at selected time">
        {activeEvents
          .slice()
          .reverse()
          .slice(0, 8)
          .map((event) => (
            <button
              className={event.event_id === selectedEvent?.event_id ? "timeline-strip-item selected" : "timeline-strip-item"}
              key={event.event_id}
              type="button"
              onClick={() => onSelect(event.event_id)}
            >
              <span>{formatHour(new Date(event.event_time).getTime())}</span>
              <strong>{event.title}</strong>
            </button>
          ))}
      </div>
    </section>
  );
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

function formatDate(value: number) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "UTC"
  }).format(new Date(value));
}

function formatHour(value: number) {
  return new Intl.DateTimeFormat("en-US", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "UTC"
  }).format(new Date(value));
}
