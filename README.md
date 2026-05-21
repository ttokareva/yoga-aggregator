# Йога рядом — агрегатор занятий

Агрегатор йога-студий для 12 городов России (Москва, Санкт-Петербург, Воронеж, Нижний Новгород, Казань, Самара, Уфа, Ростов-на-Дону, Краснодар, Пермь, Волгоград, Саратов). Сайт на русском языке, без зависимости от заблокированных сервисов (геокодирование через OpenStreetMap Nominatim, карты — OpenStreetMap).

## Возможности

- Выбор города при входе (12 городов)
- Поиск по стилю (виньяса, хатха, аштанга и др.) и уровню
- Расписание, цена, расстояние от вашей точки
- Фоновый краулер с обновлением раз в неделю (настраивается)
- Строгая валидация данных: живой сайт, существующий адрес, актуальное расписание

## Быстрый старт

```bash
cd yoga-aggregator
docker compose up -d
docker compose exec api python -m app.crawler.runner --city moscow --full
docker compose exec api python -m app.db.seed
```

Откройте http://localhost:3000

## Архитектура

```
frontend (Next.js)  →  api (FastAPI)  →  PostgreSQL + PostGIS
                              ↑
                    crawler (периодический job)
```

## Краулер

```bash
# Один город, полный прогон
python -m app.crawler.runner --city moscow

# Только обновление расписаний
python -m app.crawler.runner --city spb --schedules-only

# Планировщик (в Docker: сервис scheduler)
python -m app.scheduler
```

### Проверки качества данных

1. **Сайт** — HTTP 200, не парковка, не редирект на чужой домен, SSL при наличии
2. **Локация** — геокодирование адреса, координаты в границах города
3. **Расписание** — занятия в будущем, не старше 14 дней без обновления источника
4. **Дедупликация** — нормализация стилей и уровней по словарю

## API

- `GET /api/cities` — список городов
- `GET /api/classes?city=moscow&style=vinyasa&level=beginner&lat=55.75&lon=37.62`
- `GET /api/studios?city=moscow`
- `GET /api/health`

## Production deploy

**[DEPLOY.md](./DEPLOY.md)** — full site on Render (DB + API + web, **no cron**), or Vercel frontend-only in **[DEPLOY-FRONTEND.md](./DEPLOY-FRONTEND.md)**.

## Переменные окружения

См. `.env.example`
