export const STYLE_LABELS: Record<string, string> = {
  vinyasa: "Виньяса",
  hatha: "Хатха",
  ashtanga: "Аштанга",
  yin: "Инь-йога",
  kundalini: "Кундалини",
  iyengar: "Айенгар",
  power: "Пауэр-йога",
  restorative: "Восстановительная",
  other: "Другое",
};

export const LEVEL_LABELS: Record<string, string> = {
  beginner: "Начинающий",
  intermediate: "Средний",
  advanced: "Продвинутый",
  all_levels: "Все уровни",
  unknown: "Не указан",
};

export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString("ru-RU", {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Europe/Moscow",
  });
}

export function formatPrice(rub: number | null): string {
  if (rub == null) return "Цена не указана";
  return `${rub.toLocaleString("ru-RU")} ₽`;
}

export function formatDistance(km: number | null): string {
  if (km == null) return "";
  if (km < 1) return `${Math.round(km * 1000)} м`;
  return `${km.toFixed(1)} км`;
}
