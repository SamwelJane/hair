import { tokenStore } from "../../lib/auth/tokenStore";
import { localeStore } from "../../lib/i18n/localeStore";

export interface GuideMedia {
  url: string;
  public_id?: string;
  alt_text: string;
  caption?: string;
  source_url: string;
  license: string;
  credit?: string;
  duration_seconds?: number;
}

export interface GuideSection {
  title: string;
  body: string;
  points: string[];
  media?: GuideMedia[];
}

export interface GuideTranslation {
  rights_confirmed?: boolean;
  title: string;
  summary: string;
  quick_title: string;
  quick_answer: string;
  read_time: string;
  note?: string | null;
  hero_image: GuideMedia;
  sections: GuideSection[];
  videos: GuideMedia[];
}

export type GuideTranslations = Record<"en" | "fr" | "vi", GuideTranslation>;

export interface GuideRecord {
  id: string;
  slug: string;
  topic: string;
  status: string;
  translations: GuideTranslations | GuideTranslation;
  published_translations?: GuideTranslations | null;
  rejection_note?: string | null;
}

export interface GuideWrite {
  slug: string;
  topic: string;
  translations: GuideTranslations;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const send = () => {
    const headers = new Headers(init.headers);
    headers.set("Accept-Language", localeStore.getLocale());
    headers.set("X-Country-Code", localeStore.getCountryCode());
    const accessToken = tokenStore.getState().accessToken;
    if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
    if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
    return fetch(`${tokenStore.apiBaseUrl}${path}`, { ...init, headers });
  };
  let response = await send();
  if (response.status === 401 && tokenStore.getState().accessToken && await tokenStore.refreshAccessToken()) {
    response = await send();
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status})`);
  return body as T;
}

export const guideApi = {
  publicList: () => request<Array<{ id: string; slug: string; topic: string; translations: GuideTranslation }>>("/guides"),
  publicDetail: (slug: string) => request<{ id: string; slug: string; topic: string; translations: GuideTranslation }>(`/guides/${encodeURIComponent(slug)}`),
  supplierList: () => request<GuideRecord[]>("/supplier/guides"),
  adminList: (status?: string) => request<GuideRecord[]>(`/admin/guides${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  supplierSave: (id: string | undefined, body: GuideWrite) => request<GuideRecord>(id ? `/supplier/guides/${id}` : "/supplier/guides", { method: id ? "PUT" : "POST", body: JSON.stringify(body) }),
  adminSave: (id: string | undefined, body: GuideWrite) => request<GuideRecord>(id ? `/admin/guides/${id}` : "/admin/guides", { method: id ? "PUT" : "POST", body: JSON.stringify(body) }),
  submit: (id: string) => request<GuideRecord>(`/supplier/guides/${id}/submit`, { method: "POST" }),
  publish: (id: string) => request<GuideRecord>(`/admin/guides/${id}/publish`, { method: "POST" }),
  approve: (id: string) => request<GuideRecord>(`/admin/guides/${id}/approve`, { method: "POST" }),
  reject: (id: string, feedback: string) => request<GuideRecord>(`/admin/guides/${id}/reject`, { method: "POST", body: JSON.stringify({ feedback }) }),
  archive: (id: string) => request<GuideRecord>(`/admin/guides/${id}/archive`, { method: "POST" }),
  upload: (admin: boolean, file: File, mediaType: "image" | "video", durationSeconds?: number) => {
    const form = new FormData();
    form.set("file", file);
    form.set("media_type", mediaType);
    if (durationSeconds !== undefined) form.set("duration_seconds", String(durationSeconds));
    return request<{ url: string; public_id: string; media_type: string; duration_seconds?: number }>(`${admin ? "/admin" : "/supplier"}/guides/media`, { method: "POST", body: form });
  },
};
