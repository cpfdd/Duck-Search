import type { FaqItem } from "../utils/publicContent";

type Props = {
  items: FaqItem[];
};

export default function DuckFaqList({ items }: Props) {
  return (
    <section className="faq-page-section">
      <div className="faq-page-copy">
        <p className="duck-kicker">常见问题</p>
        <h1>先理解这张地图，再决定如何参与</h1>
        <p className="faq-page-summary">
          这里集中回答公众最常见的问题，包括地图信息来源、待核验含义、疑似滞留区的解释，以及提交线索时最值得补充的信息。
        </p>
      </div>

      <div className="faq-list">
        {items.map((item) => (
          <article key={item.question} className="faq-card">
            <h2>{item.question}</h2>
            <p>{item.answer}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
