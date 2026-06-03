import type { GeoEvent } from "../timelineTypes";
import { clueStatusLabel, clueTypeLabel, formatEventTime } from "../utils/clues";

type Props = {
  clueView: "all" | "timeline";
  clueAutoPlay: boolean;
  renderedClueEvents: GeoEvent[];
  cluePageEvents: GeoEvent[];
  cluePageCount: number;
  currentCluePageIndex: number;
  selectedEventId: string | null;
  hoveredEventId: string | null;
  relatedClueEventIds: Set<string>;
  markerColor: (event: GeoEvent) => string;
  onStartAutoPlay: () => void;
  onStopAutoPlay: () => void;
  onPageChange: (nextPageIndex: number) => void;
  onSelect: (eventId: string) => void;
  onHoverChange: (eventId: string | null) => void;
};

export default function DuckClueStream({
  clueView,
  clueAutoPlay,
  renderedClueEvents,
  cluePageEvents,
  cluePageCount,
  currentCluePageIndex,
  selectedEventId,
  hoveredEventId,
  relatedClueEventIds,
  markerColor,
  onStartAutoPlay,
  onStopAutoPlay,
  onPageChange,
  onSelect,
  onHoverChange
}: Props) {
  return (
    <aside className="duck-panel duck-clue-stream-panel">
      <div className="duck-panel-head">
        <h2>辅助线索流</h2>
        <span>{clueView === "timeline" ? "当前节点相关" : "辅助浏览卡组"}</span>
      </div>
      <div className="duck-clue-stream-copy">
        <strong>补充浏览</strong>
        <p>首页优先通过地图点位查看线索，这里保留卡片列表作为辅助入口。</p>
      </div>
      <div className="duck-clue-stream-controls" role="group" aria-label="线索流播放控制">
        <button
          type="button"
          className={clueAutoPlay ? "duck-chip-button active" : "duck-chip-button"}
          onClick={onStartAutoPlay}
          disabled={renderedClueEvents.length <= 1}
        >
          滚动播放线索
        </button>
        <button
          type="button"
          className={!clueAutoPlay ? "duck-chip-button active" : "duck-chip-button"}
          onClick={onStopAutoPlay}
        >
          停止滚动播放
        </button>
      </div>
      <div className="duck-clue-stream-state">
        {clueAutoPlay ? "线索流播放中" : "线索流已停止"}，分页卡组展示，每页 3 条
      </div>
      <div className="duck-clue-pagination" role="navigation" aria-label="公开线索流分页">
        <button
          type="button"
          className="duck-chip-button"
          onClick={() => onPageChange(currentCluePageIndex - 1)}
          disabled={currentCluePageIndex === 0}
        >
          上一页
        </button>
        <div className="duck-clue-page-numbers">
          {Array.from({ length: cluePageCount }, (_, index) => (
            <button
              key={`clue-page-${index + 1}`}
              type="button"
              className={index === currentCluePageIndex ? "duck-chip-button active" : "duck-chip-button"}
              onClick={() => onPageChange(index)}
            >
              {String(index + 1).padStart(2, "0")}
            </button>
          ))}
        </div>
        <button
          type="button"
          className="duck-chip-button"
          onClick={() => onPageChange(currentCluePageIndex + 1)}
          disabled={currentCluePageIndex >= cluePageCount - 1}
        >
          下一页
        </button>
      </div>
      <div className="duck-clue-stream-list">
        {cluePageEvents.length ? (
          cluePageEvents.map((event) => (
            <button
              type="button"
              key={event.event_id}
              className={[
                "duck-clue-card",
                "duck-clue-card-stream",
                event.event_id === selectedEventId ? "active" : "",
                relatedClueEventIds.has(event.event_id) ? "related" : "",
                event.event_id === hoveredEventId ? "preview" : ""
              ]
                .filter(Boolean)
                .join(" ")}
              onClick={() => onSelect(event.event_id)}
              onMouseEnter={() => onHoverChange(event.event_id)}
              onMouseLeave={() => onHoverChange(null)}
              onFocus={() => onHoverChange(event.event_id)}
              onBlur={() => onHoverChange(null)}
            >
              <span className="duck-chip-row">
                <i className="duck-dot" style={{ background: markerColor(event) }} />
                <strong>{clueTypeLabel(event.event_type)}</strong>
                <em>{clueStatusLabel(event.status)}</em>
              </span>
              <h3>{event.title}</h3>
              <p>{event.summary}</p>
              <div className="duck-clue-footer">
                <small>{event.location_text}</small>
                <small>{formatEventTime(event.event_time)}</small>
              </div>
            </button>
          ))
        ) : (
          <div className="duck-empty">当前筛选条件下暂无线索，可稍后刷新后台数据。</div>
        )}
      </div>
    </aside>
  );
}
