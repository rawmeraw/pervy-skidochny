import { notFound } from "next/navigation";
import { getStore } from "@/lib/api";
import { PromoCard } from "@/components/promo-card";

export const dynamic = "force-dynamic";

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
