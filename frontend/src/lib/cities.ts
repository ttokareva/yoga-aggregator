import type { City } from "./api";

/** Fallback when API is unavailable */
export const FALLBACK_CITIES: City[] = [
  { slug: "moscow", name_ru: "Москва", center_lat: 55.7558, center_lon: 37.6173 },
  { slug: "spb", name_ru: "Санкт-Петербург", center_lat: 59.9343, center_lon: 30.3351 },
  { slug: "voronezh", name_ru: "Воронеж", center_lat: 51.672, center_lon: 39.1843 },
  { slug: "nizhny_novgorod", name_ru: "Нижний Новгород", center_lat: 56.3269, center_lon: 44.0059 },
  { slug: "kazan", name_ru: "Казань", center_lat: 55.7961, center_lon: 49.1064 },
  { slug: "samara", name_ru: "Самара", center_lat: 53.1959, center_lon: 50.1002 },
  { slug: "ufa", name_ru: "Уфа", center_lat: 54.7388, center_lon: 55.9721 },
  { slug: "rostov", name_ru: "Ростов-на-Дону", center_lat: 47.2357, center_lon: 39.7015 },
  { slug: "krasnodar", name_ru: "Краснодар", center_lat: 45.0355, center_lon: 38.9753 },
  { slug: "perm", name_ru: "Пермь", center_lat: 58.0105, center_lon: 56.2502 },
  { slug: "volgograd", name_ru: "Волгоград", center_lat: 48.708, center_lon: 44.5133 },
  { slug: "saratov", name_ru: "Саратов", center_lat: 51.5336, center_lon: 46.0342 },
];

export const FALLBACK_CITY_MAP = Object.fromEntries(
  FALLBACK_CITIES.map((c) => [c.slug, c])
);
