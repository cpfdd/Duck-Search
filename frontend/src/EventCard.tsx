import { ObjectIcon } from "./ObjectIcon";
import type { GeoEvent, GeoObject, ObjectObservation } from "./timelineTypes";
import { objectTypeLabels } from "./timelineTypes";

export type { GeoEvent } from "./timelineTypes";

export type EventObjectLink = {
  object: GeoObject;
  observation: ObjectObservation;
};

type Props = {
  event: GeoEvent;
  objectLinks?: EventObjectLink[];
};

export default function EventCard({ event, objectLinks = [] }: Props) {
  return (
    <article className="panel event-card">
      <p className="eyebrow">{event.category}</p>
      <h2>{event.title}</h2>
      <p className="summary">{event.summary}</p>

      <dl className="fact-grid">
        <div>
          <dt>Type</dt>
          <dd>{event.event_type}</dd>
        </div>
        <div>
          <dt>Location</dt>
          <dd>{event.location_text}</dd>
        </div>
        <div>
          <dt>Event confidence</dt>
          <dd>{Math.round(event.event_confidence * 100)}%</dd>
        </div>
        <div>
          <dt>Location confidence</dt>
          <dd>{Math.round(event.location_confidence * 100)}%</dd>
        </div>
        <div>
          <dt>Status</dt>
          <dd>{event.status}</dd>
        </div>
        <div>
          <dt>Review</dt>
          <dd>{event.human_review_required ? "Required" : "Not required"}</dd>
        </div>
      </dl>

      <section>
        <h3>Objects</h3>
        {objectLinks.length ? (
          <div className="object-list compact">
            {objectLinks.map(({ object, observation }) => (
              <span className={`object-pill ${object.object_type}`} key={observation.observation_id}>
                <ObjectIcon className="object-pill-icon" label={object.label} type={object.object_type} />
                <span>{object.label}</span>
                <small>{objectTypeLabels[object.object_type]} / {Math.round(observation.observation_confidence * 100)}%</small>
              </span>
            ))}
          </div>
        ) : (
          <p className="empty-state">No linked observations for this event.</p>
        )}
      </section>

      <section>
        <h3>Sources</h3>
        {event.sources.length ? (
          event.sources.map((source) => (
            <a className="source-link" href={source.url} key={source.url} rel="noreferrer" target="_blank">
              {source.source_name}
            </a>
          ))
        ) : (
          <p className="empty-state">No source links attached.</p>
        )}
      </section>

      {event.provenance ? (
        <section className="provenance-panel">
          <h3>Trace</h3>
          <div className="provenance-grid">
            <span>
              Source
              <strong>{event.provenance.source_name ?? "Seed sample"}</strong>
            </span>
            <span>
              Raw ID
              <strong>{event.provenance.raw_id ?? "n/a"}</strong>
            </span>
            <span>
              Status
              <strong>{event.provenance.candidate_status ?? event.provenance.provenance_type}</strong>
            </span>
            <span>
              Extraction
              <strong>{formatNullablePercent(event.provenance.extraction_confidence)}</strong>
            </span>
          </div>
          {event.provenance.decision_reason ? (
            <p className="provenance-note">{event.provenance.decision_reason}</p>
          ) : null}
          {event.provenance.source_url ? (
            <a className="source-link" href={event.provenance.source_url} rel="noreferrer" target="_blank">
              Open raw source
            </a>
          ) : null}
        </section>
      ) : null}
    </article>
  );
}

function formatNullablePercent(value: number | null) {
  return typeof value === "number" ? `${Math.round(value * 100)}%` : "n/a";
}
