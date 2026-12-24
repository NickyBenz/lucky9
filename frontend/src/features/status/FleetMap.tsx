import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import type { Car, Rental } from "../../api/types";

const MARKER_STYLES = {
  in_use: { bg: "#FFFFFF", border: "2px solid #09090B", ring: "0 0 0 2px rgba(255,255,255,0.45)" },
  detailing: { bg: "#A1A1AA", border: "2px solid #09090B", ring: "0 0 0 1px rgba(255,255,255,0.3)" },
  pending: { bg: "#FFFFFF", border: "2px solid #09090B", ring: "0 0 0 1px rgba(255,255,255,0.45)" },
  idle: { bg: "#27272A", border: "1.5px solid #D4D4D8", ring: "none" },
  rented: { bg: "#0A0A0A", border: "2px solid #FFFFFF", ring: "0 0 0 2px rgba(255,255,255,0.7)" },
};

export function FleetMap({
  cars,
  rentals = [],
  onSelect,
  onSelectRental,
}: {
  cars: Car[];
  rentals?: Rental[];
  onSelect: (id: string) => void;
  onSelectRental?: (id: string) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markers = useRef<maplibregl.Marker[]>([]);

  useEffect(() => {
    if (!ref.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: ref.current,
      style: "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
      center: [114.17, 22.31],
      zoom: 11.2,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    markers.current.forEach((m) => m.remove());
    const own = cars.map((car) => {
      const style = MARKER_STYLES[car.status];
      const el = document.createElement("button");
      el.style.width = "13px";
      el.style.height = "13px";
      el.style.borderRadius = "99px";
      el.style.border = style.border;
      el.style.background = style.bg;
      el.style.boxShadow = style.ring;
      el.style.cursor = "pointer";
      el.title = `${car.car_id} · ${car.plate} (${car.status_label})`;
      el.onclick = () => onSelect(car.car_id);
      return new maplibregl.Marker({ element: el }).setLngLat([car.lng, car.lat]).addTo(map);
    });
    const rented = rentals
      .filter((rental) => rental.on_map)
      .map((rental) => {
        const style = MARKER_STYLES.rented;
        const el = document.createElement("button");
        el.style.width = "14px";
        el.style.height = "14px";
        el.style.borderRadius = "3px";
        el.style.border = style.border;
        el.style.background = style.bg;
        el.style.boxShadow = style.ring;
        el.style.cursor = "pointer";
        el.title = `${rental.rental_id} · ${rental.plate} (Rented)`;
        el.onclick = () => onSelectRental?.(rental.rental_id);
        return new maplibregl.Marker({ element: el }).setLngLat([rental.lng, rental.lat]).addTo(map);
      });
    markers.current = [...own, ...rented];
  }, [cars, rentals, onSelect, onSelectRental]);

  return (
    <div className="relative h-full min-h-[480px] w-full overflow-hidden rounded-[8px] hairline">
      <div ref={ref} className="h-full min-h-[480px] w-full" />
      <div className="pointer-events-none absolute bottom-3 left-3 flex items-center gap-3 rounded-md border border-white/12 bg-[#09090B]/90 px-3 py-1.5 text-[11px] text-mute backdrop-blur">
        <span className="inline-flex items-center gap-1.5 text-white">
          <span className="h-2.5 w-2.5 rounded-full bg-white ring-1 ring-white/40" />
          In use
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-[#A1A1AA]" />
          Servicing
        </span>
        <span className="inline-flex items-center gap-1.5 text-white">
          <span className="h-2.5 w-2.5 rounded-full bg-white" />
          Pending
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full border border-[#D4D4D8] bg-[#27272A]" />
          Idle
        </span>
        <span className="inline-flex items-center gap-1.5 text-white">
          <span className="h-2.5 w-2.5 rounded-[2px] border-2 border-white bg-[#0A0A0A]" />
          Rented
        </span>
      </div>
    </div>
  );
}
