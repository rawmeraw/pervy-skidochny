"use client";

import { useMemo, useState } from "react";
import type { Meta, PromoItem } from "@/lib/api";
import { PromoCard } from "@/components/promo-card";
import { Dropdown } from "@/components/dropdown";

function CheckIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M20 6 9 17l-5-5" />
    </svg>
  );
}

export function HomeClient({ items, meta }: { items: PromoItem[]; meta: Meta }) {
  const [q, setQ] = useState("");
  const [bucket, setBucket] = useState("all");
  const [city, setCity] = useState("");
  const [onlyCode, setOnlyCode] = useState(false);
  const [onlyNew, setOnlyNew] = useState(false);
  const [sort, setSort] = useState("pop");

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    let a = items.filter(
      (i) =>
        (bucket === "all" || i.bucket === bucket) &&
        (!city || i.cities.includes(city)) &&
        (!onlyCode || i.kind === "promo") &&
        (!onlyNew || i.audience === "new") &&
        (!needle || `${i.store} ${i.hint} ${i.title} ${i.code} ${i.bucket}`.toLowerCase().includes(needle)),
    );
    a = [...a];
    if (sort === "discount") a.sort((x, y) => y.discount_value - x.discount_value);
    else if (sort === "expiring")
      a.sort((x, y) => (x.date_end || "9999").localeCompare(y.date_end || "9999"));
    else a.sort((x, y) => (y.used_7d ?? 0) - (x.used_7d ?? 0) || y.clicks - x.clicks);
    return a;
  }, [items, q, bucket, city, onlyCode, onlyNew, sort]);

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
        <Dropdown
          ariaLabel="Город"
          value={city}
          onChange={setCity}
          options={[{ value: "", label: "Все города" }, ...meta.cities.map((c) => ({ value: c, label: c }))]}
        />
        <Dropdown
          ariaLabel="Сортировка"
          value={sort}
          onChange={setSort}
          options={[
            { value: "pop", label: "Сначала популярные" },
            { value: "discount", label: "Самая большая скидка" },
            { value: "expiring", label: "Сначала истекающие" },
          ]}
        />
        <label className="check">
          <input type="checkbox" checked={onlyCode} onChange={(e) => setOnlyCode(e.target.checked)} />
          <span className="box" aria-hidden="true">
            <CheckIcon />
          </span>
          Только с кодом
        </label>
        {meta.new_only > 0 ? (
          <label className="check">
            <input type="checkbox" checked={onlyNew} onChange={(e) => setOnlyNew(e.target.checked)} />
            <span className="box" aria-hidden="true">
              <CheckIcon />
            </span>
            Только для новых · {meta.new_only}
          </label>
        ) : null}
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
