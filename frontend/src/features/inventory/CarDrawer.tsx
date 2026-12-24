import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { api } from "../../api/client";
import { L9Mark } from "../../components/L9Mark";
import type { Car, StatusHistory, WorkOrder } from "../../api/types";
import { Drawer } from "../../components/Drawer";
import { MarkdownContent } from "../../components/MarkdownContent";
import { StatusBadge } from "../../components/StatusBadge";
import { formatDate, formatTime, km, sourceLabel } from "../../lib/format";

export function CarDrawer({
  carId,
  onClose,
  onAsk,
}: {
  carId: string | null;
  onClose: () => void;
  onAsk: (prompt: string) => void;
}) {
  const [car, setCar] = useState<Car | null>(null);
  const [history, setHistory] = useState<StatusHistory[]>([]);
  const [wo, setWo] = useState<WorkOrder | null>(null);
  const [description, setDescription] = useState("");
  const [descError, setDescError] = useState<string | null>(null);
  const [loadingDesc, setLoadingDesc] = useState(false);

  const loadDescription = async (id: string) => {
    setLoadingDesc(true);
    setDescError(null);
    try {
      const res = await api.carDescription({ car_id: id, selected_car_id: id });
      setDescription(res.description);
    } catch (err) {
      setDescription("");
      setDescError(err instanceof Error ? err.message : "AI agent unavailable");
    } finally {
      setLoadingDesc(false);
    }
  };

  useEffect(() => {
    if (!carId) return;
    api.car(carId).then((res) => {
      setCar(res.car);
      setHistory(res.status_history);
      setWo(res.work_order);
    });
    loadDescription(carId).catch(() => undefined);
  }, [carId]);

  return (
    <Drawer open={!!carId} title={car ? `${car.car_id} · ${car.plate}` : "Car"} onClose={onClose} wide>
      {!car && <div className="skeleton h-24 rounded-md" />}
      {car && (
        <div className="space-y-4 text-sm">
          <div className="flex items-center justify-between">
            <StatusBadge status={car.status} />
            <button
              className="inline-flex items-center gap-1.5 rounded-md bg-white px-2.5 py-1 text-xs font-medium text-black transition hover:bg-neutral-200"
              onClick={() => onAsk(`Describe ${car.car_id}`)}
            >
              <L9Mark size={14} inverted />
              Ask Lucky9 Agent
            </button>
          </div>
          <dl className="grid grid-cols-2 gap-2 text-xs">
            {[
              ["Make / model", `${car.make} ${car.model}`],
              ["Year / colour", `${car.year} · ${car.colour}`],
              ["Odometer", km(car.odometer_km)],
              ["Assignee", car.assignee || "—"],
              ["Location", car.location],
              ["Speed", car.status === "in_use" ? `${car.speed_kmh ?? 0} km/h` : "—"],
              ["Last cleaned", formatDate(car.last_cleaned_at)],
              ["Next clean due", formatDate(car.next_clean_due)],
              ["Last serviced", formatDate(car.last_serviced_at)],
              ["Next service due", formatDate(car.next_service_due)],
            ].map(([k, v]) => (
              <div key={k} className="rounded-md bg-canvas p-2.5 hairline">
                <div className="text-[10px] uppercase tracking-wide text-faint">{k}</div>
                <div className="tabular mt-0.5 text-white">{v}</div>
              </div>
            ))}
          </dl>
          {wo && (
            <div className="rounded-md bg-canvas p-3 hairline">
              <div className="text-[11px] uppercase tracking-wide text-faint">Work order {wo.work_order_id}</div>
              <div className="mt-1 text-xs text-white">
                {wo.detailer_name} · {wo.progress_label} tasks
              </div>
            </div>
          )}
          <div className="rounded-lg bg-canvas p-3 hairline">
            <div className="mb-2 flex items-center justify-between">
              <div className="inline-flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-mute">
                <L9Mark size={14} />
                Lucky9 Agent description
              </div>
              <button
                className="inline-flex items-center gap-1 rounded border border-white/12 bg-white/[0.04] px-2 py-0.5 text-[11px] text-mute transition hover:text-white"
                onClick={() => loadDescription(car.car_id)}
                disabled={loadingDesc}
              >
                <RefreshCw size={10} className={loadingDesc ? "animate-spin" : ""} />
                Refresh
              </button>
            </div>
            {loadingDesc && <div className="skeleton h-16 rounded-md" />}
            {descError && (
              <div className="rounded-md border border-white/15 bg-white/[0.04] p-2 text-xs text-mute">
                {descError}{" "}
                <button className="font-medium text-white underline" onClick={() => loadDescription(car.car_id)}>
                  Retry
                </button>
              </div>
            )}
            {!loadingDesc && !descError && <MarkdownContent content={description} compact />}
          </div>
          <div>
            <div className="mb-2 text-[11px] uppercase tracking-wide text-faint">Status timeline</div>
            <ul className="space-y-2">
              {history.map((h, i) => (
                <li key={i} className="rounded-md bg-canvas p-2.5 text-xs hairline">
                  <div className="tabular text-mute">{formatTime(h.at)}</div>
                  <div className="text-white">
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
  );
}
