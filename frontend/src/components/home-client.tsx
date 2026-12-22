"use client";

import { useMemo, useState } from "react";
import type { Meta, PromoItem } from "@/lib/api";
import { PromoCard } from "@/components/promo-card";
import { Dropdown } from "@/components/dropdown";
import { matchesSearch } from "@/lib/search";

function CheckIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M20 6 9 17l-5-5" />
    </svg>
  );
}

/**
 * Город не сужает федеральные акции: «Вся Россия» действует и в Перми, и в
 * Москве. Явный список городов в фидах есть только у сетей с гео-ограничением,
 * поэтому город = городские + федеральные (как в /api/v1/promos/?city=).
 */
function matchCity(i: PromoItem, city: string): boolean {
  if (!city) return true;
  if (city === "Вся Россия") return i.cities.includes("Вся Россия");
  return i.cities.includes(city) || i.cities.includes("Вся Россия");
}

export function HomeClient({ items, meta }: { items: PromoItem[]; meta: Meta }) {
  const [q, setQ] = useState("");
  const [bucket, setBucket] = useState("all");
  const [city, setCity] = useState("");
  const [onlyCode, setOnlyCode] = useState(false);
  const [sort, setSort] = useState("pop");

  // Всё, что видно в выбранном городе, — из этого считаем и чипы направлений.
  const scoped = useMemo(() => items.filter((i) => matchCity(i, city)), [items, city]);

  const chips = useMemo(() => {
    const n = new Map<string, number>();
    for (const i of scoped) {
      const key = i.bucket || "Прочее";
      n.set(key, (n.get(key) ?? 0) + 1);
    }
    return [...n.entries()]
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => a.name.localeCompare(b.name, "ru"));
  }, [scoped]);

  // После смены города часть направлений могла исчезнуть — снимаем выбор,
  // чтобы не показывать пустой список с неактивной кнопкой.
  const activeBucket = chips.some((b) => b.name === bucket) ? bucket : "all";

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    let a = scoped.filter(
      (i) =>
        (activeBucket === "all" || i.bucket === activeBucket) &&
        (!onlyCode || i.kind === "promo") &&
        matchesSearch(
          `${i.store} ${i.store_domain ?? ""} ${i.hint} ${i.title} ${i.code} ${i.bucket}`.toLowerCase(),
          needle,
        ),
    );
    a = [...a];
    if (sort === "discount") a.sort((x, y) => y.discount_value - x.discount_value);
    else if (sort === "expiring")
      a.sort((x, y) => (x.date_end || "9999").localeCompare(y.date_end || "9999"));
    else a.sort((x, y) => (y.used_7d ?? 0) - (x.used_7d ?? 0) || y.clicks - x.clicks);
    return a;
  }, [scoped, q, activeBucket, onlyCode, sort]);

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
      </div>
      <div className="chips">
        <button
          type="button"
          className={`chip${activeBucket === "all" ? " on" : ""}`}
          onClick={() => setBucket("all")}
        >
          Всё · {scoped.length}
        </button>
        {chips.map((b) => (
          <button
            key={b.name}
            type="button"
            className={`chip${activeBucket === b.name ? " on" : ""}`}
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
