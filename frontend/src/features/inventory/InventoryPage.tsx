import { useEffect, useMemo } from "react";
import { useOutletContext, useSearchParams } from "react-router-dom";
import type { Car } from "../../api/types";
import { StatusBadge } from "../../components/StatusBadge";
import { formatDate, km } from "../../lib/format";
import { useFleet } from "../../store/FleetContext";
import { CarDrawer } from "./CarDrawer";
import { InventoryCharts } from "./InventoryCharts";
import { RentedCars } from "./RentedCars";

const FILTER_FIELDS: Array<{ key: keyof ReturnType<typeof useFleet>["filters"]; label: string }> = [
  { key: "make", label: "Make" },
  { key: "model", label: "Model" },
  { key: "year", label: "Year" },
  { key: "colour", label: "Colour" },
  { key: "detailer", label: "Detailer" },
  { key: "driver", label: "Driver" },
];

export function InventoryPage({ onAsk }: { onAsk?: (prompt: string) => void }) {
  const outlet = useOutletContext<{ askAi?: (prompt: string) => void } | undefined>();
  const ask = onAsk || outlet?.askAi || (() => undefined);
  const {
    cars,
    allCars,
    stats,
    filters,
    setFilters,
    sort,
    setSort,
    groupBy,
    setGroupBy,
    flagOverdue,
    selectedCarId,
    setSelectedCarId,
    loading,
    detailers,
    drivers,
  } = useFleet();

  const [params, setParams] = useSearchParams();

  useEffect(() => {
    const carId = params.get("car");
    if (carId) setSelectedCarId(carId);
  }, [params, setSelectedCarId]);

  const grouped = useMemo(() => {
    if (!groupBy) return { "": cars };
    const map: Record<string, Car[]> = {};
    for (const car of cars) {
      const key =
        groupBy === "status"
          ? car.status_label
          : groupBy === "detailer"
            ? car.detailer_name || "Unassigned"
            : String((car as never)[groupBy] ?? "Other");
      map[key] = map[key] || [];
      map[key].push(car);
    }
    return map;
  }, [cars, groupBy]);

  const unique = (key: keyof Car) => Array.from(new Set(allCars.map((c) => String(c[key])))).sort();

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="px-4 pt-4 text-sm font-semibold text-white">Fleet dashboard</div>
      <InventoryCharts />
      <div className="px-4 text-sm font-semibold text-white">Own cars</div>

      <div className="flex flex-wrap items-center gap-2 px-4 pb-3">
        {(["", "detailing", "pending", "idle", "in_use"] as const).map((status) => (
          <button
            key={status || "all"}
            className={`rounded-md px-2.5 py-1 text-xs transition ${
              filters.status === status || (!filters.status && !status)
                ? "bg-white font-medium text-black"
                : "text-mute hover:bg-hover hover:text-white"
            }`}
            onClick={() => setFilters({ ...filters, status: status || undefined })}
          >
            {status === ""
              ? "All"
              : status === "detailing"
                ? "With detailers"
                : status === "pending"
                  ? "Pending review"
                  : status === "idle"
                    ? "Idle — available to earn"
                    : "Currently earning"}
          </button>
        ))}
        <input
          value={filters.q || ""}
          onChange={(e) => setFilters({ ...filters, q: e.target.value })}
          placeholder="Search ID, plate, make, model"
          className="ml-auto w-56 rounded-md border border-white/10 bg-surface px-2 py-1 text-xs outline-none"
        />
      </div>

      <div className="flex flex-wrap gap-2 px-4 pb-3">
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={filters.make || ""} onChange={(e) => setFilters({ ...filters, make: e.target.value || undefined })}>
          <option value="">Make</option>
          {unique("make").map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={filters.model || ""} onChange={(e) => setFilters({ ...filters, model: e.target.value || undefined })}>
          <option value="">Model</option>
          {unique("model").map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={filters.year || ""} onChange={(e) => setFilters({ ...filters, year: e.target.value || undefined })}>
          <option value="">Year</option>
          {unique("year").map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={filters.colour || ""} onChange={(e) => setFilters({ ...filters, colour: e.target.value || undefined })}>
          <option value="">Colour</option>
          {unique("colour").map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={filters.detailer || ""} onChange={(e) => setFilters({ ...filters, detailer: e.target.value || undefined })}>
          <option value="">Detailer</option>
          {detailers.map((d) => (
            <option key={d.detailer_id} value={d.detailer_id}>
              {d.display_name}
            </option>
          ))}
        </select>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={filters.driver || ""} onChange={(e) => setFilters({ ...filters, driver: e.target.value || undefined })}>
          <option value="">Driver</option>
          {drivers.filter((d) => d.active).map((d) => (
            <option key={d.driver_id} value={d.driver_id}>
              {d.display_name}
            </option>
          ))}
        </select>
        <label className="flex items-center gap-1 text-xs text-mute">
          <input type="checkbox" checked={filters.clean_overdue === "true"} onChange={(e) => setFilters({ ...filters, clean_overdue: e.target.checked ? "true" : undefined })} />
          Cleaning overdue
        </label>
        <label className="flex items-center gap-1 text-xs text-mute">
          <input type="checkbox" checked={filters.service_overdue === "true"} onChange={(e) => setFilters({ ...filters, service_overdue: e.target.checked ? "true" : undefined })} />
          Service overdue
        </label>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="car_id">Sort: ID</option>
          <option value="odometer_km">Sort: Odometer</option>
          <option value="next_service_due">Sort: Next service due</option>
          <option value="status">Sort: Status</option>
        </select>
        <select className="rounded-md border border-white/10 bg-surface px-2 py-1 text-xs" value={groupBy} onChange={(e) => setGroupBy(e.target.value)}>
          <option value="">No grouping</option>
          <option value="status">Group by status</option>
          <option value="detailer">Group by detailer</option>
        </select>
      </div>

      <div className="flex flex-wrap gap-1.5 px-4 pb-3">
        {Object.entries(filters)
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <button
              key={k}
              className="rounded-md bg-hover px-2 py-0.5 text-[11px] text-mute"
              onClick={() => setFilters({ ...filters, [k]: undefined })}
            >
              {k}: {v} ×
            </button>
          ))}
        {Object.values(filters).some(Boolean) && (
          <button className="text-[11px] font-medium text-white underline underline-offset-2 hover:text-mute" onClick={() => setFilters({})}>
            Clear filters
          </button>
        )}
      </div>

      <div className="min-h-0 flex-1 overflow-auto px-4 pb-4">
        <div className="min-w-[980px]">
        {loading && <div className="skeleton h-40 rounded-md" />}
        {!loading && cars.length === 0 && <div className="rounded-md bg-surface p-8 text-center text-sm text-mute hairline">No cars match these filters.</div>}
        {Object.entries(grouped).map(([heading, rows]) => (
          <div key={heading || "all"} className="mb-4 overflow-hidden rounded-[8px] bg-surface hairline">
            {heading && <div className="border-b border-white/10 px-3 py-2 text-xs font-medium text-mute">{heading}</div>}
            <table className="w-full whitespace-nowrap text-left text-xs">
              <thead className="sticky top-0 bg-surface text-[11px] uppercase tracking-wide text-faint">
                <tr>
                  {["ID", "Plate", "Make", "Model", "Year", "Colour", "Odometer", "Status", "Assignee", "Location", "Next clean", "Next service"].map((h) => (
                    <th key={h} className="px-3 py-2 font-medium">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((car) => (
                  <tr
                    key={car.car_id}
                    className={`cursor-pointer border-t border-white/5 hover:bg-hover ${flagOverdue && car.needs_attention ? "bg-white/[0.05]" : ""}`}
                    onClick={() => setSelectedCarId(car.car_id)}
                  >
                    <td className="tabular px-3 py-2">{car.car_id}</td>
                    <td className="tabular px-3 py-2">{car.plate}</td>
                    <td className="px-3 py-2">{car.make}</td>
                    <td className="px-3 py-2">{car.model}</td>
                    <td className="tabular px-3 py-2">{car.year}</td>
                    <td className="px-3 py-2">{car.colour}</td>
                    <td className="tabular px-3 py-2 text-right">{km(car.odometer_km)}</td>
                    <td className="px-3 py-2">
                      <StatusBadge status={car.status} />
                    </td>
                    <td className="px-3 py-2">{car.assignee || "—"}</td>
                    <td className="px-3 py-2">{car.location}</td>
                    <td className={`tabular px-3 py-2 ${car.clean_overdue ? "font-semibold text-white underline decoration-white/40 underline-offset-4" : "text-mute"}`}>
                      {formatDate(car.next_clean_due)}
                    </td>
                    <td className={`tabular px-3 py-2 ${car.service_overdue ? "font-semibold text-white underline decoration-white/40 underline-offset-4" : "text-mute"}`}>
                      {formatDate(car.next_service_due)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
        </div>
      </div>
      <CarDrawer
        carId={selectedCarId}
        onClose={() => {
          setSelectedCarId(null);
          if (params.get("car")) {
            const next = new URLSearchParams(params);
            next.delete("car");
            setParams(next, { replace: true });
          }
        }}
        onAsk={ask}
      />
      <RentedCars
        onAsk={ask}
        openRentalId={params.get("rental")}
        onRentalClose={() => {
          if (params.get("rental")) {
            const next = new URLSearchParams(params);
            next.delete("rental");
            setParams(next, { replace: true });
          }
        }}
      />
    </div>
  );
}
