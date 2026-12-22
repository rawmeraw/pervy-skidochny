import type { MetadataRoute } from "next";
import { getPromos, SITE } from "@/lib/api";

export const revalidate = 600;

/**
 * Карта сайта строится по реальному списку API: в неё попадают только те
 * страницы, которые сейчас открыты (протухшие коды снимаются с витрины
 * импортом, и вместе с ними уходят из sitemap). lastmod берём из updated_at
 * карточки, а не из «сегодня», иначе карта врёт о свежести.
 */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const { items } = await getPromos();
  const stores = new Map<string, string>();
  const promos: MetadataRoute.Sitemap = [];
  for (const i of items) {
    const best = stores.get(i.store_slug);
    if (!best || i.updated_at > best) stores.set(i.store_slug, i.updated_at);
    promos.push({
      url: `${SITE}/promo/${i.id}/`,
      lastModified: new Date(i.updated_at),
      changeFrequency: "weekly",
      priority: 0.4,
    });
  }
  return [
    {
      url: `${SITE}/`,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 1,
    },
    ...[...stores.entries()].map(([slug, lastModified]) => ({
      url: `${SITE}/store/${slug}/`,
      lastModified: new Date(lastModified),
      changeFrequency: "daily" as const,
      priority: 0.8,
    })),
    ...promos,
  ];
}
