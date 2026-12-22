import type { Metadata } from "next";
import { SITE, type PromoItem } from "./api";

/** «декабрь 2026» с большой буквы — так ищут («промокоды магнит декабрь 2026»). */
export function monthYear(d = new Date()): string {
  const s = d.toLocaleDateString("ru-RU", { month: "long", year: "numeric" }).replace(" г.", "");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function cut(s: string, n: number): string {
  return s.length <= n ? s : `${s.slice(0, n - 1).trimEnd()}…`;
}

/**
 * Мета-теги страниц. Раньше и у магазина, и у купона был один title на всех
 * (наследие layout) — поисковик склеивал 197 страниц магазинов в дубли.
 */
export function storeMeta(name: string, items: PromoItem[], slug: string): Metadata {
  const codes = items.filter((i) => i.code).length;
  const best = items.reduce<PromoItem | null>(
    (acc, i) => (!acc || i.discount_value > acc.discount_value ? i : acc), null);
  const when = monthYear();
  const actions = items.length - codes;
  // «0 акций» в title выглядит как пустая страница — хвост только когда есть и то и то.
  const summary = !codes ? `${actions} акций` : actions ? `${codes} кодов и ${actions} акций` : `${codes} промокодов`;
  return {
    title: cut(`Промокоды ${name} ${when}: ${summary}`, 92),
    description: cut(
      `${name}: актуальные промокоды и скидки на ${when.toLowerCase()}. ` +
      (codes ? `${codes} проверенных кода, ` : "") +
      (best ? `выгода до ${best.discount}. ` : "") +
      `Срок действия каждой акции следится автоматически — просроченные коды снимаются с витрины.`,
      200,
    ),
    alternates: { canonical: `${SITE}/store/${slug}/` },
    openGraph: { title: `Промокоды ${name} — ${items.length} активных предложений`, type: "website", locale: "ru_RU", url: `${SITE}/store/${slug}/` },
  };
}

export function promoMeta(p: PromoItem): Metadata {  const canonical = `${SITE}/promo/${p.id}/`;
  const head = p.code ? `Промокод ${p.code} — ${p.store}` : `${p.store}: ${p.discount}`;
  return {
    title: cut(`${head}: ${p.title}`, 96),
    description: cut(
      `${p.store}: ${p.title} (${p.discount}). ` +
      (p.code ? `Промокод ${p.code}. ` : "") +
      (p.date_end ? `Действует до ${p.date_end}. ` : "") +
      `${p.bucket}, ${p.cities.join(", ")}.`,
      200,
    ),
    alternates: { canonical },
    openGraph: { title: cut(`${p.store} — ${p.discount}`, 90), description: cut(p.title, 160), type: "website", locale: "ru_RU", url: canonical },
  };
}

/**
 * Разметка купона. `itemOfferUrl` ведёт на нашу страницу, а не на магазин:
 * агрегаторы вставляют туда партнёрскую ссылку и получают бан за перенаправление
 * индексатора, нам это не нужно — переход и так считается через /go/.
 */
export function promoJsonLd(p: PromoItem) {
  return {
    "@context": "https://schema.org",
    "@type": "Offer",
    name: p.title,
    url: `${SITE}/promo/${p.id}/`,
    code: p.code || undefined,
    category: p.bucket,
    priceCurrency: "RUB",
    availability: "https://schema.org/InStock",
    validThrough: p.date_end || undefined,
    seller: { "@type": "Organization", name: p.store, url: p.store_website || undefined },
  };
}
