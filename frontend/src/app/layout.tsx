import type { Metadata } from "next";
import { JetBrains_Mono, Onest, Unbounded } from "next/font/google";
import Link from "next/link";
import { SITE } from "@/lib/api";
import "./globals.css";

const onest = Onest({ subsets: ["latin", "cyrillic"], variable: "--font-onest", display: "swap" });
const unbounded = Unbounded({ subsets: ["latin", "cyrillic"], variable: "--font-unbounded", weight: ["600", "800"], display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin", "cyrillic"], variable: "--font-mono", weight: ["600", "700"], display: "swap" });

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: { default: "Первый Скидочный — промокоды и халява магазинов", template: "%s — Первый Скидочный" },
  description: "Актуальные промокоды и скидки супермаркетов, доставки, маркетплейсов и сервисов: поиск по магазину и городу, проверка по сроку действия.",
  // Верификация площадки discountfirst.ru в Admitad (Mitgo): без неё сеть не
  // подтверждает владение доменом и не открывает выплаты по офферам.
  manifest: "/manifest.webmanifest",
  // Главная — единственный URL без параметра; без canonical www/https-дубли
  // считаются отдельными страницами.
  alternates: { canonical: `${SITE}/` },
  // Без иконки браузер и поисковик берут /favicon.ico, которого в репо не было —
  // 404 в логах и пустая плашка в выдаче.
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/icon-192.png", type: "image/png", sizes: "192x192" },
      { url: "/icon-512.png", type: "image/png", sizes: "512x512" },
    ],
    apple: "/apple-touch-icon.png",
  },
  openGraph: {
    type: "website",
    locale: "ru_RU",
    url: `${SITE}/`,
    siteName: "Первый Скидочный",
    title: "Первый Скидочный — промокоды и халява магазинов",
    description:
      "586 актуальных промокодов и скидок: поиск по магазину и городу, " +
      "проверка по сроку действия, просроченные коды снимаются с витрины.",
    images: [{ url: "/icon-512.png", width: 512, height: 512 }],
  },
  robots: {
    index: true,
    follow: true,
    // «large» — превью по иконке 512×512: в мобильной выдаче карточка заметнее.
    googleBot: { index: true, follow: true, "max-image-preview": "large" },
  },
  other: { "mitgo-verification": "ba52bda4-4c54-4c25-a414-01eabe5f87fc" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ru" className={`${onest.variable} ${unbounded.variable} ${mono.variable}`}>
      <body>
        <header className="site-header">
          <div className="header-in">
            <Link className="logo" href="/">
              Первый <b>Скидочный</b>
            </Link>
            <span className="header-note">промокоды · скидки · халява</span>
          </div>
        </header>
        <main>{children}</main>
        <div className="wrap">
          <footer>
            Реклама. Партнёрские ссылки: заказ по ним приносит сайту комиссию, цена для покупателя не меняется.
            Коды отключаются автоматически по сроку действия.
          </footer>
        </div>
      </body>
    </html>
  );
}
