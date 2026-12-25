import { useEffect, useState } from "react";
import { api } from "../../api/client";
import type { Rental } from "../../api/types";
import { Modal, ModalActions } from "../../components/Modal";
import { formatDateTime, hkd } from "../../lib/format";
import { useFleet } from "../../store/FleetContext";
import { RentalDrawer } from "./RentalDrawer";

export function RentedCars({
  onAsk,
  openRentalId,
  onRentalClose,
}: {
  onAsk: (prompt: string) => void;
  openRentalId?: string | null;
  onRentalClose?: () => void;
}) {
  const { rentals, refresh, showToast } = useFleet();
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => {
    if (openRentalId) setSelected(openRentalId);
  }, [openRentalId]);
  const [createOpen, setCreateOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({
    owner_name: "",
    driver_name: "",
    plate: "",
    make: "Toyota",
    model: "Prius",
    year: "2022",
    colour: "White",
    starts_at: "2026-12-22T08:00",
    ends_at: "2026-12-29T20:00",
    rent_hkd: "4200",
  });

  const set = (key: keyof typeof form, value: string) => setForm((prev) => ({ ...prev, [key]: value }));

  return (
    <section className="space-y-3 px-4 pb-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-white">Rented cars</h2>
          <p className="text-[11px] text-faint">Cars and drivers rented from outside owners. These cars do not go to detailers.</p>
        </div>
        <button className="rounded-md bg-white px-3 py-1 text-xs font-medium text-black" onClick={() => setCreateOpen(true)}>
          Start rental
        </button>
      </div>
      <div className="overflow-hidden rounded-[8px] bg-surface hairline">
        <div className="min-w-[1100px] overflow-x-auto">
          <table className="w-full whitespace-nowrap text-left text-xs">
            <thead className="text-[11px] uppercase tracking-wide text-faint">
              <tr>
                {["Rental", "Owner", "Car", "Driver", "Start", "End", "Time", "Rent", "Fuel", "Tolls", "Driver revenue", "Share", "Margin", "Status"].map(
                  (h) => (
                    <th key={h} className="px-3 py-2 font-medium">
                      {h}
                    </th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {rentals.map((row: Rental) => (
                <tr key={row.rental_id} className="cursor-pointer border-t border-white/5 hover:bg-hover" onClick={() => setSelected(row.rental_id)}>
                  <td className="tabular px-3 py-2 text-white">{row.rental_id}</td>
                  <td className="px-3 py-2">{row.owner_name}</td>
                  <td className="px-3 py-2">
                    {row.plate} · {row.make} {row.model}
                  </td>
                  <td className="px-3 py-2">{row.driver_name}</td>
                  <td className="tabular px-3 py-2 text-mute">{formatDateTime(row.starts_at)}</td>
                  <td className="tabular px-3 py-2 text-mute">{formatDateTime(row.ended_at || row.ends_at)}</td>
                  <td className="px-3 py-2 text-mute">{row.time_left_label}</td>
                  <td className="tabular px-3 py-2">{hkd(row.rent_hkd)}</td>
                  <td className="tabular px-3 py-2 text-mute">{hkd(row.fuel)}</td>
                  <td className="tabular px-3 py-2 text-mute">{hkd(row.tolls)}</td>
                  <td className="tabular px-3 py-2">{hkd(row.driver_revenue)}</td>
                  <td className="tabular px-3 py-2">{hkd(row.company_share)}</td>
                  <td className={`tabular px-3 py-2 ${row.margin < 0 ? "text-mute" : "font-semibold text-white"}`}>{hkd(row.margin)}</td>
                  <td className="px-3 py-2">
                    <span className="rounded border border-white/15 bg-white/[0.06] px-1.5 py-0.5 text-[10px] font-medium text-white">
                      {row.status_label}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <RentalDrawer
        rentalId={selected}
        onClose={() => {
          setSelected(null);
          onRentalClose?.();
        }}
        onAsk={onAsk}
      />
      <Modal open={createOpen} title="Start rental" onClose={() => setCreateOpen(false)}>
        {error && <div className="mb-2 text-xs text-mute">{error}</div>}
        {(
          [
            ["owner_name", "Owner"],
            ["driver_name", "Driver"],
            ["plate", "Plate"],
            ["make", "Make"],
            ["model", "Model"],
            ["year", "Year"],
            ["colour", "Colour"],
            ["rent_hkd", "Rent HKD"],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="mb-2 block text-xs text-mute">
            {label}
            <input
              className="mt-1 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm text-white"
              value={form[key]}
              onChange={(e) => set(key, e.target.value)}
            />
          </label>
        ))}
        <label className="mb-2 block text-xs text-mute">
          Start
          <input
            type="datetime-local"
            className="mt-1 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm text-white"
            value={form.starts_at}
            onChange={(e) => set("starts_at", e.target.value)}
          />
        </label>
        <label className="mb-3 block text-xs text-mute">
          End
          <input
            type="datetime-local"
            className="mt-1 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm text-white"
            value={form.ends_at}
            onChange={(e) => set("ends_at", e.target.value)}
          />
        </label>
        <ModalActions onCancel={() => setCreateOpen(false)}>
          <button
            className="w-full rounded-md bg-white py-2 text-sm font-medium text-black"
            onClick={async () => {
              setError(null);
              try {
                const res = await api.createRental({
                  owner_name: form.owner_name,
                  driver_name: form.driver_name,
                  plate: form.plate,
                  make: form.make,
                  model: form.model,
                  year: Number(form.year) || undefined,
                  colour: form.colour,
                  starts_at: `${form.starts_at}:00+08:00`,
                  ends_at: `${form.ends_at}:00+08:00`,
                  rent_hkd: Number(form.rent_hkd),
                });
                setCreateOpen(false);
                await refresh();
                showToast(`${res.rental.rental_id} started`);
                setSelected(res.rental.rental_id);
              } catch (err) {
                setError(err instanceof Error ? err.message : "Could not start rental");
              }
            }}
          >
            Save rental
          </button>
        </ModalActions>
      </Modal>
    </section>
  );
}
