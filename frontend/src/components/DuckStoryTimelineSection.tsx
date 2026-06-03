import DuckEventTimeline, { type DuckTimelineItem } from "../DuckEventTimeline";

type StatusItem = {
  label: string;
  value: string;
  note: string;
};

type Props = {
  items: DuckTimelineItem[];
  statuses: StatusItem[];
};

export default function DuckStoryTimelineSection({ items, statuses }: Props) {
  return (
    <section className="story-page-section">
      <div className="story-page-copy">
        <p className="duck-kicker">事件经过</p>
        <h1>从暴雨冲散到公众协作搜寻</h1>
        <p className="story-page-summary">
          这条时间线按照公开报道和关键线索节点梳理事件发展过程，用来帮助公众先理解事件，再回到地图里查看空间分布和线索细节。
        </p>
      </div>

      <div className="story-status-grid">
        {statuses.map((item) => (
          <article key={item.label} className="duck-brief-card">
            <small>{item.label}</small>
            <strong>{item.value}</strong>
            <p>{item.note}</p>
          </article>
        ))}
      </div>

      <DuckEventTimeline items={items} title="完整时间线" subtitle="关键节点与事件背景" />
    </section>
  );
}
