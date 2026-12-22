import Link from "next/link";
import type { PromoItem } from "@/lib/api";
import { apiPublic } from "@/lib/api";
import { CopyButton } from "@/components/copy-button";

export function daysLeft(end: string): number {
  if (!end) return 999;
  return Math.round((new Date(end + "T23:59:59").getTime() - Date.now()) / 864e5);
}

export function PromoCard({ item }: { item: PromoItem }) {
  const dl = daysLeft(item.date_end);
  const cityLabel =
    item.cities.length <= 1 ? (item.cities[0] ?? "Вся Россия") : `Вся Россия + ещё ${item.cities.length - 1} гор.`;
  return (
    <article className="promo-card">
      <div className="flex items-baseline justify-between gap-2">
        <Link className="store-name" href={`/store/${item.store_slug}/`}>
          {item.store}
        </Link>
        {item.kind === "promo" ? (
          <span className={`badge${dl <= 14 ? " badge-soon" : ""}`}>
            {item.date_end ? `до ${item.date_end}` : "актуален"}
            {dl >= 0 && dl <= 14 ? ` · ${dl} дн.` : ""}
          </span>
        ) : (
          <span className="badge">акция</span>
        )}
      </div>
      <div className="discount">{item.discount}</div>
      <p className="title">{item.title}</p>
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
