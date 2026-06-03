import type { GeoEvent } from "../timelineTypes";
import { clueActionHint, clueStatusLabel, clueTypeLabel, formatEventTime, shortHost, sourceTypeLabel } from "../utils/clues";

type Props = {
  selectedEvent: GeoEvent | null;
};

export default function DuckClueDetail({ selectedEvent }: Props) {
  const primarySource = selectedEvent?.sources?.[0] ?? null;

  return (
    <div className="duck-panel duck-clue-detail-band">
      {selectedEvent ? (
        <>
          <div className="duck-panel-head">
            <h2>当前选中线索</h2>
            <span>点击地图点位查看摘要，新闻内容由后台维护</span>
          </div>
          <div className="duck-detail-meta">
            <span>{clueTypeLabel(selectedEvent.event_type)}</span>
            <span>{clueStatusLabel(selectedEvent.status)}</span>
            <span>{selectedEvent.location_text}</span>
            <span>{formatEventTime(selectedEvent.event_time)}</span>
          </div>
          <p className="duck-detail-summary">{selectedEvent.summary}</p>
          <div className="duck-clue-detail-grid">
            <div className="duck-source-box">
              <strong>来源与核验</strong>
              <small>
                {primarySource
                  ? `${primarySource.source_name} / ${sourceTypeLabel(primarySource.source_type)} / ${shortHost(primarySource.url)}`
                  : "暂无来源信息"}
              </small>
              {primarySource?.summary ? <p>{primarySource.summary}</p> : null}
              <div className="duck-confidence-row">
                <span>位置可信度 {Math.round(selectedEvent.location_confidence * 100)}%</span>
                <span>事件可信度 {Math.round(selectedEvent.event_confidence * 100)}%</span>
                <span>{selectedEvent.human_review_required ? "仍需人工复核" : "已完成人工判断"}</span>
              </div>
            </div>
            <div className="duck-action-box">
              <strong>建议动作</strong>
              <p>{clueActionHint(selectedEvent)}</p>
            </div>
          </div>
        </>
      ) : (
        <div className="duck-empty">当前没有可展示的线索详情，请调整筛选条件后重试。</div>
      )}
    </div>
  );
}
