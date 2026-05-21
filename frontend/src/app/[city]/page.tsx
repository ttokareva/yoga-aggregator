import { SearchPage } from "@/components/SearchPage";
import { getCities } from "@/lib/api";
import { FALLBACK_CITY_MAP } from "@/lib/cities";
import { notFound } from "next/navigation";

export default async function CityPage({
  params,
}: {
  params: Promise<{ city: string }>;
}) {
  const { city: citySlug } = await params;

  let city = FALLBACK_CITY_MAP[citySlug];
  try {
    const cities = await getCities();
    city = cities.find((c) => c.slug === citySlug) || city;
  } catch {
    /* use fallback */
  }

  if (!city) notFound();

  return <SearchPage city={city} />;
}
