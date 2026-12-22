import Link from "next/link";
import type { PromoItem } from "@/lib/api";
import { apiPublic } from "@/lib/api";
import { CopyButton } from "@/components/copy-button";

export function daysLeft(end: string): number {
  if (!end) return 999;
  return Math.round((new Date(end + "T23:59:59").getTime() - Date.now()) / 864e5);
}

/**
 * Чипы «многоразовый» и «для всех». Сети не отдают ни того, ни другого
 * полем — бэкенд ставит флаги только при явном тексте акции, поэтому здесь
 * просто печатаем то, что есть, и молчим, когда признака нет.
 */
export function AudChips({ item }: { item: PromoItem }) {
  if (!item.reusable && item.audience !== "all") return null;
  return (
    <div className="aud-row">
      {item.reusable ? (
        <span className="aud-chip">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M17 2l4 4-4 4" />
            <path d="M3 11V9a4 4 0 0 1 4-4h14" />
            <path d="M7 22l-4-4 4-4" />
            <path d="M21 13v2a4 4 0 0 1-4 4H3" />
          </svg>
          Многоразовый
        </span>
      ) : null}
      {item.audience === "all" ? (
        <span className="aud-chip">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
            <circle cx="9" cy="7" r="4" />
            <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
            <path d="M16 3.13a4 4 0 0 1 0 7.75" />
          </svg>
          Для всех
        </span>
      ) : null}
    </div>
  );
}

export function PromoCard({ item }: { item: PromoItem }) {
  const dl = daysLeft(item.date_end);
  const cityLabel =
    item.cities.length <= 1 ? (item.cities[0] ?? "Вся Россия") : `Вся Россия + ещё ${item.cities.length - 1} гор.`;
  return (
    <article className="promo-card">
      <div className="flex items-baseline justify-between gap-2">
        <div className="store-line">
          <Link className="store-name" href={`/store/${item.store_slug}/`}>
            {item.store}
          </Link>
          {/* Домен из сети: «ВкусВилл» — это food.vkusvill.ru, пользователю
              полезно видеть, куда ведёт кнопка. */}
          {item.store_domain ? <span className="store-domain">{item.store_domain}</span> : null}
        </div>
        {item.kind === "promo" ? (
          <span className={`badge${dl <= 14 ? " badge-soon" : ""}`}>
            {item.date_end ? (
              <>
                <svg
                  className="badge-clock"
                  width="11"
                  height="11"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <circle cx="12" cy="12" r="9" />
                  <path d="M12 7v5l3 2" />
                </svg>
                {dl >= 0 ? `${dl} дн.` : "истёк"}
              </>
            ) : (
              "актуален"
            )}
          </span>
        ) : (
          <span className="badge">акция</span>
        )}
      </div>
      <div className="discount">{item.discount}</div>
      <AudChips item={item} />
      <Link className="title" href={`/promo/${item.id}/`}>
        {item.title}
      </Link>
      <p className="meta">
        {item.bucket} · {cityLabel}
      </p>
      {item.code ? (
        <div className="code-row">
          <span className="code-box">{item.code}</span>
          <CopyButton code={item.code} promoId={item.id} />
        </div>
      ) : null}
      <a
        className="go-btn"
        href={`${apiPublic}${item.go_url}`}
        target="_blank"
        rel="nofollow sponsored noopener"
      >
        {item.code ? "Забрать скидку" : "Перейти к акции"}
      </a>
    </article>
  );
}
