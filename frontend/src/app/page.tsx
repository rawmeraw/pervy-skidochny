import { getMeta, getPromos, apiPublic, SITE } from "@/lib/api";
import { HomeClient } from "@/components/home-client";
import { CopyButton } from "@/components/copy-button";
import Link from "next/link";

// Данные обновляет импорт раз в сутки — ISR вместо force-dynamic, иначе каждый
// хит бота рендерил 586 карточек заново и кэш не работал.
export const revalidate = 600;

export default async function HomePage() {
  const [promos, meta] = await Promise.all([getPromos(), getMeta()]);
  const f = meta.featured;
  const siteLd = {
    "@context": "https://schema.org",
    "@graph": [
      { "@type": "WebSite", name: "Первый Скидочный", url: `${SITE}/`, inLanguage: "ru" },
      { "@type": "Organization", name: "Первый Скидочный", url: `${SITE}/` },
    ],
  };
  return (
    <div className="wrap">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(siteLd).replace(/</g, "\\u003c") }}
      />
      <div className="hero">
        <div>
          <h1>
            Первый <span className="hl">скидочный</span> — халява дня
          </h1>
          <p className="lead">
            Промокоды супермаркетов, доставки, маркетплейсов и сервисов в одном месте.
            Сейчас актуально: <b>{meta.count}</b> предложений, из них с кодом — <b>{meta.with_code}</b>,
            магазинов — <b>{meta.stores}</b>. Проверено по сроку действия.
          </p>
        </div>
        {f ? (
          <aside className="featured" aria-label="Халява дня">
            <span className="tag">Халява дня</span>
            <div className="disc-big">{f.discount}</div>
            <div className="f-store">
              <Link href={`/store/${f.store_slug}/`}>{f.store}</Link>
            </div>
            <p className="f-title">{f.title}</p>
            {f.code ? (
              <div className="code-row">
                <span className="code-box">{f.code}</span>
                <CopyButton code={f.code} promoId={f.id} />
              </div>
            ) : null}
            <a className="go-btn" href={`${apiPublic}${f.go_url}`} target="_blank" rel="nofollow sponsored noopener">
              Забрать скидку
            </a>
          </aside>
        ) : null}
      </div>
      <HomeClient items={promos.items} meta={meta} />
    </div>
  );
}
