import { CityPicker } from "@/components/CityPicker";
import { getCities } from "@/lib/api";
import { FALLBACK_CITIES } from "@/lib/cities";

export default async function HomePage() {
  let cities: Awaited<ReturnType<typeof getCities>> = [];
  try {
    cities = await getCities();
  } catch {
    cities = FALLBACK_CITIES;
  }

  return (
    <>
      <header className="header">
        <div className="container">
          <h1>Йога рядом</h1>
          <p>
            Путешествуете и хотите продолжать практику? Выберите город, стиль и уровень —
            мы покажем расписание, цены и студии рядом с вами.
          </p>
        </div>
      </header>
      <main className="container">
        <h2 style={{ marginTop: "0.5rem", fontSize: "1.15rem" }}>Выберите город</h2>
        <CityPicker cities={cities} />
      </main>
    </>
  );
}
