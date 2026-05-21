"use client";

import Link from "next/link";
import type { City } from "@/lib/api";

export function CityPicker({ cities }: { cities: City[] }) {
  return (
    <div className="city-grid">
      {cities.map((city) => (
        <Link key={city.slug} href={`/${city.slug}`} style={{ textDecoration: "none" }}>
          <article className="card city-card">
            <h2>{city.name_ru}</h2>
            <p style={{ color: "var(--muted)", marginTop: "0.5rem" }}>
              Найти студии и занятия
            </p>
          </article>
        </Link>
      ))}
    </div>
  );
}
