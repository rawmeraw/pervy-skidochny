import type { MetadataRoute } from "next";

/**
 * PWA-манифест нужен и для SEO: по нему Яндекс/Google берут название и иконку
 * приложения в выдаче мобильных. Подключаем его ссылкой в layout.
 */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Первый Скидочный — промокоды и халява",
    short_name: "Первый Скидочный",
    description: "Актуальные промокоды и скидки магазинов: поиск по магазину и городу, проверка по сроку действия.",
    start_url: "/",
    display: "browser",
    background_color: "#fffaf6",
    theme_color: "#ff4d1c",
    lang: "ru",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
    ],
  };
}
