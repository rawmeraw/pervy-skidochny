import type { MetadataRoute } from "next";
import { SITE } from "@/lib/api";

/**
 * robots.txt раздаём с фронтенда: корень домена обслуживает Next, а Django
 * закрыт префиксами /api/v1/, /go/, /admin/ (см. nginx). Правило запрещает
 * индексировать редиректы: /go/ — партнёрский переход, для поисковика это
 * мусорный URL, а «sponsored» в rel у внешних ссылок уже говорит всё нужное.
 */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{ userAgent: "*", allow: "/", disallow: ["/api/", "/go/", "/admin/"] }],
    sitemap: `${SITE}/sitemap.xml`,
    host: SITE,
  };
}
