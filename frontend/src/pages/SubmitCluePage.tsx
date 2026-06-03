import { useState } from "react";
import type { FormEvent } from "react";

import PublicSiteNav from "../components/PublicSiteNav";
import { fetchJson } from "../utils/api";

type PublicClueSubmissionResponse = {
  raw_id: string;
  status: "stored";
  message: string;
  created_at: string;
};

export default function SubmitCluePage() {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [locationText, setLocationText] = useState("");
  const [foundAt, setFoundAt] = useState("");
  const [imageUrl, setImageUrl] = useState("");
  const [contact, setContact] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PublicClueSubmissionResponse | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setResult(null);

    try {
      const payload = await fetchJson<PublicClueSubmissionResponse>("/v1/sources/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: title.trim() || null,
          description,
          location_text: locationText,
          found_at: new Date(foundAt).toISOString(),
          image_url: imageUrl.trim() || null,
          contact: contact.trim() || null
        })
      });
      setResult(payload);
      setTitle("");
      setDescription("");
      setLocationText("");
      setFoundAt("");
      setImageUrl("");
      setContact("");
    } catch (submissionError: unknown) {
      setError(submissionError instanceof Error ? submissionError.message : "提交失败");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="public-page-shell">
      <PublicSiteNav />
      <div className="public-page-body">
        <section className="submit-card">
          <p className="duck-kicker">公众线索入口</p>
          <h1>提交鸭群线索</h1>
          <p className="submit-summary">
            如果你在沿江、河汊、芦苇荡、回水湾或岸边低洼水域发现疑似麻鸭，请把时间、地点和描述告诉我们。
          </p>
          <form className="submit-form" onSubmit={handleSubmit}>
            <label>
              线索标题
              <input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="例如：江边发现一群浅色麻鸭" />
            </label>
            <label>
              发现地点
              <input
                required
                value={locationText}
                onChange={(event) => setLocationText(event.target.value)}
                placeholder="例如：武汉长江新区幸福湾朱家河水域"
              />
            </label>
            <label>
              发现时间
              <input required type="datetime-local" value={foundAt} onChange={(event) => setFoundAt(event.target.value)} />
            </label>
            <label>
              线索描述
              <textarea
                required
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={6}
                placeholder="请描述数量、位置、水域环境、是否成群、是否拍到照片等信息"
              />
            </label>
            <label>
              图片链接
              <input value={imageUrl} onChange={(event) => setImageUrl(event.target.value)} placeholder="https://..." />
            </label>
            <label>
              联系方式
              <input value={contact} onChange={(event) => setContact(event.target.value)} placeholder="手机、微信或其他方便回访的方式" />
            </label>
            <div className="submit-actions">
              <button type="submit" disabled={busy}>
                {busy ? "提交中" : "提交线索"}
              </button>
              <a href="/">返回地图</a>
              <a href="/faq">查看常见问题</a>
            </div>
          </form>
          {error ? <p className="duck-error">{error}</p> : null}
          {result ? (
            <div className="submit-result">
              <strong>{result.message}</strong>
              <p>线索编号：{result.raw_id}</p>
              <small>提交时间：{new Date(result.created_at).toLocaleString("zh-CN")}</small>
            </div>
          ) : null}
        </section>
      </div>
    </main>
  );
}
