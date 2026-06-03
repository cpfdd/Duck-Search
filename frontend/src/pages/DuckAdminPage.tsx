import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";

import PublicSiteNav from "../components/PublicSiteNav";
import {
  createDuckPoint,
  DUCK_ADMIN_TOKEN_STORAGE_KEY,
  type DuckNewsItem,
  type DuckPoint,
  type DuckPointPayload,
  type DuckPointStatus,
  type DuckPointVisibility,
  fetchAdminDuckPoints,
  updateDuckPoint,
  updateDuckPointPosition,
  verifyDuckAdminToken
} from "../utils/duckPoints";

declare global {
  interface Window {
    L?: any;
  }
}

type DuckPointForm = {
  point_id: string | null;
  title: string;
  description: string;
  latitude: string;
  longitude: string;
  status: DuckPointStatus;
  visibility: DuckPointVisibility;
  event_time: string;
  location_text: string;
  point_type: string;
  news: DuckNewsItem[];
};

const DEFAULT_CENTER = { latitude: 30.67, longitude: 114.42 };

const pointTypeOptions = [
  { value: "duck_sighting", label: "目击线索" },
  { value: "duck_origin", label: "事件起点" },
  { value: "suspected_area", label: "疑似区域" },
  { value: "recovery_progress", label: "回收进展" },
  { value: "public_report", label: "公众上报" }
];

