import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getPromos, getStore } from "@/lib/api";
import { storeMeta } from "@/lib/seo";
import { PromoCard } from "@/components/promo-card";

export const revalidate = 600;

/** Страницы магазинов — основной брендовый трафик, генерим их на сборке. */
export async function generateStaticParams() {
  try {
    const { items } = await getPromos();
    return [...new Set(items.map((i) => i.store_slug))].map((slug) => ({ slug }));
  } catch {
    return [];
  }
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  try {
    const store = await getStore(slug);
    return storeMeta(store.name, store.items, slug);
  } catch {
    return { title: "Магазин не найден" };
  }
}

export default async function StorePage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  let store;
  try {
    store = await getStore(slug);
  } catch {
    notFound();
  }
  return (
    <div className="wrap">
      <p className="detail-head">
        <a className="back-link" href="/">← Все промокоды</a>
      </p>
      <h1>
        {store.name}
        {store.domain ? <span className="h1-domain">{store.domain}</span> : null}
      </h1>
      <p className="lead">
        {store.bucket} · {store.cities.length <= 1 ? store.cities[0] : "Вся Россия и ещё " + (store.cities.length - 1) + " гор."}
        {" · "}активных предложений: {store.items.length}
      </p>
      {store.description ? <p className="store-about">{store.description}</p> : null}
      {store.items.length === 0 ? (
        <p className="empty">Сейчас активных предложений нет — загляни позже.</p>
      ) : (
        <div className="grid">
          {store.items.map((i) => (
            <PromoCard key={i.id} item={i} />
          ))}
        </div>
      )}
    </div>
  );
}
