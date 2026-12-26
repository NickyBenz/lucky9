import { useMemo, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import type { Car, Rental, StatusHistory } from "../../api/types";
import { Drawer } from "../../components/Drawer";
import { Modal, ModalActions } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";
import { formatTime, sourceLabel } from "../../lib/format";
import { ChartCard, CHART_TOOLTIP, DonutChart } from "../../components/charts";
import { RentalDrawer } from "../inventory/RentalDrawer";
import { useFleet } from "../../store/FleetContext";
import { FleetMap } from "./FleetMap";

export function StatusPage() {
  const outlet = useOutletContext<{ askAi?: (prompt: string) => void } | undefined>();
  const ask = outlet?.askAi || (() => undefined);
  const { allCars: cars, stats, rentals, detailers, drivers, refresh, showToast } = useFleet();
  const [view, setView] = useState<"board" | "map">("board");
  const [selected, setSelected] = useState<Car | null>(null);
  const [selectedRental, setSelectedRental] = useState<string | null>(null);
  const runningRentals = rentals.filter((rental: Rental) => rental.on_map);
  const [history, setHistory] = useState<StatusHistory[]>([]);
  const [sendOpen, setSendOpen] = useState(false);
  const [assignOpen, setAssignOpen] = useState(false);
  const [detailerId, setDetailerId] = useState("DET-01");
  const [driverId, setDriverId] = useState("DRV-06");

  const columns = useMemo(
    () => ({
      detailing: cars.filter((c) => c.status === "detailing"),
      pending: cars.filter((c) => c.status === "pending"),
      idle: cars.filter((c) => c.status === "idle"),
      in_use: cars.filter((c) => c.status === "in_use"),
    }),
    [cars],
  );

  const earningShare = cars.length ? Math.round((columns.in_use.length / cars.length) * 100) : 0;
  const statusData = useMemo(
    () => [
      { name: "Currently earning", value: columns.in_use.length, fill: "#FFFFFF" },
      { name: "Idle", value: columns.idle.length, fill: "#A3A3A3" },
      { name: "Servicing", value: columns.detailing.length, fill: "#525252" },
      { name: "Pending review", value: columns.pending.length, fill: "#D4D4D4" },
    ],
    [columns],
  );
  const maintenanceData = useMemo(
    () => [
      { name: "Cleaning overdue", value: stats?.overdue_cleaning_count ?? cars.filter((car) => car.clean_overdue).length },
      { name: "Service overdue", value: stats?.overdue_service_count ?? cars.filter((car) => car.service_overdue).length },
      {
        name: "Service due soon",
        value: stats?.service_due_soon?.length ?? cars.filter((car) => car.service_due_soon && !car.service_overdue).length,
      },
    ],
    [cars, stats],
  );

  const openCar = async (car: Car) => {
    setSelected(car);
    const res = await api.car(car.car_id);
    setSelected(res.car);
    setHistory(res.status_history);
  };

  return (
    <div className="flex h-full flex-col p-4">
      <div className="mb-3 grid grid-cols-2 gap-3 md:grid-cols-5">
        {[
          ["Currently earning", columns.in_use.length, "Own cars on the road"],
          ["Idle", columns.idle.length, "Available to earn"],
          ["Servicing", columns.detailing.length, "Cars in the workshop"],
          ["Pending", columns.pending.length, "Waiting for review"],
          ["Rented", runningRentals.length, "Running now"],
        ].map(([label, value, note]) => (
          <div key={String(label)} className="rounded-[8px] bg-surface px-3 py-2.5 hairline">
            <div className="text-[11px] uppercase tracking-wide text-faint">{label}</div>
            <div className="mt-1 flex items-baseline justify-between gap-2">
              <div className="tabular text-xl font-semibold text-white">{value}</div>
              <div className="truncate text-[11px] text-mute">{note}</div>
            </div>
          </div>
        ))}
      </div>
      <div className="mb-3 grid grid-cols-1 gap-3 xl:grid-cols-2">
        <ChartCard title="Fleet status" note={`${earningShare}% earning`}>
          <DonutChart data={statusData} center={`${earningShare}%`} caption="Earning" />
        </ChartCard>
        <ChartCard title="Maintenance due">
          <div className="h-40">
            <ResponsiveContainer>
              <BarChart data={maintenanceData} layout="vertical" margin={{ left: 16 }}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" horizontal={false} />
                <XAxis type="number" allowDecimals={false} stroke="#A1A1AA" fontSize={11} />
                <YAxis type="category" dataKey="name" stroke="#A1A1AA" fontSize={11} width={110} />
                <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                <Bar dataKey="value" name="Cars" fill="#FFFFFF" radius={[0, 3, 3, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>
      <div className="mb-3 flex items-center gap-2">
        <button
          className={`rounded-md px-2.5 py-1 text-xs transition ${view === "board" ? "bg-white font-medium text-black" : "text-mute hover:bg-hover hover:text-white"}`}
          onClick={() => setView("board")}
        >
          Board
        </button>
        <button
          className={`rounded-md px-2.5 py-1 text-xs transition ${view === "map" ? "bg-white font-medium text-black" : "text-mute hover:bg-hover hover:text-white"}`}
          onClick={() => setView("map")}
        >
          Map view
        </button>
      </div>
      {view === "board" ? (
        <div className="grid min-h-0 flex-1 grid-cols-4 gap-3">
          {(
            [
              ["detailing", "In maintenance (detailing)", columns.detailing],
              ["pending", "Pending", columns.pending],
              ["idle", "Idle", columns.idle],
              ["in_use", "Currently being used", columns.in_use],
            ] as const
          ).map(([key, label, list]) => (
            <section key={key} className="flex min-h-0 flex-col rounded-[8px] bg-surface hairline">
              <header className="flex items-center justify-between border-b border-white/10 px-3 py-2 text-xs">
                <span>{label}</span>
                <span className="tabular text-mute">{key === "in_use" ? list.length + runningRentals.length : list.length}</span>
              </header>
              <div className="space-y-2 overflow-y-auto p-2">
                {list.map((car) => (
                  <button key={car.car_id} className="w-full rounded-md bg-canvas p-3 text-left hairline hover:bg-hover" onClick={() => openCar(car)}>
                    <div className="flex items-center justify-between">
                      <span className="tabular text-xs">{car.car_id}</span>
                      <StatusBadge status={car.status} board />
                    </div>
                    <div className="mt-1 text-sm">
                      {car.make} {car.model}
                    </div>
                    <div className="tabular text-[11px] text-mute">{car.plate}</div>
                    <div className="mt-1 text-[11px] text-faint">
                      {car.location}
                      {car.status === "in_use" ? ` · ${car.speed_kmh ?? 0} km/h` : ""}
                    </div>
                  </button>
                ))}
                {key === "in_use" &&
                  runningRentals.map((rental) => (
                    <button
                      key={rental.rental_id}
                      className="w-full rounded-md bg-canvas p-3 text-left hairline hover:bg-hover"
                      onClick={() => setSelectedRental(rental.rental_id)}
                    >
                      <div className="flex items-center justify-between">
                        <span className="tabular text-xs">{rental.rental_id}</span>
                        <span className="rounded-md border border-white/20 bg-white/[0.08] px-2 py-0.5 text-[11px] font-medium text-white">
                          Rented
                        </span>
                      </div>
                      <div className="mt-1 text-sm">
                        {rental.make} {rental.model}
                      </div>
                      <div className="tabular text-[11px] text-mute">
                        {rental.plate} · {rental.driver_name}
                      </div>
                      <div className="mt-1 text-[11px] text-faint">
                        {rental.location} · {rental.speed_kmh ?? 0} km/h
                      </div>
                    </button>
                  ))}
              </div>
            </section>
          ))}
        </div>
      ) : (
        <div className="min-h-0 flex-1">
          <FleetMap
            cars={cars}
            rentals={rentals}
            onSelect={(id) => {
              const car = cars.find((c) => c.car_id === id);
              if (car) openCar(car);
            }}
            onSelectRental={(id) => setSelectedRental(id)}
          />
        </div>
      )}

      <RentalDrawer rentalId={selectedRental} onClose={() => setSelectedRental(null)} onAsk={ask} />

      <Drawer open={!!selected} title={selected ? `${selected.car_id} status` : "Status"} onClose={() => setSelected(null)}>
        {selected && (
          <div className="space-y-3 text-sm">
            <StatusBadge status={selected.status} board />
            <div className="text-xs text-mute">
              {selected.driver_name || selected.detailer_name || "Unassigned"} · {selected.location}
              {selected.location_note ? ` (${selected.location_note})` : ""}
            </div>
            {selected.status === "in_use" && (
              <div className="rounded-md bg-canvas p-3 hairline">
                <div className="text-[11px] uppercase tracking-wide text-faint">Live telemetry</div>
                <div className="tabular mt-1 text-lg">
                  {selected.speed_kmh === 0 ? "0 km/h · Stopped" : `${selected.speed_kmh} km/h`}
                </div>
                <div className="text-xs text-mute">
                  {selected.location} · Updated {formatTime(selected.telemetry_updated_at)}
                </div>
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              {selected.status === "idle" && (
                <>
                  <button className="rounded-md border border-white/10 px-2 py-1 text-xs" onClick={() => setAssignOpen(true)}>
                    Assign driver
                  </button>
                  <button className="rounded-md border border-white/10 px-2 py-1 text-xs" onClick={() => setSendOpen(true)}>
                    Send to detailer
                  </button>
                </>
              )}
              {selected.status === "in_use" && (
                <button
                  className="rounded-md border border-white/10 px-2 py-1 text-xs"
                  onClick={async () => {
                    await api.returnCar(selected.car_id);
                    showToast(`${selected.car_id} returned to idle`);
                    await refresh();
                    setSelected(null);
                  }}
                >
                  Return car
                </button>
              )}
            </div>
            <div>
              <div className="mb-2 text-[11px] uppercase tracking-wide text-faint">Status history</div>
              <ul className="space-y-2">
                {history.map((h, i) => (
                  <li key={i} className="rounded-md bg-canvas p-2 text-xs hairline">
                    <div className="tabular text-mute">{formatTime(h.at)}</div>
                    <div>
                      {h.from_status || "—"} → {h.to_status}
                    </div>
                    <div className="text-faint">
                      {h.trigger} · {sourceLabel(h.source)}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </Drawer>

      <Modal open={sendOpen} title="Send to detailer" onClose={() => setSendOpen(false)}>
        <select className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm" value={detailerId} onChange={(e) => setDetailerId(e.target.value)}>
          {detailers.map((d) => (
            <option key={d.detailer_id} value={d.detailer_id}>
              {d.display_name} · {d.role_label || d.role}
            </option>
          ))}
        </select>
        <ModalActions onCancel={() => setSendOpen(false)}>
          <button
            className="w-full rounded-md bg-white py-2 text-sm font-medium text-black transition hover:bg-neutral-200"
            onClick={async () => {
              if (!selected) return;
              await api.sendToDetailer(selected.car_id, detailerId, "Servicing");
              setSendOpen(false);
              setSelected(null);
              await refresh();
            }}
          >
            Create work order
          </button>
        </ModalActions>
      </Modal>

      <Modal open={assignOpen} title="Assign driver" onClose={() => setAssignOpen(false)}>
        <select className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm" value={driverId} onChange={(e) => setDriverId(e.target.value)}>
          {drivers
            .filter((d) => d.active && !d.assigned_car_id)
            .map((d) => (
              <option key={d.driver_id} value={d.driver_id}>
                {d.display_name}
              </option>
            ))}
        </select>
        <ModalActions onCancel={() => setAssignOpen(false)}>
          <button
            className="w-full rounded-md bg-white py-2 text-sm font-medium text-black transition hover:bg-neutral-200"
            onClick={async () => {
              if (!selected) return;
              await api.assignDriver(selected.car_id, driverId);
              setAssignOpen(false);
              setSelected(null);
              await refresh();
            }}
          >
            Assign
          </button>
        </ModalActions>
      </Modal>
    </div>
  );
}
