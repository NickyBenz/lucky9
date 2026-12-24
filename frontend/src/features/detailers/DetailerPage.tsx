import { useState } from "react";
import { api, photoUrl } from "../../api/client";
import type { WorkOrder } from "../../api/types";
import { Drawer } from "../../components/Drawer";
import { Modal } from "../../components/Modal";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ChartCard, CHART_TOOLTIP } from "../../components/charts";
import { formatTime } from "../../lib/format";
import { useFleet } from "../../store/FleetContext";

const PROMPTS = ["Interior after vacuum", "Exterior — front and rear", "Dashboard and odometer", "Boot/trunk", "Damage close-up"];

export function DetailerPage() {
  const { workOrders, allCars: cars, detailers, refresh, showToast } = useFleet();
  const [selected, setSelected] = useState<WorkOrder | null>(null);
  const [sendOpen, setSendOpen] = useState(false);
  const [photoOpen, setPhotoOpen] = useState(false);
  const [lightbox, setLightbox] = useState<string | null>(null);
  const [idleCar, setIdleCar] = useState("L9-006");
  const [detailerId, setDetailerId] = useState("DET-01");
  const [prompt, setPrompt] = useState(PROMPTS[0]);

  const openOrders = workOrders.filter((w) => w.status === "open");
  const idleCars = cars.filter((c) => c.status === "idle");

  const openWo = async (wo: WorkOrder) => {
    const res = await api.workOrder(wo.work_order_id);
    setSelected(res.work_order);
  };

  return (
    <div className="p-4">
      <div className="mb-4 flex flex-wrap gap-2">
        <button className="rounded-md bg-white px-3 py-1.5 text-xs font-medium text-black transition hover:bg-neutral-200" onClick={() => setSendOpen(true)}>
          Send to detailer
        </button>
        <button
          className="rounded-md border border-white/12 px-3 py-1.5 text-xs text-ink transition hover:bg-hover"
          onClick={async () => {
            await api.simulateRandomPhoto();
            showToast("Random photo check requested");
            await refresh();
          }}
        >
          Random photo check
        </button>
      </div>
      <div className="mb-4 grid grid-cols-1 gap-3 xl:grid-cols-2">
        <ChartCard title="Checklist progress" note="Tasks done and remaining">
          <div className="h-44">
            <ResponsiveContainer>
              <BarChart
                data={openOrders.map((wo) => ({
                  name: wo.car_id,
                  done: wo.tasks_completed,
                  left: Math.max(wo.tasks_total - wo.tasks_completed, 0),
                }))}
              >
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={11} />
                <YAxis allowDecimals={false} stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                <Bar dataKey="done" name="Done" stackId="tasks" fill="#FFFFFF" />
                <Bar dataKey="left" name="Remaining" stackId="tasks" fill="#525252" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
        <ChartCard title="Photo evidence">
          <div className="h-44">
            <ResponsiveContainer>
              <BarChart
                data={openOrders.map((wo) => ({
                  name: wo.car_id,
                  pending: wo.pending_photo_count,
                  uploaded: wo.uploaded_photo_count,
                }))}
              >
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={11} />
                <YAxis allowDecimals={false} stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                <Bar dataKey="uploaded" name="Uploaded" fill="#FFFFFF" radius={[3, 3, 0, 0]} />
                <Bar dataKey="pending" name="Pending" fill="#525252" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {openOrders.map((wo) => (
          <button key={wo.work_order_id} className="rounded-[8px] bg-surface p-4 text-left hairline hover:bg-hover" onClick={() => openWo(wo)}>
            <div className="flex items-center justify-between text-xs">
              <span className="tabular">{wo.work_order_id}</span>
              <span className="text-mute">{wo.detailer_name}</span>
            </div>
            <div className="mt-2 text-sm">
              {wo.car_id} · {wo.plate}
            </div>
            <div className="text-xs text-mute">
              {wo.make} {wo.model} · {wo.reason}
            </div>
            <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-canvas">
              <div className="h-full bg-white transition-all" style={{ width: `${(wo.tasks_completed / Math.max(wo.tasks_total, 1)) * 100}%` }} />
            </div>
            <div className="mt-2 flex items-center justify-between text-[11px] text-mute">
              <span className="tabular">{wo.progress_label}</span>
              {wo.pending_photo_count > 0 && (
                <span className="rounded border border-white/20 bg-white/[0.08] px-1.5 py-0.5 text-[10px] font-medium text-white">
                  {wo.pending_photo_count} photo pending
                </span>
              )}
            </div>
          </button>
        ))}
      </div>

      <Drawer open={!!selected} title={selected ? `${selected.work_order_id} · ${selected.car_id}` : "Work order"} onClose={() => setSelected(null)} wide>
        {selected && (
          <div className="space-y-4 text-sm">
            <div className="text-xs text-mute">
              {selected.detailer_name} · {selected.reason} · {selected.progress_label}
            </div>
            <ul className="space-y-1.5">
              {selected.tasks.map((task) => (
                <li key={task.task_id} className="flex items-center gap-2 rounded-md bg-canvas px-2 py-1.5 text-xs hairline">
                  <input type="checkbox" checked={task.completed} readOnly />
                  <span className={task.completed ? "text-mute line-through" : ""}>{task.title}</span>
                </li>
              ))}
            </ul>
            <button className="rounded-md border border-white/10 px-2 py-1 text-xs" onClick={() => setPhotoOpen(true)}>
              Request photo evidence
            </button>
            <div>
              <div className="mb-2 text-[11px] uppercase tracking-wide text-faint">Photo evidence</div>
              <div className="grid grid-cols-2 gap-2">
                {selected.photo_requests.map((pr) => (
                  <div key={pr.request_id} className="rounded-md bg-canvas p-2 hairline">
                    <div className="text-xs">{pr.prompt}</div>
                    <div className="text-[11px] text-faint">
                      {pr.requested_by === "simulated_random" ? "Requested at random" : "Requested by admin"} · {pr.status}
                    </div>
                    {pr.image_ref && (
                      <button className="mt-2" onClick={() => setLightbox(photoUrl(pr.image_ref))}>
                        <img src={photoUrl(pr.image_ref)} alt={pr.prompt} className="h-24 w-full rounded-md object-cover hairline" />
                      </button>
                    )}
                    {pr.uploaded_at && <div className="mt-1 text-[11px] text-mute">{formatTime(pr.uploaded_at)}</div>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Drawer>

      <Modal open={sendOpen} title="Send idle car to detailer" onClose={() => setSendOpen(false)}>
        <select className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm" value={idleCar} onChange={(e) => setIdleCar(e.target.value)}>
          {idleCars.map((c) => (
            <option key={c.car_id} value={c.car_id}>
              {c.car_id} · {c.plate}
            </option>
          ))}
        </select>
        <select className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm" value={detailerId} onChange={(e) => setDetailerId(e.target.value)}>
          {detailers.map((d) => (
            <option key={d.detailer_id} value={d.detailer_id}>
              {d.display_name}
            </option>
          ))}
        </select>
        <button
          className="w-full rounded-md bg-white py-2 text-sm font-medium text-black transition hover:bg-neutral-200"
          onClick={async () => {
            await api.sendToDetailer(idleCar, detailerId, "Weekly clean");
            setSendOpen(false);
            await refresh();
          }}
        >
          Send to detailer
        </button>
      </Modal>

      <Modal open={photoOpen} title="Request photo evidence" onClose={() => setPhotoOpen(false)}>
        <select className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm" value={prompt} onChange={(e) => setPrompt(e.target.value)}>
          {PROMPTS.map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
        <button
          className="w-full rounded-md bg-white py-2 text-sm font-medium text-black transition hover:bg-neutral-200"
          onClick={async () => {
            if (!selected) return;
            await api.requestPhoto(selected.work_order_id, prompt);
            setPhotoOpen(false);
            const res = await api.workOrder(selected.work_order_id);
            setSelected(res.work_order);
            await refresh();
          }}
        >
          Send request
        </button>
      </Modal>

      {lightbox && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-8" onClick={() => setLightbox(null)}>
          <img src={lightbox} alt="Photo evidence" className="max-h-full max-w-full rounded-md hairline" />
        </div>
      )}
    </div>
  );
}
