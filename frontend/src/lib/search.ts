/**
 * Поиск «по-человечески»: транслит и синонимы, без LLM.
 *
 * Копия правил бэкенда (homepage/promos/search.py): «такси» находит Kiwi Taxi,
 * «sushi» и «роллы» — Суши Мастер, «цветы» — Flor2U. Словарь намеренно ручной
 * и короткий; правишь его — правь и backend/promos/search.py, иначе клиентская
 * фильтрация разойдётся с API.
 */

const CYR_TO_LAT: Record<string, string> = {
  а: "a", б: "b", в: "v", г: "g", д: "d", е: "e", ё: "e", ж: "zh", з: "z",
  и: "i", й: "y", к: "k", л: "l", м: "m", н: "n", о: "o", п: "p", р: "r",
  с: "s", т: "t", у: "u", ф: "f", х: "h", ц: "ts", ч: "ch", ш: "sh",
  щ: "sch", ъ: "", ы: "y", ь: "", э: "e", ю: "yu", я: "ya",
};

const LAT_DIGRAPHS: [string, string][] = [
  ["shch", "щ"], ["sch", "щ"], ["zh", "ж"], ["kh", "х"], ["ts", "ц"],
  ["ch", "ч"], ["sh", "ш"], ["yu", "ю"], ["ya", "я"], ["yo", "ё"],
  ["je", "е"], ["ks", "кс"],
];

const LAT_TO_CYR: Record<string, string> = {
  a: "а", b: "б", c: "к", d: "д", e: "е", f: "ф", g: "г", h: "х", i: "и",
  j: "й", k: "к", l: "л", m: "м", n: "н", o: "о", p: "п", q: "к", r: "р",
  s: "с", t: "т", u: "у", v: "в", w: "в", x: "кс", y: "ы", z: "з",
};

const SYNONYM_GROUPS: string[][] = [
  ["такси", "taxi"],
  ["суши", "sushi", "роллы", "роллов"],
  ["еда", "food", "рационы", "питание", "продукты", "доставка еды"],
  ["цветы", "flowers", "flower", "flor", "букет"],
  ["аптека", "аптеки", "apteka", "лекарства", "таблетки"],
  ["книги", "books", "book", "литература", "аудиокниги"],
  ["одежда", "clothes", "clothing", "мода", "fashion"],
  ["обувь", "shoes", "кроссовки", "sneakers"],
  ["мебель", "mebel", "furniture", "диваны", "матрасы"],
  ["техника", "electronics", "электроника", "гаджеты", "смартфоны"],
  ["кино", "cinema", "kino", "фильмы", "сериалы"],
  ["подписка", "subscription", "подписки"],
  ["отели", "hotels", "hotel", "гостиницы", "бронирование"],
  ["билеты", "tickets", "ticket", "авиабилеты"],
  ["туры", "travel", "путешествия", "туризм", "отдых"],
  ["курсы", "courses", "обучение", "школа", "school", "образование"],
  ["кешбэк", "кэшбэк", "cashback", "баллы", "бонусы"],
  ["промокод", "промокоды", "code", "купон", "coupon"],
  ["игры", "games", "gaming", "игровые"],
  ["медицина", "анализы", "врач", "клиника", "доктор", "doctor"],
  ["красота", "косметика", "cosmetics", "beauty", "парфюм", "духи", "perfume"],
  ["спорт", "sport", "фитнес", "fitness", "тренажеры"],
  ["доставка", "delivery", "курьер"],
  ["здоровье", "health", "витамины", "бад"],
  ["банк", "bank", "карта", "кредит"],
];

const GROUP_INDEX = new Map<string, string[]>();
for (const group of SYNONYM_GROUPS) {
  for (const word of group) {
    const merged = new Set([...(GROUP_INDEX.get(word) ?? []), ...group]);
    GROUP_INDEX.set(word, [...merged]);
  }
}

const CYR = /[а-яё]/;
const LAT = /[a-z]/;
const WORD = /[a-zа-яё0-9-]+/g;

function toLat(word: string): string {
  if (!CYR.test(word)) return word;
  return [...word].map((ch) => CYR_TO_LAT[ch] ?? ch).join("");
}

function toCyr(word: string): string {
  if (!LAT.test(word)) return word;
  const out: string[] = [];
  let i = 0;
  while (i < word.length) {
    const digraph = LAT_DIGRAPHS.find(([src]) => word.startsWith(src, i));
    if (digraph) {
      out.push(digraph[1]);
      i += digraph[0].length;
    } else {
      out.push(LAT_TO_CYR[word[i]] ?? word[i]);
      i += 1;
    }
  }
  return out.join("");
}

export function expandQuery(query: string, limit = 10): string[] {
  const q = query.toLowerCase().trim().split(/\s+/).join(" ");
  if (!q) return [];
  const variants: string[] = [q];
  const add = (word: string | undefined) => {
    const value = (word ?? "").trim();
    if (value && !variants.includes(value)) variants.push(value);
  };
  for (const word of q.match(WORD) ?? []) {
    add(toLat(word));
    add(toCyr(word));
    (GROUP_INDEX.get(word) ?? []).forEach(add);
  }
  return variants.slice(0, limit);
}

/** Совпадает ли «сено» (уже в нижнем регистре) с запросом по правилам витрины. */
export function matchesSearch(hay: string, query: string): boolean {
  const q = query.trim();
  if (!q) return true;
  return expandQuery(q).some((term) => hay.includes(term.toLowerCase()));
}
