import { useEffect, useMemo, useRef, useState } from "react";

export type DuckTimelineItem = {
  id: string;
  time: string;
  title: string;
  detail: string;
  relatedEventIds?: string[];
};

type Props = {
  items: DuckTimelineItem[];
  title?: string;
  subtitle?: string;
  initialActiveId?: string;
  activeId?: string | null;
  onActiveChange?: (item: DuckTimelineItem, meta?: { source: "manual" | "auto" }) => void;
  variant?: "default" | "hero";
  autoPlayMs?: number;
};

export default function DuckEventTimeline({
  items,
  title = "事件经过",
  subtitle = "关键时间线",
  initialActiveId,
  activeId,
  onActiveChange,
  variant = "default",
  autoPlayMs
}: Props) {
  const orderedItems = useMemo(() => items.slice(), [items]);
  const [internalActiveId, setInternalActiveId] = useState<string | null>(initialActiveId ?? orderedItems[0]?.id ?? null);
  const [paused, setPaused] = useState(false);
  const itemRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const railRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!orderedItems.length) {
      setInternalActiveId(null);
      return;
    }

    setInternalActiveId((current) => {
      if (current && orderedItems.some((item) => item.id === current)) {
        return current;
      }
      return initialActiveId ?? orderedItems[0].id;
    });
  }, [initialActiveId, orderedItems]);

  const resolvedActiveId = activeId ?? internalActiveId;
  const activeIndex = Math.max(
    0,
    orderedItems.findIndex((item) => item.id === resolvedActiveId)
  );
  const activeItem = orderedItems[activeIndex] ?? null;

  useEffect(() => {
    if (variant !== "hero" || !activeItem) return;
    const rail = railRef.current;
    const node = itemRefs.current[activeItem.id];
    if (!rail || !node) return;

    const targetTop = node.offsetTop - rail.clientHeight / 2 + node.clientHeight / 2;
    rail.scrollTo({
      top: Math.max(0, targetTop),
      behavior: "smooth"
    });
  }, [activeItem, variant]);

  useEffect(() => {
    if (!autoPlayMs || autoPlayMs <= 0 || paused || orderedItems.length <= 1 || !activeItem) {
      return;
    }

    const timer = window.setInterval(() => {
      const nextIndex = (activeIndex + 1) % orderedItems.length;
      handleSelect(orderedItems[nextIndex], "auto");
    }, autoPlayMs);

    return () => window.clearInterval(timer);
  }, [activeIndex, activeItem, autoPlayMs, orderedItems, paused]);

  function handleSelect(item: DuckTimelineItem, source: "manual" | "auto" = "manual") {
    if (activeId === undefined) {
      setInternalActiveId(item.id);
    }
    onActiveChange?.(item, { source });
  }

  if (!orderedItems.length) {
    return null;
  }

  return (
    <section
      className={`duck-timeline-section duck-timeline-section-${variant}`}
      aria-label={title}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
    >
      <div className={`duck-panel duck-timeline-panel duck-timeline-panel-${variant}`}>
        <div className="duck-panel-head">
          <h2>{title}</h2>
          <span>{autoPlayMs ? (paused ? "已暂停滚动" : "滚动播报中") : subtitle}</span>
        </div>

        {variant === "hero" ? (
          <div className="duck-live-layout">
            <div className="duck-live-stage" role="tabpanel">
              {activeItem ? (
                <>
                  <div className="duck-live-stage-meta">
                    <span className="duck-live-pill">事件直播</span>
                    <span className="duck-timeline-detail-index">
                      节点 {String(activeIndex + 1).padStart(2, "0")} / {String(orderedItems.length).padStart(2, "0")}
                    </span>
                  </div>
                  <small className="duck-timeline-detail-time">{activeItem.time}</small>
                  <h3>{activeItem.title}</h3>
                  <p>{activeItem.detail}</p>
                </>
              ) : null}
            </div>

            <div className="duck-live-rail" role="tablist" aria-label={title} ref={railRef}>
              {orderedItems.map((item, index) => {
                const isActive = item.id === activeItem?.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    className={`duck-live-node${isActive ? " active" : ""}`}
                    onClick={() => handleSelect(item)}
                    ref={(node) => {
                      itemRefs.current[item.id] = node;
                    }}
                  >
                    <span className="duck-live-node-index">{String(index + 1).padStart(2, "0")}</span>
                    <span className="duck-live-node-copy">
                      <small>{item.time}</small>
                      <strong>{item.title}</strong>
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="duck-timeline-layout">
            <div className="duck-timeline-rail" role="tablist" aria-label={title}>
              <span className="duck-timeline-line" aria-hidden="true" />
              {orderedItems.map((item, index) => {
                const isActive = item.id === activeItem?.id;
                const isPast = index < activeIndex;

                return (
                  <button
                    key={item.id}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    className={`duck-timeline-node${isActive ? " active" : ""}${isPast ? " past" : ""}`}
                    onClick={() => handleSelect(item)}
                  >
                    <span className="duck-timeline-marker" aria-hidden="true" />
                    <span className="duck-timeline-node-copy">
                      <small>{item.time}</small>
                      <strong>{item.title}</strong>
                    </span>
                  </button>
                );
              })}
            </div>

            <div className="duck-timeline-detail" role="tabpanel">
              {activeItem ? (
                <>
                  <span className="duck-timeline-detail-index">
                    节点 {String(activeIndex + 1).padStart(2, "0")}
                  </span>
                  <small className="duck-timeline-detail-time">{activeItem.time}</small>
                  <h3>{activeItem.title}</h3>
                  <p>{activeItem.detail}</p>
                </>
              ) : null}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
