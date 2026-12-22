import type { NextConfig } from "next";

/**
 * Все внутренние ссылки в разметке — со слэшем (/store/xxx/). Без этой опции
 * Next считает канонической форму без слэша и отвечает 308 на каждый Link:
 * prefetch каждой карточки стоил двух запросов вместо одного.
 */
const nextConfig: NextConfig = {
  trailingSlash: true,
  // Классическая ISR-модель (fetch next.revalidate + route revalidate), как на
  // gdecourse: Cache Components для SEO-агрегатора здесь не нужны.
  cacheComponents: false,
};

export default nextConfig;
