import { useEffect, useState } from "react";

import type { GeoEvent } from "../timelineTypes";
import { duckPointToEvent, fetchPublicDuckPoints, sortDuckEvents } from "./duckPoints";

export function useDuckEvents() {
  const [events, setEvents] = useState<GeoEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    setLoading(true);
    fetchPublicDuckPoints()
      .then((points) => {
        if (cancelled) return;
        setEvents(sortDuckEvents(points.map(duckPointToEvent)));
        setError(null);
      })
      .catch((loadError: unknown) => {
        if (cancelled) return;
        setEvents([]);
        setError(loadError instanceof Error ? loadError.message : "线索数据加载失败");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return { events, loading, error };
}
