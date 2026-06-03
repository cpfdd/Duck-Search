import type { GeoEvent } from "../timelineTypes";

export function clueTypeLabel(eventType: string) {
  return {
    duck_origin: "事件起点",
    duck_sighting: "目击线索",
    suspected_area: "疑似滞留区",
    recovery_progress: "回收进展",
    public_report: "公众上报"
  }[eventType] ?? "线索";
}

export function clueStatusLabel(status: string) {
  return {
    verified: "已核验",
    disputed: "存疑",
    false: "已排除",
    unverified: "待核验"
  }[status] ?? "待处理";
}

export function sourceTypeLabel(sourceType: string | null | undefined) {
  return {
    news: "新闻",
    social: "群众上报",
    gov: "官方",
    other: "分析",
    rss: "订阅源"
  }[sourceType ?? "other"] ?? "其他来源";
}

export function clueActionHint(event: GeoEvent) {
  if (event.event_type === "duck_sighting") {
    return "优先联系巡护队或现场人员核验该点位。";
  }
  if (event.event_type === "suspected_area") {
    return "适合安排无人机、望远镜或沿岸巡查优先排查。";
  }
  if (event.event_type === "duck_origin") {
    return "作为事件起点，用于理解洪水冲散方向。";
  }
  if (event.event_type === "recovery_progress") {
    return "用于说明回收进展，不代表单一具体搜索点位。";
  }
  return "建议结合图片、时间和现场观察继续核验。";
}

export function formatEventTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("zh-CN", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  });
}

export function shortHost(url: string | null | undefined) {
  if (!url) return "无链接";
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}
