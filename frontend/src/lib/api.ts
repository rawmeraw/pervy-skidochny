export interface PromoItem {
  id: number;
  kind: "promo" | "offer";
  store: string;
  store_slug: string;
  /** Домен сети: показываем мелким шрифтом рядом с русским названием бренда. */
  store_domain?: string;
  store_website: string;
  title: string;
  code: string;
  discount: string;
  discount_value: number;
  discount_type: string;
  date_end: string;
  url: string;
  go_url: string;
  category: string;
  bucket: string;
  cities: string[];
  source: string;
  audience: "" | "new" | "all";
  reusable: boolean;
  hint: string;
  used_7d: number | null;
  clicks: number;
  copies: number;
  updated_at: string;
}

export interface Meta {
  count: number;
  with_code: number;
  for_all: number;
  reusable: number;
  stores: number;
  buckets: { name: string; count: number }[];
  cities: string[];
  featured: PromoItem | null;
  generated: string;
}

const API = process.env.API_URL || "http://127.0.0.1:8766";
/** Публичный адрес витрины — нужен для canonical и sitemap. */
export const SITE = process.env.NEXT_PUBLIC_SITE_URL || "https://discountfirst.ru";
/**
 * Данные обновляет cron импорта раз в сутки, поэтому страницы отдаём с ISR-кешем
 * вместо force-dynamic: раньше каждый хит бота рендерил 586 карточек заново.
 */
export const REVALIDATE = 600;

async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${API}${path}`, { next: { revalidate: REVALIDATE } });
  if (!res.ok) throw new Error(`API ${res.status} ${path}`);
  return res.json() as Promise<T>;
}

export const getPromos = () => getJSON<{ count: number; items: PromoItem[] }>("/api/v1/promos/");
export const getMeta = () => getJSON<Meta>("/api/v1/meta/");
export const getPromo = (id: string) => getJSON<PromoItem>(`/api/v1/promos/${id}/`);
export const getStore = (slug: string) =>
  getJSON<{
    name: string; domain: string; slug: string; category: string; bucket: string;
    cities: string[]; website: string; description: string; items: PromoItem[];
  }>(`/api/v1/stores/${slug}/`);

export const apiPublic = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8766";