export default function DuckAdminPage() {
  const savedToken = sessionStorage.getItem(DUCK_ADMIN_TOKEN_STORAGE_KEY) ?? "";
  const [token, setToken] = useState(savedToken);
  const [loginToken, setLoginToken] = useState(savedToken);
  const [points, setPoints] = useState<DuckPoint[]>([]);
  const [form, setForm] = useState<DuckPointForm>(() => emptyForm());
  const [visibilityFilter, setVisibilityFilter] = useState<"all" | DuckPointVisibility>("all");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [leafletRetryTick, setLeafletRetryTick] = useState(0);
  const [mapReadyTick, setMapReadyTick] = useState(0);
  const mapRef = useRef<any | null>(null);
  const layerRef = useRef<any | null>(null);

  const authenticated = Boolean(token);

  const visiblePoints = useMemo(() => {
    if (visibilityFilter === "all") return points;
    return points.filter((point) => point.visibility === visibilityFilter);
  }, [points, visibilityFilter]);

  useEffect(() => {
    if (!authenticated) return;
    refreshPoints(token);
  }, [authenticated, token]);

  useEffect(() => {
    if (!authenticated) return;

    const mapNode = document.getElementById("duck-admin-map");
    const L = window.L;
    if (!mapNode) return;

    if (!L) {
      const retryId = window.setTimeout(() => setLeafletRetryTick((tick) => tick + 1), 150);
      return () => window.clearTimeout(retryId);
    }

    if (mapRef.current) return;

    const map = L.map(mapNode, {
      center: [DEFAULT_CENTER.latitude, DEFAULT_CENTER.longitude],
      zoom: 10,
      minZoom: 4,
      maxZoom: 16
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    mapRef.current = map;
    layerRef.current = L.layerGroup().addTo(map);
    setMapReadyTick((tick) => tick + 1);

    const resizeFrame = window.requestAnimationFrame(() => map.invalidateSize());
    return () => {
      window.cancelAnimationFrame(resizeFrame);
      layerRef.current = null;
      mapRef.current = null;
      map.remove();
    };
  }, [authenticated, leafletRetryTick]);

  useEffect(() => {
    const map = mapRef.current;
    const layer = layerRef.current;
    const L = window.L;
    if (!map || !layer || !L) return;

    layer.clearLayers();

    const bounds: [number, number][] = [];
    visiblePoints.forEach((point) => {
      if (point.point_id === form.point_id) return;
      if (!isValidCoordinate(point.latitude, point.longitude)) return;

      bounds.push([point.latitude, point.longitude]);
      L.circleMarker([point.latitude, point.longitude], {
        radius: 7,
        color: "#111827",
        weight: 2,
        fillColor: markerColor(point),
        fillOpacity: 0.85
      })
        .addTo(layer)
        .bindTooltip(point.title)
        .on("click", () => setForm(pointToForm(point)));
    });

    const currentCoordinates = formCoordinates(form);
    if (currentCoordinates) {
      const [latitude, longitude] = currentCoordinates;
      bounds.push([latitude, longitude]);
      const marker = L.marker([latitude, longitude], {
        draggable: true,
        title: "当前编辑点位"
      }).addTo(layer);
      marker.bindTooltip("拖拽调整坐标", { direction: "top" });
      marker.on("dragend", () => {
        const next = marker.getLatLng();
        setForm((current) => ({
          ...current,
          latitude: String(roundCoordinate(next.lat)),
          longitude: String(roundCoordinate(next.lng))
        }));
        setMessage("坐标已更新，点击保存后前台才会固定显示。");
      });
    }

    if (bounds.length > 1) {
      map.fitBounds(bounds, { padding: [42, 42], maxZoom: 12, animate: false });
    } else {
      map.setView(bounds[0] ?? [DEFAULT_CENTER.latitude, DEFAULT_CENTER.longitude], 11, { animate: false });
    }
    map.invalidateSize();
  }, [form.latitude, form.longitude, form.point_id, mapReadyTick, visiblePoints]);

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);

    try {
      const cleanToken = loginToken.trim();
      await verifyDuckAdminToken(cleanToken);
      sessionStorage.setItem(DUCK_ADMIN_TOKEN_STORAGE_KEY, cleanToken);
      setToken(cleanToken);
      setMessage("后台口令验证通过。");
      await refreshPoints(cleanToken);
    } catch (loginError: unknown) {
      setError(loginError instanceof Error ? loginError.message : "后台口令验证失败");
    } finally {
      setBusy(false);
    }
  }

  async function refreshPoints(activeToken = token) {
    if (!activeToken) return;
    setBusy(true);
    setError(null);

    try {
      const payload = await fetchAdminDuckPoints(activeToken);
      setPoints(payload);
      if (form.point_id) {
        const current = payload.find((point) => point.point_id === form.point_id);
        if (current) {
          setForm(pointToForm(current));
          return;
        }
      }
      if (payload.length) setForm(pointToForm(payload[0]));
    } catch (loadError: unknown) {
      setError(loadError instanceof Error ? loadError.message : "后台点位加载失败");
    } finally {
      setBusy(false);
    }
  }

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await saveCurrentPoint();
  }

  async function handleSaveAndPublish() {
    await saveCurrentPoint("published");
  }

  async function saveCurrentPoint(visibilityOverride?: DuckPointVisibility) {
    setBusy(true);
    setError(null);
    setMessage(null);

    try {
      const payload = formToPayload({
        ...form,
        visibility: visibilityOverride ?? form.visibility
      });
      const savedPoint = form.point_id
        ? await updateDuckPoint(token, form.point_id, payload)
        : await createDuckPoint(token, payload);
      mergePoint(savedPoint);
      setForm(pointToForm(savedPoint));
      setMessage(saveMessageFor(savedPoint));
    } catch (saveError: unknown) {
      setError(saveError instanceof Error ? saveError.message : "保存失败");
    } finally {
      setBusy(false);
    }
  }

  async function handleSavePosition() {
    if (!form.point_id) {
      setMessage("新点位保存后即可固定坐标。");
      return;
    }

    const coordinates = formCoordinates(form);
    if (!coordinates) {
      setError("请输入有效的经纬度。");
      return;
    }

    setBusy(true);
    setError(null);
    setMessage(null);

    try {
      const savedPoint = await updateDuckPointPosition(token, form.point_id, {
        latitude: coordinates[0],
        longitude: coordinates[1]
      });
      mergePoint(savedPoint);
      setForm(pointToForm(savedPoint));
      setMessage("拖拽后的坐标已保存，前台刷新后会显示新位置。");
    } catch (positionError: unknown) {
      setError(positionError instanceof Error ? positionError.message : "坐标保存失败");
    } finally {
      setBusy(false);
    }
  }

  function mergePoint(point: DuckPoint) {
    setPoints((current) => {
      const exists = current.some((item) => item.point_id === point.point_id);
      const next = exists
        ? current.map((item) => (item.point_id === point.point_id ? point : item))
        : [point, ...current];
      return next.sort((a, b) => new Date(b.event_time).getTime() - new Date(a.event_time).getTime());
    });
  }

  function handleNewPoint() {
    setForm(emptyForm());
    setMessage("正在创建新点位。");
    setError(null);
  }

  function handleLogout() {
    sessionStorage.removeItem(DUCK_ADMIN_TOKEN_STORAGE_KEY);
    setToken("");
    setLoginToken("");
    setPoints([]);
    setForm(emptyForm());
  }

  function updateNewsItem(index: number, patch: Partial<DuckNewsItem>) {
    setForm((current) => ({
      ...current,
      news: current.news.map((item, itemIndex) => (itemIndex === index ? { ...item, ...patch } : item))
    }));
  }

  function addNewsItem() {
    setForm((current) => ({
      ...current,
      news: current.news.concat(emptyNews())
    }));
  }

  function removeNewsItem(index: number) {
    setForm((current) => ({
      ...current,
      news: current.news.length <= 1
        ? current.news
        : current.news.filter((_, itemIndex) => itemIndex !== index)
    }));
  }

  function updateFormField<K extends keyof DuckPointForm>(field: K, value: DuckPointForm[K]) {
    setForm((current) => ({
      ...current,
      [field]: value
    }));
  }

  return (
    <main className="duck-admin-shell">
      <PublicSiteNav />
      {!authenticated ? (
        <section className="duck-admin-login">
          <p className="duck-kicker">Duck-Search 后台</p>
          <h1>输入后台口令</h1>
          <form onSubmit={handleLogin}>
            <input
              autoFocus
              type="password"
              value={loginToken}
              onChange={(event) => setLoginToken(event.currentTarget.value)}
              placeholder="后台口令"
            />
            <button type="submit" disabled={busy || !loginToken.trim()}>
              进入后台
            </button>
          </form>
          {error ? <p className="duck-error">{error}</p> : null}
        </section>
      ) : (
        <section className="duck-admin-workspace">
          <aside className="duck-admin-sidebar">
            <div className="duck-admin-sidebar-head">
              <div>
                <p className="duck-kicker">Duck-Search</p>
                <h1>点位后台</h1>
              </div>
              <button type="button" onClick={handleLogout}>
                退出
              </button>
            </div>
            <div className="duck-admin-actions">
              <button type="button" onClick={handleNewPoint}>新增点位</button>
              <button type="button" onClick={() => refreshPoints()} disabled={busy}>刷新</button>
            </div>
            <label className="duck-admin-filter">
              发布状态
              <select
                value={visibilityFilter}
                onChange={(event) => setVisibilityFilter(event.currentTarget.value as "all" | DuckPointVisibility)}
              >
                <option value="all">全部</option>
                <option value="published">已发布</option>
                <option value="draft">草稿</option>
                <option value="hidden">隐藏</option>
              </select>
            </label>
            <div className="duck-admin-point-list">
              {visiblePoints.map((point) => (
                <button
                  type="button"
                  key={point.point_id}
                  className={point.point_id === form.point_id ? "duck-admin-point active" : "duck-admin-point"}
                  onClick={() => setForm(pointToForm(point))}
                >
                  <span>{point.title}</span>
                  <small>{point.visibility} / {point.status}</small>
                </button>
              ))}
              {!visiblePoints.length ? <p className="duck-empty">当前筛选下暂无点位。</p> : null}
            </div>
          </aside>

          <section className="duck-admin-main">
            <div className="duck-admin-map-panel">
              <div id="duck-admin-map" className="duck-admin-map" />
              <button type="button" className="duck-admin-save-position" onClick={handleSavePosition} disabled={busy}>
                保存拖拽坐标
              </button>
            </div>

            <form className="duck-admin-form" onSubmit={handleSave}>
              <div className="duck-admin-form-head">
                <div>
                  <p className="duck-kicker">{form.point_id ? "编辑点位" : "新增点位"}</p>
                  <h2>{form.title || "未命名点位"}</h2>
                </div>
                <div className="duck-admin-form-actions">
                  <button type="submit" disabled={busy}>
                    {busy ? "保存中" : "保存"}
                  </button>
                  <button type="button" onClick={handleSaveAndPublish} disabled={busy}>
                    保存并发布
                  </button>
                </div>
              </div>

              {message ? <p className="duck-admin-message">{message}</p> : null}
              {error ? <p className="duck-error">{error}</p> : null}

              <div className="duck-admin-grid">
                <label>
                  标题
                  <input
                    required
                    value={form.title}
                    onChange={(event) => updateFormField("title", event.currentTarget.value)}
                  />
                </label>
                <label>
                  位置文字
                  <input
                    value={form.location_text}
                    onChange={(event) => updateFormField("location_text", event.currentTarget.value)}
                  />
                </label>
                <label>
                  状态
                  <select
                    value={form.status}
                    onChange={(event) => updateFormField("status", event.currentTarget.value as DuckPointStatus)}
                  >
                    <option value="unverified">待核验</option>
                    <option value="verified">已核验</option>
                    <option value="disputed">存疑</option>
                    <option value="false">已排除</option>
                  </select>
                </label>
                <label>
                  发布控制
                  <select
                    value={form.visibility}
                    onChange={(event) => updateFormField("visibility", event.currentTarget.value as DuckPointVisibility)}
                  >
                    <option value="draft">草稿</option>
                    <option value="published">已发布</option>
                    <option value="hidden">隐藏</option>
                  </select>
                </label>
                <label>
                  类型
                  <select
                    value={form.point_type}
                    onChange={(event) => updateFormField("point_type", event.currentTarget.value)}
                  >
                    {pointTypeOptions.map((option) => (
                      <option key={option.value} value={option.value}>{option.label}</option>
                    ))}
                  </select>
                </label>
                <label>
                  时间
                  <input
                    required
                    type="datetime-local"
                    value={toDateTimeLocal(form.event_time)}
                    onChange={(event) => updateFormField("event_time", fromDateTimeLocal(event.currentTarget.value))}
                  />
                </label>
                <label>
                  纬度
                  <input
                    required
                    type="number"
                    step="0.000001"
                    value={form.latitude}
                    onChange={(event) => updateFormField("latitude", event.currentTarget.value)}
                  />
                </label>
                <label>
                  经度
                  <input
                    required
                    type="number"
                    step="0.000001"
                    value={form.longitude}
                    onChange={(event) => updateFormField("longitude", event.currentTarget.value)}
                  />
                </label>
              </div>

              <label className="duck-admin-wide-label">
                描述
                <textarea
                  required
                  rows={5}
                  value={form.description}
                  onChange={(event) => updateFormField("description", event.currentTarget.value)}
                />
              </label>

              <div className="duck-admin-news-head">
                <h3>新闻内容</h3>
                <button type="button" onClick={addNewsItem}>新增新闻</button>
              </div>
              <div className="duck-admin-news-list">
                {form.news.map((news, index) => (
                  <div className="duck-admin-news-item" key={news.news_id ?? `draft-news-${index}`}>
                    <div className="duck-admin-news-title">
                      <strong>新闻 {index + 1}</strong>
                      <button type="button" onClick={() => removeNewsItem(index)} disabled={form.news.length <= 1}>
                        删除
                      </button>
                    </div>
                    <div className="duck-admin-grid">
                      <label>
                        来源
                        <input
                          required
                          value={news.source_name}
                          onChange={(event) => updateNewsItem(index, { source_name: event.currentTarget.value })}
                        />
                      </label>
                      <label>
                        链接
                        <input
                          required
                          value={news.url}
                          onChange={(event) => updateNewsItem(index, { url: event.currentTarget.value })}
                        />
                      </label>
                      <label>
                        发布时间
                        <input
                          required
                          type="datetime-local"
                          value={toDateTimeLocal(news.published_at)}
                          onChange={(event) => updateNewsItem(index, { published_at: fromDateTimeLocal(event.currentTarget.value) })}
                        />
                      </label>
                    </div>
                    <label className="duck-admin-wide-label">
                      摘要
                      <textarea
                        required
                        rows={3}
                        value={news.summary}
                        onChange={(event) => updateNewsItem(index, { summary: event.currentTarget.value })}
                      />
                    </label>
                  </div>
                ))}
              </div>
            </form>
          </section>
        </section>
      )}
    </main>
  );
}

