import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { useLocale } from "../../lib/i18n/useLocale";
import { useProducts } from "../catalog/hooks";
import { guideApi } from "./api";
import { GUIDE_TOPICS } from "./guideTopics";
import "./guides.css";

export function GuidesPage() {
  const { dict, locale } = useLocale();
  const copy = dict.guides;
  const guideQuery = useQuery({ queryKey: ["public-guides", locale], queryFn: guideApi.publicList });
  const { data } = useProducts({ page: 1 }, { retry: false });
  const picturedProducts = data?.items.filter((product) => product.image_url).slice(0, 3) ?? [];

  return (
    <div className="page guides-page">
      <header className="guide-hub-hero">
        <div className="guide-hub-hero__copy">
          <span className="guide-eyebrow">{copy.eyebrow}</span>
          <h1>{copy.title}</h1>
          <p>{copy.intro}</p>
          <Link className="button-link" to={`/guides/${GUIDE_TOPICS[0].slug}`}>
            {copy.startAction} <span aria-hidden="true">→</span>
          </Link>
        </div>
        <div className="guide-hub-hero__art">
          <img className="guide-photo guide-photo--hub" src={guideQuery.data?.find((item) => item.slug === "choose")?.translations.hero_image.url ?? guidePhoto("choose")} alt={guideQuery.data?.find((item) => item.slug === "choose")?.translations.hero_image.alt_text ?? copy.topics.choose.title} />
          <span className="guide-hub-hero__note">{copy.heroNote}</span>
        </div>
      </header>

      <section className="guide-hub-section" aria-labelledby="guide-topics-heading">
        <div className="guide-section-heading">
          <div>
            <span className="guide-eyebrow">{copy.topicsEyebrow}</span>
            <h2 id="guide-topics-heading">{copy.topicsHeading}</h2>
          </div>
          <p>{copy.topicsHint}</p>
        </div>
        <div className="guide-topic-grid">
          {GUIDE_TOPICS.map((topic, index) => {
            const item = copy.topics[topic.key];
            return (
              <Link className="guide-topic-card" to={`/guides/${topic.slug}`} key={topic.slug}>
                <div className="guide-topic-card__art">
                  <img className="guide-photo" src={guideQuery.data?.find((item) => item.slug === topic.slug)?.translations.hero_image.url ?? guidePhoto(topic.slug)} alt={guideQuery.data?.find((item) => item.slug === topic.slug)?.translations.hero_image.alt_text ?? item.title} loading="lazy" />
                  <span className="guide-topic-card__number">0{index + 1}</span>
                </div>
                <div className="guide-topic-card__content">
                  <span className="guide-topic-card__meta">{guideQuery.data?.find((entry) => entry.slug === topic.slug)?.translations.read_time ?? item.readTime}</span>
                  <h3>{guideQuery.data?.find((entry) => entry.slug === topic.slug)?.translations.title ?? item.title}</h3>
                  <p>{guideQuery.data?.find((entry) => entry.slug === topic.slug)?.translations.summary ?? item.summary}</p>
                  <span className="guide-topic-card__link">{copy.openGuide} <span aria-hidden="true">→</span></span>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {picturedProducts.length > 0 && (
        <section className="guide-products" aria-labelledby="guide-products-heading">
          <div className="guide-section-heading guide-section-heading--compact">
            <div>
              <span className="guide-eyebrow">{copy.seeItInStore}</span>
              <h2 id="guide-products-heading">{copy.productsHeading}</h2>
            </div>
            <Link to="/products">{copy.browseProducts} <span aria-hidden="true">→</span></Link>
          </div>
          <div className="guide-product-grid">
            {picturedProducts.map((product) => (
              <Link className="guide-product-card" to={`/products/${product.slug}`} key={product.id}>
                <img src={product.image_url!} alt={product.name} loading="lazy" />
                <span>{product.name}</span>
                <span aria-hidden="true">↗</span>
              </Link>
            ))}
          </div>
        </section>
      )}

      <aside className="guide-hub-footer">
        <div>
          <span className="guide-eyebrow">{copy.checklistEyebrow}</span>
          <h2>{copy.checklistTitle}</h2>
          <p>{copy.checklistCopy}</p>
        </div>
        <Link className="button-link button-link--outline" to="/products">{copy.browseProducts}</Link>
      </aside>
    </div>
  );
}

function guidePhoto(slug: string): string {
  const photos: Record<string, string> = {
    choose: "photo-1664293282001-0363011a3cc9",
    "quality-fullness": "photo-1515232009885-bffa6149eb02",
    "length-texture": "photo-1634746715098-6cafbc6a7a00",
    "lace-and-fit": "photo-1515232009885-bffa6149eb02",
    "care-and-wear": "photo-1680670500665-22e480bcb0fa",
  };
  return `https://images.unsplash.com/${photos[slug] ?? photos.choose}?auto=format&fit=crop&w=1000&q=85`;
}
