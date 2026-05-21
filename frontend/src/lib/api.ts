const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface City {
  slug: string;
  name_ru: string;
  center_lat: number;
  center_lon: number;
}

export interface Option {
  value: string;
  label_ru: string;
}

export interface Studio {
  id: number;
  name: string;
  address: string;
  website_url: string | null;
  phone: string | null;
  lat: number | null;
  lon: number | null;
  status: string;
  data_quality_score: number;
  distance_km: number | null;
}

export interface YogaClass {
  id: number;
  title: string;
  style: string;
  level: string;
  starts_at: string;
  duration_minutes: number | null;
  price_rub: number | null;
  instructor: string | null;
  is_drop_in: boolean;
  distance_km: number | null;
  studio: Studio;
}

async function fetchApi<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export function getCities() {
  return fetchApi<City[]>("/api/cities");
}

export function getStyles() {
  return fetchApi<Option[]>("/api/styles");
}

export function getLevels() {
  return fetchApi<Option[]>("/api/levels");
}

export function getClasses(params: {
  city: string;
  style?: string;
  level?: string;
  lat?: number;
  lon?: number;
  radius_km?: number;
}) {
  const q = new URLSearchParams({ city: params.city });
  if (params.style) q.set("style", params.style);
  if (params.level) q.set("level", params.level);
  if (params.lat != null) q.set("lat", String(params.lat));
  if (params.lon != null) q.set("lon", String(params.lon));
  if (params.radius_km) q.set("radius_km", String(params.radius_km));
  return fetchApi<YogaClass[]>(`/api/classes?${q}`);
}
