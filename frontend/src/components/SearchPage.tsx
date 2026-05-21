"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  getClasses,
  getLevels,
  getStyles,
  type City,
  type Option,
  type YogaClass,
} from "@/lib/api";
import {
  formatDateTime,
  formatDistance,
  formatPrice,
  LEVEL_LABELS,
  STYLE_LABELS,
} from "@/lib/labels";
import { ClassMap } from "./ClassMap";

interface Props {
  city: City;
}

export function SearchPage({ city }: Props) {
  const [styles, setStyles] = useState<Option[]>([]);
  const [levels, setLevels] = useState<Option[]>([]);
  const [style, setStyle] = useState("");
  const [level, setLevel] = useState("");
  const [classes, setClasses] = useState<YogaClass[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [userLoc, setUserLoc] = useState<[number, number] | null>(null);
  const [locStatus, setLocStatus] = useState<string>("");

  useEffect(() => {
    Promise.all([getStyles(), getLevels()]).then(([s, l]) => {
      setStyles(s);
      setLevels(l);
    });
  }, []);

  const loadClasses = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getClasses({
        city: city.slug,
        style: style || undefined,
        level: level || undefined,
        lat: userLoc?.[0],
        lon: userLoc?.[1],
        radius_km: 20,
      });
      setClasses(data);
    } catch {
      setError(
        "Не удалось загрузить занятия. Убедитесь, что API запущен и краулер выполнен."
      );
    } finally {
      setLoading(false);
    }
  }, [city.slug, style, level, userLoc]);

  useEffect(() => {
    loadClasses();
  }, [loadClasses]);

  const requestLocation = () => {
    if (!navigator.geolocation) {
      setLocStatus("Геолокация недоступна в браузере");
      return;
    }
    setLocStatus("Определяем местоположение…");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setUserLoc([pos.coords.latitude, pos.coords.longitude]);
        setLocStatus("Местоположение определено");
      },
      () => {
        setLocStatus("Не удалось получить координаты — показаны все занятия в городе");
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  return (
    <>
      <header className="header">
        <div className="container">
          <Link href="/" style={{ color: "rgba(255,255,255,.8)", fontSize: "0.85rem" }}>
            ← Все города
          </Link>
          <h1 style={{ marginTop: "0.75rem" }}>Йога в {city.name_ru}</h1>
          <p>Расписание, цены и расстояние до вас</p>
        </div>
      </header>

      <main className="container" style={{ paddingBottom: "3rem" }}>
        <div className="filters card">
          <select value={style} onChange={(e) => setStyle(e.target.value)} aria-label="Стиль">
            <option value="">Все стили</option>
            {styles.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label_ru}
              </option>
            ))}
          </select>
          <select value={level} onChange={(e) => setLevel(e.target.value)} aria-label="Уровень">
            <option value="">Все уровни</option>
            {levels.map((l) => (
              <option key={l.value} value={l.value}>
                {l.label_ru}
              </option>
            ))}
          </select>
          <button type="button" className="primary" onClick={requestLocation}>
            Рядом со мной
          </button>
          <button type="button" onClick={loadClasses}>
            Обновить
          </button>
        </div>
        {locStatus && <p className="location-hint">{locStatus}</p>}

        {!loading && classes.length > 0 && (
          <ClassMap
            classes={classes}
            center={[city.center_lat, city.center_lon]}
            userLocation={userLoc}
          />
        )}

        {loading && <p className="empty">Загрузка…</p>}
        {error && <p className="empty">{error}</p>}
        {!loading && !error && classes.length === 0 && (
          <p className="empty card">
            Занятий не найдено. Запустите краулер:{" "}
            <code>python -m app.crawler.runner --city {city.slug}</code>
          </p>
        )}

        <div className="class-list">
          {classes.map((c) => (
            <article key={c.id} className="card class-item">
              <h3>{c.title}</h3>
              <p style={{ fontWeight: 600 }}>{c.studio.name}</p>
              <div className="meta">
                <span>{formatDateTime(c.starts_at)}</span>
                <span className="badge">{STYLE_LABELS[c.style] || c.style}</span>
                <span className="badge level">{LEVEL_LABELS[c.level] || c.level}</span>
                <span>{formatPrice(c.price_rub)}</span>
                {c.duration_minutes && <span>{c.duration_minutes} мин</span>}
                {c.distance_km != null && (
                  <span>📍 {formatDistance(c.distance_km)}</span>
                )}
              </div>
              <p className="meta">{c.studio.address}</p>
              <p className="quality">
                Качество данных: {Math.round(c.studio.data_quality_score)}%
              </p>
              {c.studio.website_url && (
                <a href={c.studio.website_url} target="_blank" rel="noopener noreferrer">
                  Сайт студии →
                </a>
              )}
            </article>
          ))}
        </div>
      </main>
    </>
  );
}
