type MetricHighlight = {
  value: string;
  label: string;
  note: string;
};

type MetricFact = {
  label: string;
  value: string;
};

type StatusItem = {
  label: string;
  value: string;
  note: string;
};

type Props = {
  highlights: MetricHighlight[];
  facts: MetricFact[];
  statuses: StatusItem[];
};

export default function DuckMetricsStrip({ highlights, facts, statuses }: Props) {
  return (
    <section className="duck-top-overview duck-top-overview-compact duck-top-overview-secondary">
      <div className="duck-panel duck-top-metrics-panel duck-top-metrics-panel-compact">
        <div className="duck-panel-head">
          <h2>关键数字</h2>
          <span>快速补齐事件规模感</span>
        </div>
        <div className="duck-metric-overview">
          <div className="duck-metric-highlight-grid">
            {highlights.map((fact) => (
              <article key={fact.label} className="duck-metric-card duck-metric-card-highlight">
                <strong>{fact.value}</strong>
                <span>{fact.label}</span>
                <small>{fact.note}</small>
              </article>
            ))}
          </div>
          <div className="duck-metric-fact-row">
            {facts.map((fact) => (
              <article key={fact.label} className="duck-metric-fact-card">
                <span>{fact.label}</span>
                <strong>{fact.value}</strong>
              </article>
            ))}
          </div>
        </div>
      </div>

      <div className="duck-panel duck-brief-panel duck-brief-panel-compact-secondary">
        <div className="duck-panel-head">
          <h2>当前锚点</h2>
          <span>把注意力集中到最关键的四条公开线索</span>
        </div>
        <div className="duck-brief-grid duck-brief-grid-compact">
          {statuses.map((item) => (
            <article key={item.label} className="duck-brief-card">
              <small>{item.label}</small>
              <strong>{item.value}</strong>
              <p>{item.note}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
