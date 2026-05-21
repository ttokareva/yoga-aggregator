"use client";

import { useEffect } from "react";
import type { YogaClass } from "@/lib/api";

interface Props {
  classes: YogaClass[];
  center: [number, number];
  userLocation?: [number, number] | null;
}

export function ClassMap({ classes, center, userLocation }: Props) {
  useEffect(() => {
    let map: import("leaflet").Map | null = null;

    (async () => {
      const L = (await import("leaflet")).default;
      await import("leaflet/dist/leaflet.css");

      const el = document.getElementById("yoga-map");
      if (!el) return;

      map = L.map(el).setView(center, 12);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "© OpenStreetMap",
        maxZoom: 19,
      }).addTo(map);

      const icon = L.divIcon({
        className: "",
        html: '<div style="background:#2d6a4f;width:12px;height:12px;border-radius:50%;border:2px solid white;box-shadow:0 1px 4px rgba(0,0,0,.3)"></div>',
        iconSize: [12, 12],
        iconAnchor: [6, 6],
      });

      const seen = new Set<number>();
      for (const c of classes) {
        const s = c.studio;
        if (!s.lat || !s.lon || seen.has(s.id)) continue;
        seen.add(s.id);
        L.marker([s.lat, s.lon], { icon })
          .addTo(map!)
          .bindPopup(`<strong>${s.name}</strong><br/>${s.address}`);
      }

      if (userLocation) {
        L.circleMarker(userLocation, {
          radius: 8,
          color: "#40916c",
          fillColor: "#95d5b2",
          fillOpacity: 0.9,
        })
          .addTo(map)
          .bindPopup("Вы здесь");
      }
    })();

    return () => {
      map?.remove();
    };
  }, [classes, center, userLocation]);

  return (
    <div className="map-wrap">
      <div id="yoga-map" style={{ height: "100%" }} />
    </div>
  );
}