function emptyForm(): DuckPointForm {
  return {
    point_id: null,
    title: "",
    description: "",
    latitude: String(DEFAULT_CENTER.latitude),
    longitude: String(DEFAULT_CENTER.longitude),
    status: "unverified",
    visibility: "draft",
    event_time: new Date().toISOString(),
    location_text: "",
    point_type: "duck_sighting",
    news: [emptyNews()]
  };
}

function emptyNews(): DuckNewsItem {
  return {
    source_name: "",
    url: "",
    published_at: new Date().toISOString(),
    summary: ""
  };
}

function pointToForm(point: DuckPoint): DuckPointForm {
  return {
    point_id: point.point_id,
    title: point.title,
    description: point.description,
    latitude: String(point.latitude),
    longitude: String(point.longitude),
    status: point.status,
    visibility: point.visibility,
    event_time: point.event_time,
    location_text: point.location_text ?? "",
    point_type: point.point_type,
    news: point.news.length ? point.news : [emptyNews()]
  };
}

function formToPayload(form: DuckPointForm): DuckPointPayload {
  const coordinates = formCoordinates(form);
  if (!coordinates) {
    throw new Error("请输入有效的经纬度。");
  }

  return {
    title: form.title.trim(),
    description: form.description.trim(),
    latitude: coordinates[0],
    longitude: coordinates[1],
    status: form.status,
    visibility: form.visibility,
    event_time: form.event_time,
    location_text: form.location_text.trim() || null,
    point_type: form.point_type,
    news: form.news.map((news) => ({
      news_id: news.news_id,
      source_name: news.source_name.trim(),
      url: news.url.trim(),
      published_at: news.published_at,
      summary: news.summary.trim()
    }))
  };
}

