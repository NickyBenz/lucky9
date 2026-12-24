import { useEffect, useState } from "react";
import { api } from "../../api/client";
import { L9Mark } from "../../components/L9Mark";
import type { Rental, RentalEntryKind } from "../../api/types";
import { Drawer } from "../../components/Drawer";
import { Modal, ModalActions } from "../../components/Modal";
import { formatDate, formatDateTime, hkd, pct, rentalEntryLabel } from "../../lib/format";
import { useFleet } from "../../store/FleetContext";

const KINDS: Array<{ id: RentalEntryKind; label: string }> = [
  { id: "revenue", label: "Driver revenue" },
  { id: "fuel", label: "Fuel" },
  { id: "tolls", label: "Tolls" },
  { id: "cost", label: "Other cost" },
];

export function RentalDrawer({
  rentalId,
  onClose,
  onAsk,
}: {
  rentalId: string | null;
  onClose: () => void;
  onAsk: (prompt: string) => void;
}) {
  const { refresh, showToast } = useFleet();
  const [rental, setRental] = useState<Rental | null>(null);
  const [entryOpen, setEntryOpen] = useState(false);
  const [extendOpen, setExtendOpen] = useState(false);
  const [kind, setKind] = useState<RentalEntryKind>("revenue");
  const [amount, setAmount] = useState("1000");
  const [note, setNote] = useState("");
  const [endsAt, setEndsAt] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = async (id: string) => {
    const res = await api.rental(id);
    setRental(res.rental);
    setEndsAt(res.rental.ends_at.slice(0, 16));
  };

  useEffect(() => {
    if (!rentalId) {
      setRental(null);
      return;
    }
    load(rentalId).catch(() => setRental(null));
  }, [rentalId]);

  const run = async (fn: () => Promise<unknown>, ok: string) => {
    setError(null);
    try {
      await fn();
      if (rentalId) await load(rentalId);
      await refresh();
      showToast(ok);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    }
  };

  return (
    <>
      <Drawer open={!!rentalId} title={rental ? `${rental.rental_id} · ${rental.plate}` : "Rental"} onClose={onClose} wide>
        {!rental && <div className="skeleton h-24 rounded-md" />}
        {rental && (
          <div className="space-y-4 text-sm">
            <div className="flex items-center justify-between gap-2">
              <span className="rounded-md border border-white/15 bg-white/[0.06] px-2 py-0.5 text-[11px] font-medium text-white">
                {rental.status_label} · Rented
              </span>
              <button
                className="inline-flex items-center gap-1.5 rounded-md bg-white px-2.5 py-1 text-xs font-medium text-black transition hover:bg-neutral-200"
                onClick={() => onAsk(`Break down ${rental.rental_id} margin, rent, fuel and tolls`)}
              >
                <L9Mark size={14} inverted />
                Ask Lucky9 Agent
              </button>
            </div>
            {error && <div className="rounded-md border border-white/15 bg-white/[0.04] p-2 text-xs text-mute">{error}</div>}
            <dl className="grid grid-cols-2 gap-2 text-xs">
              {[
                ["Owner", rental.owner_name],
                ["Driver", rental.driver_name],
                ["Car", `${rental.make} ${rental.model}${rental.year ? ` · ${rental.year}` : ""}`],
                ["Time", rental.time_left_label],
                ["Start", formatDateTime(rental.starts_at)],
                ["End", formatDateTime(rental.ended_at || rental.ends_at)],
                ["Location", rental.location_live ? `${rental.location} · ${rental.speed_kmh ?? 0} km/h` : rental.location],
                ["Driver revenue", hkd(rental.driver_revenue)],
                ["Lucky9 share", hkd(rental.company_share)],
                ["Rent", hkd(rental.rent_hkd)],
                ["Fuel", hkd(rental.fuel)],
                ["Tolls", hkd(rental.tolls)],
                ["Other costs", hkd(rental.other_costs)],
                ["Margin", `${hkd(rental.margin)} · ${pct(rental.margin_pct)}`],
              ].map(([k, v]) => (
                <div key={k} className="rounded-md bg-canvas p-2.5 hairline">
                  <div className="text-[10px] uppercase tracking-wide text-faint">{k}</div>
                  <div className="tabular mt-0.5 text-white">{v}</div>
                </div>
              ))}
            </dl>
            {rental.status !== "ended" && rental.revenue_still_needed ? (
              <p className="text-xs text-mute">
                Needs {hkd(rental.revenue_still_needed)} more driver revenue to cover rent, fuel, tolls and other costs.
              </p>
            ) : null}
            <p className="text-[11px] text-faint">{rental.company_share_note}</p>
            {rental.status !== "ended" && (
              <div className="flex flex-wrap gap-2">
                <button className="rounded-md bg-white px-2.5 py-1 text-xs font-medium text-black" onClick={() => setEntryOpen(true)}>
                  Log entry
                </button>
                <button className="rounded-md border border-white/12 px-2.5 py-1 text-xs text-white" onClick={() => setExtendOpen(true)}>
                  Extend
                </button>
                <button
                  className="rounded-md border border-white/12 px-2.5 py-1 text-xs text-white"
                  onClick={() => run(() => api.updateRental(rental.rental_id, { end: true }), `${rental.rental_id} ended`)}
                >
                  End rental
                </button>
              </div>
            )}
            <div>
              <div className="mb-2 text-[11px] uppercase tracking-wide text-faint">Revenue and cost log</div>
              {rental.entries.length === 0 && <div className="text-xs text-mute">No entries yet.</div>}
              <ul className="space-y-2">
                {rental.entries.map((entry) => (
                  <li key={entry.entry_id} className="flex items-start justify-between gap-2 rounded-md bg-canvas p-2.5 text-xs hairline">
                    <div>
                      <div className="text-white">
                        {rentalEntryLabel(entry.kind)} · {hkd(entry.amount_hkd)}
                      </div>
                      <div className="text-faint">
                        {formatDate(entry.date)}
                        {entry.note ? ` · ${entry.note}` : ""}
                      </div>
                    </div>
                    {rental.status !== "ended" && (
                      <button
                        className="text-[11px] text-mute underline underline-offset-2 hover:text-white"
                        onClick={() =>
                          run(() => api.deleteRentalEntry(rental.rental_id, entry.entry_id), `Removed ${entry.entry_id}`)
                        }
                      >
                        Remove
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </Drawer>

      <Modal open={entryOpen} title="Log rental entry" onClose={() => setEntryOpen(false)}>
        <select
          className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
          value={kind}
          onChange={(e) => setKind(e.target.value as RentalEntryKind)}
        >
          {KINDS.map((item) => (
            <option key={item.id} value={item.id}>
              {item.label}
            </option>
          ))}
        </select>
        <input
          className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="Amount HKD"
        />
        <input
          className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Note"
        />
        <ModalActions onCancel={() => setEntryOpen(false)}>
          <button
            className="w-full rounded-md bg-white py-2 text-sm font-medium text-black"
            onClick={async () => {
              if (!rental) return;
              await run(
                () => api.logRentalEntry(rental.rental_id, { kind, amount_hkd: Number(amount), note: note || undefined }),
                `Logged ${rentalEntryLabel(kind).toLowerCase()} on ${rental.rental_id}`,
              );
              setEntryOpen(false);
              setNote("");
            }}
          >
            Save entry
          </button>
        </ModalActions>
      </Modal>

      <Modal open={extendOpen} title="Extend rental" onClose={() => setExtendOpen(false)}>
        <input
          type="datetime-local"
          className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
          value={endsAt}
          onChange={(e) => setEndsAt(e.target.value)}
        />
        <ModalActions onCancel={() => setExtendOpen(false)}>
          <button
            className="w-full rounded-md bg-white py-2 text-sm font-medium text-black"
            onClick={async () => {
              if (!rental) return;
              await run(() => api.updateRental(rental.rental_id, { ends_at: `${endsAt}:00+08:00` }), `${rental.rental_id} extended`);
              setExtendOpen(false);
            }}
          >
            Save new end time
          </button>
        </ModalActions>
      </Modal>
    </>
  );
}
