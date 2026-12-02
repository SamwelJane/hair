export const GUIDE_TOPICS = [
  { slug: "choose", key: "choose", illustration: "choose" },
  { slug: "quality-fullness", key: "quality", illustration: "quality" },
  { slug: "length-texture", key: "length", illustration: "length" },
  { slug: "lace-and-fit", key: "fit", illustration: "fit" },
  { slug: "care-and-wear", key: "care", illustration: "care" },
] as const;

export type GuideTopicKey = (typeof GUIDE_TOPICS)[number]["key"];
export type GuideIllustrationType = (typeof GUIDE_TOPICS)[number]["illustration"];

export function getGuideTopic(slug: string | undefined) {
  return GUIDE_TOPICS.find((topic) => topic.slug === slug);
}
