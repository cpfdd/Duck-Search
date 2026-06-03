import DuckHeroSummary from "../components/DuckHeroSummary";
import DuckMetricsStrip from "../components/DuckMetricsStrip";
import DuckStoryTimelineSection from "../components/DuckStoryTimelineSection";
import PublicSiteNav from "../components/PublicSiteNav";
import { eventTimeline, heroMetricFacts, heroMetricHighlights, methodCards, searchFocus, searchStatus } from "../utils/publicContent";

export default function StoryPage() {
  return (
    <main className="public-page-shell">
      <PublicSiteNav />
      <div className="public-page-body">
        <DuckHeroSummary />
        <DuckMetricsStrip highlights={heroMetricHighlights} facts={heroMetricFacts} statuses={searchStatus} />
        <DuckStoryTimelineSection items={eventTimeline} statuses={searchStatus} />

        <section className="story-grid">
          <div className="duck-panel duck-focus-panel">
            <div className="duck-panel-head">
              <h2>搜寻重点</h2>
              <span>地图之外，公众最需要理解的搜索逻辑</span>
            </div>
            <p className="duck-panel-copy">
              鸭群更可能在水流变慢、有遮蔽或便于停留取食的位置聚集，例如桥墩背水区、芦苇荡、滩涂和支流回水湾。地图中的线索点与圈层，帮助公众更快理解这些搜索优先区。
            </p>
            <ul className="duck-focus-list">
              {searchFocus.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>

          <div className="duck-panel">
            <div className="duck-panel-head">
              <h2>方法说明</h2>
              <span>这张页面为什么值得相信</span>
            </div>
            <div className="duck-method-card-grid">
              {methodCards.map((item) => (
                <article key={item.title} className="duck-method-card">
                  <h3>{item.title}</h3>
                  <p>{item.detail}</p>
                </article>
              ))}
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
