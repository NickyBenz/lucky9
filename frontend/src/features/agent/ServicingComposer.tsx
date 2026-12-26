import { useEffect, useMemo, useState } from "react";
import type { Car, Detailer } from "../../api/types";

function defaultTasks(detailer: Detailer | undefined) {
  const tasks = detailer?.default_tasks?.filter(Boolean) || [];
  return tasks.length ? [...tasks] : [""];
}

export function wantsServicingPicker(text: string) {
  const value = text.toLowerCase();
  const asksToSend = /(send|put|move).*(servic|detail)/.test(value) || value.includes("send a car");
  const namedCar = /l9-\d{3}/i.test(text) || /lx\s*\d+/i.test(text);
  return asksToSend && !namedCar;
}

export function ServicingComposer({
  cars,
  detailers,
  busy,
  onCancel,
  onSend,
}: {
  cars: Car[];
  detailers: Detailer[];
  busy: boolean;
  onCancel: () => void;
  onSend: (prompt: string) => void;
}) {
  const idleCars = useMemo(() => cars.filter((car) => car.status === "idle"), [cars]);
  const [carId, setCarId] = useState(idleCars[0]?.car_id || "");
  const [detailerId, setDetailerId] = useState(detailers[0]?.detailer_id || "");
  const selectedDetailer = detailers.find((detailer) => detailer.detailer_id === detailerId);
  const [tasks, setTasks] = useState<string[]>(defaultTasks(selectedDetailer));

  useEffect(() => {
    if (!idleCars.some((car) => car.car_id === carId)) setCarId(idleCars[0]?.car_id || "");
  }, [carId, idleCars]);

  useEffect(() => {
    if (!detailers.some((detailer) => detailer.detailer_id === detailerId)) {
      setDetailerId(detailers[0]?.detailer_id || "");
    }
  }, [detailerId, detailers]);

  const chooseDetailer = (nextId: string) => {
    const next = detailers.find((detailer) => detailer.detailer_id === nextId);
    setDetailerId(nextId);
    setTasks(defaultTasks(next));
  };

  const readyTasks = tasks.map((task) => task.trim()).filter(Boolean);
  const canSend = Boolean(carId && selectedDetailer && readyTasks.length > 0 && !busy);

  return (
    <div className="mb-2 rounded-xl border border-white/15 bg-[#161616] p-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-xs font-medium text-white">Send a car to servicing</div>
          <div className="mt-0.5 text-[11px] text-mute">Pick an idle car, the staff member, and the task list.</div>
        </div>
        <button type="button" className="text-[11px] text-mute hover:text-white" onClick={onCancel}>
          Cancel
        </button>
      </div>

      <div className="mt-3">
        <div className="text-[10.5px] font-medium uppercase tracking-wider text-faint">Idle cars</div>
        {idleCars.length === 0 ? (
          <div className="mt-1.5 text-xs text-mute">No idle cars are available to send.</div>
        ) : (
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {idleCars.map((car) => (
              <button
                key={car.car_id}
                type="button"
                onClick={() => setCarId(car.car_id)}
                className={`rounded-md border px-2 py-1 text-[11px] ${
                  car.car_id === carId ? "border-white bg-white text-black" : "border-white/12 text-white hover:bg-white/[0.06]"
                }`}
              >
                {car.car_id} · {car.plate}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="mt-3">
        <div className="text-[10.5px] font-medium uppercase tracking-wider text-faint">Servicing staff</div>
        <div className="mt-1.5 flex flex-wrap gap-1.5">
          {detailers.map((detailer) => (
            <button
              key={detailer.detailer_id}
              type="button"
              onClick={() => chooseDetailer(detailer.detailer_id)}
              className={`rounded-md border px-2 py-1 text-[11px] ${
                detailer.detailer_id === detailerId ? "border-white bg-white text-black" : "border-white/12 text-white hover:bg-white/[0.06]"
              }`}
            >
              {detailer.display_name} · {detailer.role_label || detailer.role || "Staff"}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-3">
        <div className="text-[10.5px] font-medium uppercase tracking-wider text-faint">Tasks</div>
        <div className="mt-1.5 space-y-1.5">
          {tasks.map((task, index) => (
            <div key={index} className="flex gap-1.5">
              <input
                className="min-w-0 flex-1 rounded-md border border-white/10 bg-[#0D0D0D] px-2 py-1.5 text-xs text-white outline-none placeholder:text-faint"
                value={task}
                placeholder="Task"
                onChange={(e) => setTasks((current) => current.map((item, i) => (i === index ? e.target.value : item)))}
              />
              <button
                type="button"
                className="rounded-md border border-white/12 px-2 text-[11px] text-mute hover:text-white"
                aria-label={`Remove ${task || "task"}`}
                onClick={() => setTasks((current) => (current.length === 1 ? [""] : current.filter((_, i) => i !== index)))}
              >
                Remove
              </button>
            </div>
          ))}
        </div>
        <button
          type="button"
          className="mt-1.5 rounded-md border border-white/12 px-2 py-1 text-[11px] text-white hover:bg-white/[0.06]"
          onClick={() => setTasks((current) => [...current, ""])}
        >
          Add task
        </button>
      </div>

      <button
        type="button"
        disabled={!canSend}
        className="mt-3 w-full rounded-md bg-white py-1.5 text-xs font-medium text-black disabled:bg-white/10 disabled:text-white/30"
        onClick={() => {
          if (!selectedDetailer) return;
          const reason = selectedDetailer.role === "repairman" ? "Repair" : "Clean";
          onSend(`Send ${carId} to ${selectedDetailer.display_name} for ${reason} with tasks: ${readyTasks.join("; ")}`);
        }}
      >
        Send to servicing
      </button>
    </div>
  );
}
