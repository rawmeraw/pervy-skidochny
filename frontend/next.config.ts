import type { NextConfig } from "next";

/**
 * Все внутренние ссылки в разметке — со слэшем (/store/xxx/). Без этой опции
 * Next считает канонической форму без слэша и отвечает 308 на каждый Link:
 * prefetch каждой карточки стоил двух запросов вместо одного.
 */
const nextConfig: NextConfig = {
  trailingSlash: true,
};

export default nextConfig;