function saveMessageFor(point: DuckPoint) {
  if (point.visibility === "published") {
    return "点位已发布，前台刷新后可见。";
  }
  if (point.visibility === "hidden") {
    return "点位已隐藏，前台不会显示。";
  }
  return "点位已保存为草稿，发布后才会显示在前台。";
}

function toDateTimeLocal(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (item: number) => String(item).padStart(2, "0");
  return [
    date.getFullYear(),
    "-",
    pad(date.getMonth() + 1),
    "-",
    pad(date.getDate()),
    "T",
    pad(date.getHours()),
    ":",
    pad(date.getMinutes())
  ].join("");
}

function fromDateTimeLocal(value: string) {
  if (!value) return new Date().toISOString();
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? new Date().toISOString() : date.toISOString();
}

function formCoordinates(form: DuckPointForm): [number, number] | null {
  const latitude = Number(form.latitude);
  const longitude = Number(form.longitude);
  if (!isValidCoordinate(latitude, longitude)) return null;
  return [latitude, longitude];
}

function isValidCoordinate(latitude: number, longitude: number) {
  return (
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    latitude >= -90 &&
    latitude <= 90 &&
    longitude >= -180 &&
    longitude <= 180
  );
}

function roundCoordinate(value: number) {
  return Math.round(value * 1_000_000) / 1_000_000;
}

function markerColor(point: DuckPoint) {
  if (point.visibility !== "published") return "#9ca3af";
  if (point.status === "verified") return "#f3b64f";
  if (point.point_type === "suspected_area") return "#6da6ff";
  if (point.point_type === "duck_origin") return "#ff7b57";
  if (point.point_type === "recovery_progress") return "#7dd19b";
  return "#e7ede8";
}
