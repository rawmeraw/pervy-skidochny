"use client";

import { useMemo, useState } from "react";
import type { Meta, PromoItem } from "@/lib/api";
import { PromoCard } from "@/components/promo-card";

export function HomeClient({ items, meta }: { items: PromoItem[]; meta: Meta }) {
  const [q, setQ] = useState("");
  const [bucket, setBucket] = useState("all");
  const [city, setCity] = useState("");
  const [onlyCode, setOnlyCode] = useState(false);
  const [sort, setSort] = useState("pop");

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    let a = items.filter(
      (i) =>
        (bucket === "all" || i.bucket === bucket) &&
        (!city || i.cities.includes(city)) &&
        (!onlyCode || i.kind === "promo") &&
        (!needle || `${i.store} ${i.title} ${i.code} ${i.bucket}`.toLowerCase().includes(needle)),
    );
    a = [...a];
    if (sort === "discount") a.sort((x, y) => y.discount_value - x.discount_value);
    else if (sort === "expiring")
      a.sort((x, y) => (x.date_end || "9999").localeCompare(y.date_end || "9999"));
    else a.sort((x, y) => (y.used_7d ?? 0) - (x.used_7d ?? 0) || y.clicks - x.clicks);
    return a;
  }, [items, q, bucket, city, onlyCode, sort]);

  return (
    <>
      <div className="toolbar">
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Магазин, скидка, код: напр. Магнит, ЛитРес, первый заказ…"
          aria-label="Поиск промокодов"
        />
        <select value={city} onChange={(e) => setCity(e.target.value)} aria-label="Город">
          <option value="">Все города</option>
          {meta.cities.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Сортировка">
          <option value="pop">Сначала популярные</option>
          <option value="discount">Самая большая скидка</option>
          <option value="expiring">Сначала истекающие</option>
        </select>
        <label className="checkbox">
          <input type="checkbox" checked={onlyCode} onChange={(e) => setOnlyCode(e.target.checked)} />
          Только с кодом
        </label>
      </div>
      <div className="chips">
        <button type="button" className={`chip${bucket === "all" ? " on" : ""}`} onClick={() => setBucket("all")}>
          Всё
        </button>
        {meta.buckets.map((b) => (
          <button
            key={b.name}
            type="button"
            className={`chip${bucket === b.name ? " on" : ""}`}
            onClick={() => setBucket(b.name)}
          >
            {b.name} · {b.count}
          </button>
        ))}
      </div>
      {filtered.length === 0 ? (
        <p className="empty">Ничего не нашлось. Попробуй другой запрос или категорию.</p>
      ) : (
        <div className="grid">
          {filtered.map((i) => (
            <PromoCard key={i.id} item={i} />
          ))}
        </div>
      )}
    </>
  );
}
