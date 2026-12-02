import { Link, useParams } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { useLocale } from "../../lib/i18n/useLocale";
import { guideApi, type GuideTranslation } from "./api";
import { getGuideTopic, GUIDE_TOPICS } from "./guideTopics";
import "./guides.css";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function GuideTopicPage() {
  const { slug } = useParams();
  const topic = getGuideTopic(slug);
  const { dict, locale } = useLocale();
  const guide = dict.guides;
  const query = useQuery({ queryKey: ["public-guide", slug, locale], queryFn: () => guideApi.publicDetail(slug!), enabled: !!slug });
  const legacy = topic ? guide.topics[topic.key] : undefined;
  if (query.isLoading) return <div className="page guides-page"><p><LocalizedText>{"Loading guide…"}</LocalizedText></p></div>;
  if (query.isError && !legacy) return <div className="page guides-page"><h1>{guide.detailsHeading}</h1><p>{guide.allGuides}</p></div>;
  const copy: GuideTranslation | typeof legacy = query.data?.translations ?? legacy;
  if (!copy) return <div className="page guides-page"><h1><LocalizedText>{"Guide not found"}</LocalizedText></h1><Link to="/guides">{guide.allGuides}</Link></div>;

  const index = topic ? GUIDE_TOPICS.findIndex((item) => item.slug === topic.slug) : -1;
  const previous = index > 0 ? GUIDE_TOPICS[index - 1] : undefined;
  const next = index >= 0 ? GUIDE_TOPICS[index + 1] : undefined;
  const cms = "hero_image" in copy;
  const hero = cms ? copy.hero_image : undefined;

  return (
    <div className="page guides-page guide-article">
      <nav className="guide-breadcrumb" aria-label={guide.breadcrumbLabel}>
        <Link to="/guides">{guide.allGuides}</Link><span aria-hidden="true">/</span><span aria-current="page">{copy.title}</span>
      </nav>
      <header className="guide-article__header">
        <span className="guide-eyebrow">{guide.topicEyebrow}</span><h1>{copy.title}</h1><p>{copy.summary}</p>
        <span className="guide-read-time">{"read_time" in copy ? copy.read_time : copy.readTime}</span>
      </header>
      <section className="guide-quick-answer" aria-labelledby="guide-quick-answer-title">
        <div className="guide-quick-answer__copy">
          <span className="guide-eyebrow">{guide.quickAnswerLabel}</span>
          <h2 id="guide-quick-answer-title">{"quick_title" in copy ? copy.quick_title : copy.quickTitle}</h2>
          <p>{"quick_answer" in copy ? copy.quick_answer : copy.quickAnswer}</p>
        </div>
        <div className="guide-quick-answer__art">
          <img className="guide-photo guide-photo--article" src={hero?.url ?? photoFor(slug)} alt={hero?.alt_text ?? copy.title} />
          {(hero?.caption || hero?.credit) && <p className="guide-photo-caption">{hero.caption}{hero.credit && <> <span><LocalizedText>{"Photo credit:"}</LocalizedText> {hero.credit}</span></>}</p>}
        </div>
      </section>
      <section className="guide-article__body" aria-labelledby="guide-details-heading">
        <div className="guide-article__section-heading"><span className="guide-eyebrow">{guide.learnMoreLabel}</span><h2 id="guide-details-heading">{guide.detailsHeading}</h2></div>
        <div className="guide-detail-list">
          {copy.sections.map((section, sectionIndex) => (
            <article className="guide-detail" key={section.title}>
              <span className="guide-detail__number">{String(sectionIndex + 1).padStart(2, "0")}</span>
              <div>
                <h3>{section.title}</h3><p>{section.body}</p>
                {section.points?.length > 0 && <ul>{section.points.map((point) => <li key={point}>{point}</li>)}</ul>}
                {"media" in section && section.media?.map((media) => <figure className="guide-inline-media" key={media.url}><img src={media.url} alt={media.alt_text} loading="lazy" />{(media.caption || media.credit) && <figcaption>{media.caption}{media.credit && <> <span><LocalizedText>{"Photo credit:"}</LocalizedText> {media.credit}</span></>}</figcaption>}</figure>)}
              </div>
            </article>
          ))}
        </div>
      </section>
      {copy.note && <aside className="guide-note"><span aria-hidden="true">✦</span><p>{copy.note}</p></aside>}
      {"videos" in copy && copy.videos.length > 0 && <section className="guide-video-list" aria-label="Video demonstrations">{copy.videos.map((video) => <figure key={video.url}><video controls preload="metadata" poster={hero?.url}><source src={video.url} />Your browser does not support embedded video.</video>{(video.caption || video.credit) && <figcaption>{video.caption}{video.credit && <> <span>Video credit: {video.credit}</span></>}</figcaption>}</figure>)}</section>}
      <nav className="guide-pagination" aria-label={guide.topicNavigationLabel}>
        {previous ? <Link className="guide-pagination__item guide-pagination__item--previous" to={`/guides/${previous.slug}`}><span>{guide.previousLabel}</span><strong>{guide.topics[previous.key].title}</strong></Link> : <span />}
        {next ? <Link className="guide-pagination__item guide-pagination__item--next" to={`/guides/${next.slug}`}><span>{guide.nextLabel}</span><strong>{guide.topics[next.key].title}</strong></Link> : <Link className="guide-pagination__item guide-pagination__item--next" to="/products"><span>{guide.finishLabel}</span><strong>{guide.browseProducts}</strong></Link>}
      </nav>
    </div>
  );
}

function photoFor(slug?: string): string {
  const ids: Record<string, string> = { choose: "photo-1664293282001-0363011a3cc9", "quality-fullness": "photo-1515232009885-bffa6149eb02", "length-texture": "photo-1634746715098-6cafbc6a7a00", "lace-and-fit": "photo-1515232009885-bffa6149eb02", "care-and-wear": "photo-1680670500665-22e480bcb0fa" };
  return `https://images.unsplash.com/${ids[slug ?? ""] ?? ids.choose}?auto=format&fit=crop&w=1200&q=85`;
}
