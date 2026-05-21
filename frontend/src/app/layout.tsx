import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Йога рядом — занятия в Москве и Санкт-Петербурге",
  description:
    "Агрегатор йога-студий для путешественников. Расписание, цены, стили и расстояние до вас.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
