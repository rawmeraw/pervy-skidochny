import { notFound } from "next/navigation";
import Link from "next/link";
import { getPromo, apiPublic } from "@/lib/api";
import { CopyButton } from "@/components/copy-button";
import { AudChips } from "@/components/promo-card";

export const dynamic = "force-dynamic";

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
    </div>
  );
}
