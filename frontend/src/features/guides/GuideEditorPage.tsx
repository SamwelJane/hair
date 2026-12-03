import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { guideApi, type GuideRecord, type GuideSection, type GuideTranslation, type GuideTranslations, type GuideWrite } from "./api";
import "./guides.css";
import { LocalizedText } from "../../lib/i18n/LocalizedText";
import { useLocale } from "../../lib/i18n/useLocale";

const LOCALES = ["en", "fr", "vi"] as const;
const LOCALE_LABEL: Record<(typeof LOCALES)[number], string> = { en: "English", fr: "Français", vi: "Tiếng Việt" };
const emptyTranslation = (): GuideTranslation => ({
  title: "", summary: "", quick_title: "", quick_answer: "", read_time: "5 min", note: "",
  hero_image: { url: "", alt_text: "", caption: "", source_url: "", license: "", credit: "" },
  sections: [{ title: "", body: "", points: [], media: [] }], videos: [],
});
const emptyTranslations = (): GuideTranslations => ({ en: emptyTranslation(), fr: emptyTranslation(), vi: emptyTranslation() });

export function GuideEditorPage({ admin }: { admin: boolean }) {
  const { t, statusLabel } = useLocale();
  const { guideId } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [slug, setSlug] = useState("");
  const [topic, setTopic] = useState("CHOOSING");
  const [translations, setTranslations] = useState<GuideTranslations>(emptyTranslations);
  const [activeLocale, setActiveLocale] = useState<(typeof LOCALES)[number]>("en");
  const [rightsConfirmed, setRightsConfirmed] = useState(false);
  const [notice, setNotice] = useState("");
  const listQuery = useQuery({ queryKey: [admin ? "admin-guides" : "supplier-guides"], queryFn: () => admin ? guideApi.adminList() : guideApi.supplierList() });
  const existing = useMemo(() => listQuery.data?.find((guide) => guide.id === guideId), [listQuery.data, guideId]);

  useEffect(() => {
    if (!existing) return;
    setSlug(existing.slug);
    setTopic(existing.topic);
    const loaded = existing.translations as GuideTranslations;
    setTranslations({ ...emptyTranslations(), ...loaded });
    setRightsConfirmed(true);
  }, [existing]);

  const saveMutation = useMutation({
    mutationFn: (body: GuideWrite) => admin ? guideApi.adminSave(guideId, body) : guideApi.supplierSave(guideId, body),
    onSuccess: async (saved) => {
      await queryClient.invalidateQueries({ queryKey: [admin ? "admin-guides" : "supplier-guides"] });
      setNotice(t("Draft saved."));
      if (!guideId) navigate(`/${admin ? "admin" : "supplier"}/guides/${saved.id}`, { replace: true });
    },
  });
  const uploadMutation = useMutation({ mutationFn: ({ file, type, duration }: { file: File; type: "image" | "video"; duration?: number }) => guideApi.upload(admin, file, type, duration) });
  const writeBody: GuideWrite = { slug, topic, translations: Object.fromEntries(LOCALES.map((locale) => [locale, { ...translations[locale], rights_confirmed: rightsConfirmed }])) as GuideTranslations };
  const selected = translations[activeLocale];

  function updateLocale(patch: Partial<GuideTranslation>) {
    setTranslations((previous) => ({ ...previous, [activeLocale]: { ...previous[activeLocale], ...patch } }));
  }
  function updateHero(patch: Partial<GuideTranslation["hero_image"]>) {
    setRightsConfirmed(false);
    updateLocale({ hero_image: { ...selected.hero_image, ...patch } });
  }
  function updateSection(index: number, patch: Partial<GuideSection>) {
    const sections = selected.sections.map((section, current) => current === index ? { ...section, ...patch } : section);
    updateLocale({ sections });
  }
  function addSection() { updateLocale({ sections: [...selected.sections, { title: "", body: "", points: [], media: [] }] }); }
  function removeSection(index: number) { updateLocale({ sections: selected.sections.filter((_section, current) => current !== index) }); }

  async function uploadImage(file?: File) {
    if (!file) return;
    try { const result = await uploadMutation.mutateAsync({ file, type: "image" }); updateHero({ url: result.url, public_id: result.public_id }); }
    catch (error) { setNotice(error instanceof Error ? error.message : t("Photo upload failed.")); }
  }
  async function uploadVideo(file?: File) {
    if (!file) return;
    setRightsConfirmed(false);
    try {
      const duration = await readDuration(file);
      const result = await uploadMutation.mutateAsync({ file, type: "video", duration });
      const video = { url: result.url, public_id: result.public_id, alt_text: selected.title || t("Short guide demonstration"), caption: "", source_url: "supplier-provided", license: "Creator confirms rights to publish", credit: "", duration_seconds: duration };
      setTranslations((previous) => Object.fromEntries(LOCALES.map((locale) => [locale, { ...previous[locale], videos: [{ ...video, alt_text: previous[locale].title || t("Short guide demonstration") }] }])) as GuideTranslations);
    } catch (error) { setNotice(error instanceof Error ? error.message : t("Video upload failed.")); }
  }

  async function uploadSectionImage(index: number, file?: File) {
    if (!file) return;
    setRightsConfirmed(false);
    try {
      const result = await uploadMutation.mutateAsync({ file, type: "image" });
      const section = selected.sections[index];
      updateSection(index, { media: [{ url: result.url, public_id: result.public_id, alt_text: section.title, caption: "", source_url: "", license: "", credit: "" }] });
    } catch (error) { setNotice(error instanceof Error ? error.message : t("Photo upload failed.")); }
  }

  function updateSectionPhoto(index: number, patch: Partial<NonNullable<GuideSection["media"]>[number]>) {
    const image = selected.sections[index].media?.[0];
    if (!image) return;
    setRightsConfirmed(false);
    updateSection(index, { media: [{ ...image, ...patch }] });
  }

  async function save(): Promise<GuideRecord | undefined> {
    setNotice("");
    if (!slug.trim() || !topic.trim()) { setNotice(t("Add a URL slug and choose a topic first.")); return; }
    if (!rightsConfirmed) { setNotice(t("Confirm that you have permission to publish the photos and videos.")); return; }
    try { return await saveMutation.mutateAsync(writeBody); }
    catch (error) { setNotice(error instanceof Error ? error.message : t("Could not save guide.")); return undefined; }
  }

  async function publish() {
    const saved = await save();
    const targetId = guideId ?? saved?.id;
    if (!targetId || !saved) return;
    try {
      if (admin) await guideApi.publish(targetId);
      else await guideApi.submit(targetId);
      await queryClient.invalidateQueries({ queryKey: [admin ? "admin-guides" : "supplier-guides"] });
      setNotice(admin ? t("Guide published.") : t("Guide submitted for admin review."));
    } catch (error) { setNotice(error instanceof Error ? error.message : t("Publication action failed.")); }
  }

  if (guideId && listQuery.isLoading) return <div className="page"><p><LocalizedText>{"Loading guide…"}</LocalizedText></p></div>;
  if (guideId && !existing && !listQuery.isLoading) return <div className="page"><h1><LocalizedText>{"Guide not found"}</LocalizedText></h1><Link to={`/${admin ? "admin" : "supplier"}/guides`}>{t("Back to guides")}</Link></div>;

  return (
    <div className="page guide-cms">
      <div className="guide-cms__heading"><div><Link to={`/${admin ? "admin" : "supplier"}/guides`}>← {t("Guides")}</Link><h1>{guideId ? t("Edit guide") : t("Create a guide")}</h1><p>{t("Use the template to create a specific, useful guide in all three languages.")}</p></div><span className="badge">{existing ? statusLabel(existing.status) : t("Draft")}</span></div>
      {existing?.rejection_note && <div className="guide-cms__feedback"><strong>{t("Admin feedback")}</strong><p>{existing.rejection_note}</p></div>}
      <div className="guide-cms__base">
        <label>{t("Guide URL slug")}<input value={slug} onChange={(event) => setSlug(event.target.value.toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-|-$/g, ""))} placeholder={t("e.g. lace-application")} /></label>
        <label>{t("Topic")}<select value={topic} onChange={(event) => setTopic(event.target.value)}><option value="CHOOSING">{t("Choosing")}</option><option value="QUALITY">{t("Quality and fullness")}</option><option value="LENGTH_TEXTURE">{t("Length and texture")}</option><option value="FIT">{t("Lace and fit")}</option><option value="CARE">{t("Care and wear")}</option><option value="OTHER">{t("Other")}</option></select></label>
      </div>
      <div className="guide-cms__locale-tabs" role="tablist" aria-label={t("Guide language")}>
        {LOCALES.map((locale) => <button key={locale} type="button" aria-selected={activeLocale === locale} className={activeLocale === locale ? "is-active" : ""} onClick={() => setActiveLocale(locale)}>{LOCALE_LABEL[locale]}</button>)}
      </div>
      <div className="guide-cms__form">
        <label>{t("Title")}<input value={selected.title} onChange={(event) => updateLocale({ title: event.target.value })} /></label>
        <label>{t("Short summary")}<textarea rows={2} value={selected.summary} onChange={(event) => updateLocale({ summary: event.target.value })} /></label>
        <div className="guide-cms__two-columns"><label>{t("Quick answer heading")}<input value={selected.quick_title} onChange={(event) => updateLocale({ quick_title: event.target.value })} /></label><label>{t("Reading time")}<input value={selected.read_time} onChange={(event) => updateLocale({ read_time: event.target.value })} /></label></div>
        <label>{t("Quick answer")}<textarea rows={3} value={selected.quick_answer} onChange={(event) => updateLocale({ quick_answer: event.target.value })} /></label>
        <fieldset><legend>{t("Real hero photo")}</legend>
          {selected.hero_image.url && <img className="guide-cms__preview" src={selected.hero_image.url} alt={selected.hero_image.alt_text || t("Photo preview")} />}
          <label>{t("Upload a photo")}<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => void uploadImage(event.target.files?.[0])} /></label>
          <label>{t("Photo URL")}<input value={selected.hero_image.url} onChange={(event) => updateHero({ url: event.target.value })} /></label>
          <label>{t("Descriptive alt text")}<input value={selected.hero_image.alt_text} onChange={(event) => updateHero({ alt_text: event.target.value })} /></label>
          <div className="guide-cms__two-columns"><label>{t("Source URL")}<input value={selected.hero_image.source_url} onChange={(event) => updateHero({ source_url: event.target.value })} placeholder={t("Photo source or product listing")} /></label><label><LocalizedText>{"License / permission"}</LocalizedText><input value={selected.hero_image.license} onChange={(event) => updateHero({ license: event.target.value })} placeholder={t("Usage license or supplier permission")} /></label></div>
          <label>{t("Caption")}<input value={selected.hero_image.caption ?? ""} onChange={(event) => updateHero({ caption: event.target.value })} /></label>
        </fieldset>
        <fieldset><legend>{t("Instructional sections")}</legend>
          {selected.sections.map((section, index) => <div className="guide-cms__section" key={index}>
            <div className="guide-cms__section-heading"><strong><LocalizedText>{"Section"}</LocalizedText> {index + 1}</strong>{selected.sections.length > 1 && <button type="button" onClick={() => removeSection(index)}><LocalizedText>{"Remove"}</LocalizedText></button>}</div>
            <label>{t("Heading")}<input value={section.title} onChange={(event) => updateSection(index, { title: event.target.value })} /></label>
            <label>{t("Explain the step")}<textarea rows={4} value={section.body} onChange={(event) => updateSection(index, { body: event.target.value })} /></label>
            <label>{t("Key takeaways (one per line)")}<textarea rows={3} value={(section.points ?? []).join("\n")} onChange={(event) => updateSection(index, { points: event.target.value.split("\n").filter(Boolean) })} /></label>
            <label>{t("Optional step photo")}<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => void uploadSectionImage(index, event.target.files?.[0])} /></label>
            {section.media?.[0] && <div className="guide-cms__media-fields"><img className="guide-cms__preview" src={section.media[0].url} alt={section.media[0].alt_text || t("Step photo")} /><label>{t("Alt text")}<input value={section.media[0].alt_text} onChange={(event) => updateSectionPhoto(index, { alt_text: event.target.value })} /></label><label>{t("Photo source URL")}<input value={section.media[0].source_url} onChange={(event) => updateSectionPhoto(index, { source_url: event.target.value })} /></label><label><LocalizedText>{"License / permission"}</LocalizedText><input value={section.media[0].license} onChange={(event) => updateSectionPhoto(index, { license: event.target.value })} /></label></div>}
          </div>)}
          <button type="button" className="button-link button-link--outline" onClick={addSection}>{t("Add section")}</button>
        </fieldset>
        <fieldset><legend>{t("Short video demonstration (optional, max 90 seconds)")}</legend>
          <label>{t("Upload MP4 or WebM")}<input type="file" accept="video/mp4,video/webm" onChange={(event) => void uploadVideo(event.target.files?.[0])} /></label>
          {selected.videos[0] && <p>{t("Video uploaded ({seconds} seconds). It is attached to all three language versions.", { seconds: selected.videos[0].duration_seconds ?? "?" })}</p>}
          <label>{t("Video caption")}<input value={selected.videos[0]?.caption ?? ""} onChange={(event) => updateLocale({ videos: selected.videos.length ? [{ ...selected.videos[0], caption: event.target.value }] : [] })} /></label>
        </fieldset>
        <label className="guide-cms__rights"><input type="checkbox" checked={rightsConfirmed} onChange={(event) => setRightsConfirmed(event.target.checked)} /> {t("I have permission to publish the photos and video in this guide and have recorded the source and license.")}</label>
        {notice && <p className="guide-cms__notice" role="status">{notice}</p>}
        {saveMutation.error && <p className="form-error">{saveMutation.error.message}</p>}
        <div className="guide-cms__actions"><button type="button" className="button-link button-link--outline" onClick={() => void save()} disabled={saveMutation.isPending || uploadMutation.isPending}>{saveMutation.isPending ? t("Saving…") : t("Save draft")}</button><button type="button" className="button-link" onClick={() => void publish()} disabled={saveMutation.isPending || uploadMutation.isPending}>{admin ? t("Publish guide") : existing?.published_translations ? t("Submit revision for approval") : t("Submit for admin approval")}</button></div>
        {!rightsConfirmed && <small>{t("Publication requires rights confirmation, all translations, a real photo, and complete instructional sections.")}</small>}
      </div>
    </div>
  );
}


async function readDuration(file: File): Promise<number> {
  const source = URL.createObjectURL(file);
  try {
    return await new Promise((resolve, reject) => {
      const video = document.createElement("video");
      video.preload = "metadata";
      video.onloadedmetadata = () => { URL.revokeObjectURL(source); resolve(Math.ceil(video.duration)); };
      video.onerror = () => { URL.revokeObjectURL(source); reject(new Error("Could not read video duration.")); };
      video.src = source;
    });
  } catch (error) { URL.revokeObjectURL(source); throw error; }
}

export type { GuideRecord };
