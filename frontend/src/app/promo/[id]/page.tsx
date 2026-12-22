import { notFound } from "next/navigation";
import type { Metadata } from "next";
import Link from "next/link";
import { getPromo, getPromos, apiPublic } from "@/lib/api";
import { promoMeta, promoJsonLd } from "@/lib/seo";
import { CopyButton } from "@/components/copy-button";
import { AudChips } from "@/components/promo-card";

// Литерал обязателен: Next разбирает конфигурацию сегмента статически.
export const revalidate = 600;

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  try {
    return promoMeta(await getPromo(id));
  } catch {
    return { title: "Предложение не найдено" };
  }
}

/** Карточки на главной — все 586 ссылаются на /promo/<id>/, генерим их на сборке. */
export async function generateStaticParams() {
  try {
    const { items } = await getPromos();
    return items.map((i) => ({ id: String(i.id) }));
  } catch {
    return [];
  }
}

export default async function PromoPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let p;
  try {
    p = await getPromo(id);
  } catch {
    notFound();
  }
  return (
    <div className="wrap">
      <p className="detail-head">
        <Link className="back-link" href={`/store/${p.store_slug}/`}>← {p.store}</Link>
      </p>
      <h1>
        {p.store}: <span className="hl">{p.discount}</span>
      </h1>
      <p className="lead">{p.title}</p>
      <AudChips item={p} />
      <p className="meta">
        {p.bucket} · {p.cities.join(", ")}
        {p.date_end ? ` · действует до ${p.date_end}` : ""}
      </p>
      {p.code ? (
        <div className="code-row" style={{ maxWidth: 480, marginTop: 18 }}>
          <span className="code-box">{p.code}</span>
          <CopyButton code={p.code} promoId={p.id} />
        </div>
      ) : null}
      <p style={{ marginTop: 18, maxWidth: 480 }}>
        <a className="go-btn" href={`${apiPublic}${p.go_url}`} target="_blank" rel="nofollow sponsored noopener">
          Перейти к магазину
        </a>
      </p>
      {/* Разметка купона: поисковик выдаёт срок действия и выгоду прямо в сниппете. */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(promoJsonLd(p)).replace(/</g, "\\u003c") }}
      />
    </div>
  );
}
