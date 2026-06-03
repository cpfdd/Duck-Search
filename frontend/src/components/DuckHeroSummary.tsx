type Props = {
  timelineHref?: string;
  faqHref?: string;
};

export default function DuckHeroSummary({ timelineHref = "/story", faqHref = "/faq" }: Props) {
  return (
    <section className="duck-hero duck-hero-compact">
      <div className="duck-hero-copy duck-hero-main">
        <p className="duck-kicker">背景导语</p>
        <h1>先看地图，再补充背景信息</h1>
        <p className="duck-summary">
          这里集中放背景说明和导流入口。你可以先通过地图理解空间分布，再回到这里补看事件经过、判断依据和常见问题。
        </p>
        <div className="duck-status-strip">
          <span>地图优先查看</span>
          <span>线索征集中</span>
          <span>完整说明已分页面</span>
        </div>
        <div className="duck-actions">
          <a href={timelineHref}>查看事件经过</a>
          <a href={faqHref}>查看常见问题</a>
          <a href="/submit">提交线索</a>
          <a href="#duck-map">回到地图</a>
        </div>
      </div>
    </section>
  );
}
