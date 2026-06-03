import DuckFaqList from "../components/DuckFaqList";
import PublicSiteNav from "../components/PublicSiteNav";
import { faqItems } from "../utils/publicContent";

export default function FaqPage() {
  return (
    <main className="public-page-shell">
      <PublicSiteNav />
      <div className="public-page-body">
        <DuckFaqList items={faqItems} />

        <section className="faq-cta-row">
          <a href="/" className="duck-link-card">
            <strong>回到线索地图</strong>
            <span>先看地图分布和公开线索，再决定是否补充信息。</span>
          </a>
          <a href="/submit" className="duck-link-card">
            <strong>去提交线索</strong>
            <span>如果你有新的目击信息、照片或视频，可以直接从这里进入表单。</span>
          </a>
        </section>
      </div>
    </main>
  );
}
