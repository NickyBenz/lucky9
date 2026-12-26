import { useEffect, useMemo, useState } from "react";
import { api, photoUrl } from "../../api/client";
import type { Detailer, Task, WorkOrder } from "../../api/types";
import { ChartCard, DonutChart } from "../../components/charts";
import { Modal, ModalActions } from "../../components/Modal";
import { useFleet } from "../../store/FleetContext";

function defaultTasks(detailer: Detailer | undefined) {
  const tasks = detailer?.default_tasks?.filter(Boolean) || [];
  return tasks.length ? [...tasks] : [""];
}

function taskPhotos(order: WorkOrder, taskId: string) {
  return order.photo_requests.filter((photo) => photo.task_id === taskId);
}

function staffLabel(detailer: Detailer) {
  return `${detailer.display_name} · ${detailer.role_label || detailer.role || "Servicing"}`;
}

export function DetailerPage() {
  const { workOrders, allCars: cars, detailers, refresh, showToast } = useFleet();
  const [sendOpen, setSendOpen] = useState(false);
  const [idleCar, setIdleCar] = useState("L9-006");
  const [detailerId, setDetailerId] = useState("DET-01");
  const [taskList, setTaskList] = useState(["Wipe the windows", "Clean the seats"]);
  const [error, setError] = useState<string | null>(null);
  const [lightbox, setLightbox] = useState<string | null>(null);
  const [addingFor, setAddingFor] = useState<string | null>(null);
  const [newTask, setNewTask] = useState("");
  const [staffOpen, setStaffOpen] = useState(false);
  const [staffName, setStaffName] = useState("");
  const [staffRole, setStaffRole] = useState("Cleaner");
  const [reviewFor, setReviewFor] = useState<string | null>(null);
  const [reviewMode, setReviewMode] = useState<"sign" | "reject">("sign");
  const [reviewNote, setReviewNote] = useState("");

  const openOrders = workOrders.filter((order) => order.status === "open");
  const photosWaiting = openOrders.filter((order) => order.pending_photo_count > 0).length;
  const photosUploaded = openOrders.filter((order) => order.uploaded_photo_count > 0 && order.pending_photo_count === 0).length;
  const photosNone = Math.max(openOrders.length - photosWaiting - photosUploaded, 0);
  const idleCars = cars.filter((car) => car.status === "idle");
  const selectedDetailer = detailers.find((detailer) => detailer.detailer_id === detailerId) || detailers[0];

  useEffect(() => {
    if (detailers.length && !detailers.some((detailer) => detailer.detailer_id === detailerId)) {
      setDetailerId(detailers[0].detailer_id);
    }
  }, [detailers, detailerId]);

  const groups = useMemo(
    () =>
      detailers.map((detailer) => ({
        detailer,
        orders: openOrders.filter((order) => order.detailer_id === detailer.detailer_id),
      })),
    [detailers, openOrders],
  );

  const run = async (fn: () => Promise<unknown>, ok: string) => {
    setError(null);
    try {
      await fn();
      await refresh();
      showToast(ok);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    }
  };

  return (
    <div className="space-y-4 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <div>
          <h1 className="text-sm font-semibold text-white">Servicing</h1>
          <p className="text-[11px] text-faint">Cars stay here while they are being worked on and while they wait for review.</p>
        </div>
        <button
          className="ml-auto rounded-md bg-white px-3 py-1.5 text-xs font-medium text-black"
          onClick={() => {
            setTaskList(defaultTasks(selectedDetailer));
            setSendOpen(true);
          }}
        >
          Send to servicing
        </button>
        <button
          className="rounded-md border border-white/12 px-3 py-1.5 text-xs text-ink"
          onClick={() => run(() => api.simulateRandomPhoto(), "Random photo check requested")}
        >
          Random photo check
        </button>
        <button className="rounded-md border border-white/12 px-3 py-1.5 text-xs text-ink" onClick={() => setStaffOpen(true)}>
          Add staff
        </button>
      </div>
      {error && <div className="rounded-md border border-white/15 bg-white/[0.04] p-2 text-xs text-mute">{error}</div>}

      <ChartCard title="Photo evidence" note={`${openOrders.length} cars in workshop`}>
        <DonutChart
          data={[
            { name: "Waiting for upload", value: photosWaiting, fill: "#FFFFFF" },
            { name: "Uploaded", value: photosUploaded, fill: "#A3A3A3" },
            { name: "No photo request", value: photosNone, fill: "#525252" },
          ]}
          center={String(photosWaiting)}
          caption="Waiting"
        />
      </ChartCard>

      {groups.map(({ detailer, orders }) => (
        <section key={detailer.detailer_id} className="rounded-[8px] bg-surface hairline">
          <header className="flex items-center justify-between gap-2 border-b border-white/10 px-3 py-2">
            <div>
              <div className="text-sm font-medium text-white">{detailer.display_name}</div>
              <div className="text-[11px] text-faint">{detailer.role_label || detailer.role}</div>
            </div>
            <div className="flex items-center gap-2">
              <div className="text-[11px] text-faint">{orders.length} cars</div>
              <button
                className="rounded-md border border-white/12 px-2.5 py-1.5 text-xs text-ink hover:bg-white/[0.04]"
                onClick={() => run(() => api.removeDetailer(detailer.detailer_id), `${detailer.display_name} removed`)}
              >
                Remove
              </button>
            </div>
          </header>
          {orders.length === 0 && <div className="px-3 py-4 text-xs text-mute">No cars with {detailer.display_name}.</div>}
          <div className="space-y-3 p-3">
            {orders.map((order) => {
              const pending = order.car_status === "pending";
              return (
              <article key={order.work_order_id} className="rounded-md bg-canvas p-3 hairline">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="font-medium text-white">
                    {order.car_id} · {order.plate}
                  </div>
                  <div className="text-mute">
                    {order.make} {order.model} · {pending ? "Pending review" : `${order.progress_label} done`}
                  </div>
                </div>
                {order.reject_note && <div className="mt-2 text-[11px] text-mute">Last reject note: {order.reject_note}</div>}
                <ul className="mt-3 space-y-2">
                  {order.tasks.length === 0 && <li className="text-xs text-mute">No tasks on this car.</li>}
                  {order.tasks.map((task: Task) => {
                    const photos = taskPhotos(order, task.task_id);
                    const photoRequested = photos.some((photo) => photo.status === "pending");
                    const uploadedPhotos = photos.filter((photo) => photo.image_ref);
                    return (
                      <li key={task.task_id} className="rounded-md border border-white/10 p-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div>
                            <div className="text-xs text-white">{task.title}</div>
                            <div className="text-[11px] text-faint">{task.status_label || task.status}</div>
                          </div>
                          <div className="flex items-center gap-2">
                            {pending && (
                              <button
                                className="rounded-md border border-white/12 px-2 py-1 text-[11px] text-white disabled:cursor-default disabled:text-mute"
                                disabled={photoRequested}
                                onClick={() => run(() => api.requestPhoto(order.work_order_id, task.task_id, task.title), `Photo requested for ${task.title}`)}
                              >
                                {photoRequested ? "Photo requested" : "Request photo"}
                              </button>
                            )}
                            <button
                              className="rounded-md border border-white/12 px-2 py-1 text-[11px] text-white hover:bg-white/[0.04]"
                              aria-label={`Remove ${task.title}`}
                              onClick={() => run(() => api.removeTask(order.work_order_id, task.task_id), `Removed ${task.title}`)}
                            >
                              Remove
                            </button>
                          </div>
                        </div>
                        {uploadedPhotos.map((photo) => (
                          <button key={photo.request_id} className="mt-2 block" onClick={() => setLightbox(photoUrl(photo.image_ref))}>
                            <img src={photoUrl(photo.image_ref)} alt={photo.prompt} className="h-24 rounded-md object-cover hairline" />
                          </button>
                        ))}
                      </li>
                    );
                  })}
                </ul>
                {pending && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button
                      className="rounded-md bg-white px-2.5 py-1.5 text-xs font-medium text-black"
                      onClick={() => {
                        setReviewFor(order.work_order_id);
                        setReviewMode("sign");
                        setReviewNote("");
                      }}
                    >
                      Sign off
                    </button>
                    <button
                      className="rounded-md border border-white/12 px-2.5 py-1.5 text-xs text-ink"
                      onClick={() => {
                        setReviewFor(order.work_order_id);
                        setReviewMode("reject");
                        setReviewNote("");
                      }}
                    >
                      Reject
                    </button>
                  </div>
                )}
                {!pending && addingFor === order.work_order_id ? (
                  <div className="mt-2 flex gap-2">
                    <input
                      className="min-w-0 flex-1 rounded-md border border-white/10 bg-surface px-2 py-1 text-xs"
                      value={newTask}
                      onChange={(e) => setNewTask(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Escape") {
                          setAddingFor(null);
                          setNewTask("");
                        }
                      }}
                      placeholder="New task"
                      autoFocus
                    />
                    <button
                      className="rounded-md border border-white/12 px-2.5 py-1.5 text-xs text-ink hover:bg-white/[0.04]"
                      onClick={() => {
                        setAddingFor(null);
                        setNewTask("");
                      }}
                    >
                      Cancel
                    </button>
                    <button
                      className="rounded-md bg-white px-2.5 py-1.5 text-xs font-medium text-black"
                      onClick={() =>
                        run(async () => {
                          await api.addTask(order.work_order_id, newTask);
                          setAddingFor(null);
                          setNewTask("");
                        }, "Task added")
                      }
                    >
                      Add
                    </button>
                  </div>
                ) : !pending ? (
                  <button
                    className="mt-3 rounded-md border border-white/12 px-2.5 py-1.5 text-xs text-ink hover:bg-white/[0.04]"
                    onClick={() => setAddingFor(order.work_order_id)}
                  >
                    Add task
                  </button>
                ) : null}
              </article>
            );
            })}
          </div>
        </section>
      ))}

      <Modal open={sendOpen} title="Send to servicing" onClose={() => setSendOpen(false)}>
            <select className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm" value={idleCar} onChange={(e) => setIdleCar(e.target.value)}>
              {idleCars.map((car) => (
                <option key={car.car_id} value={car.car_id}>
                  {car.car_id} · {car.plate}
                </option>
              ))}
            </select>
            <select
              className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
              value={detailerId}
              onChange={(e) => {
                const next = detailers.find((detailer) => detailer.detailer_id === e.target.value);
                setDetailerId(e.target.value);
                setTaskList(defaultTasks(next));
              }}
            >
              {detailers.map((detailer) => (
                <option key={detailer.detailer_id} value={detailer.detailer_id}>
                  {staffLabel(detailer)}
                </option>
              ))}
            </select>
            <div className="mb-3 space-y-2">
              <div className="text-[11px] text-faint">Tasks</div>
              <ul className="space-y-2">
                {taskList.map((task, index) => (
                  <li key={index} className="flex gap-2">
                    <input
                      className="min-w-0 flex-1 rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
                      value={task}
                      onChange={(e) => setTaskList((current) => current.map((item, i) => (i === index ? e.target.value : item)))}
                      placeholder="Task"
                    />
                    <button
                      className="inline-flex h-[38px] w-[38px] shrink-0 items-center justify-center rounded-md border border-white/12 text-mute hover:bg-white/[0.04] hover:text-white"
                      aria-label={`Remove ${task || "task"}`}
                      onClick={() => setTaskList((current) => (current.length === 1 ? [""] : current.filter((_, i) => i !== index)))}
                    >
                      <svg viewBox="0 0 16 16" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                        <path d="M4 4l8 8M12 4l-8 8" />
                      </svg>
                    </button>
                  </li>
                ))}
              </ul>
              <button
                className="rounded-md border border-white/12 px-2.5 py-1.5 text-xs text-ink hover:bg-white/[0.04]"
                onClick={() => setTaskList((current) => [...current, ""])}
              >
                Add task
              </button>
            </div>
            <ModalActions onCancel={() => setSendOpen(false)}>
              <button
                className="w-full rounded-md bg-white py-2 text-sm font-medium text-black"
                onClick={() =>
                  run(async () => {
                    const tasks = taskList.map((line) => line.trim()).filter(Boolean);
                    await api.sendToDetailer(idleCar, selectedDetailer?.detailer_id || detailerId, selectedDetailer?.role_label || "Servicing", tasks);
                    setSendOpen(false);
                    setTaskList(defaultTasks(selectedDetailer));
                  }, `${idleCar} sent to servicing`)
                }
              >
                Send
              </button>
            </ModalActions>
      </Modal>

      <Modal open={staffOpen} title="Add staff" onClose={() => setStaffOpen(false)}>
            <input
              className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
              value={staffName}
              onChange={(e) => setStaffName(e.target.value)}
              placeholder="Name"
            />
            <input
              className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
              value={staffRole}
              onChange={(e) => setStaffRole(e.target.value)}
              placeholder="Role"
              list="staff-roles"
            />
            <datalist id="staff-roles">
              <option value="Cleaner" />
              <option value="Repairman" />
            </datalist>
            <ModalActions onCancel={() => setStaffOpen(false)}>
              <button
                className="w-full rounded-md bg-white py-2 text-sm font-medium text-black"
                onClick={() =>
                  run(async () => {
                    await api.createDetailer({ display_name: staffName, role: staffRole });
                    setStaffOpen(false);
                    setStaffName("");
                  }, `${staffName} added`)
                }
              >
                Add
              </button>
            </ModalActions>
      </Modal>

      <Modal open={!!reviewFor} title={reviewMode === "sign" ? "Sign off car" : "Reject car"} onClose={() => setReviewFor(null)}>
            <textarea
              className="mb-3 h-24 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
              value={reviewNote}
              onChange={(e) => setReviewNote(e.target.value)}
              placeholder={reviewMode === "reject" ? "Note required" : "Optional note"}
            />
            <ModalActions onCancel={() => setReviewFor(null)}>
              <button
                className="w-full rounded-md bg-white py-2 text-sm font-medium text-black"
                onClick={() =>
                  run(async () => {
                    if (!reviewFor) return;
                    if (reviewMode === "reject") await api.rejectCar(reviewFor, reviewNote);
                    else await api.signOffCar(reviewFor, reviewNote);
                    setReviewFor(null);
                  }, reviewMode === "reject" ? "Car sent back to servicing" : "Car signed off")
                }
              >
                {reviewMode === "sign" ? "Sign off" : "Reject"}
              </button>
            </ModalActions>
      </Modal>

      {lightbox && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-8" onClick={() => setLightbox(null)}>
          <button
            className="absolute right-4 top-4 rounded-md border border-white/20 px-3 py-1.5 text-xs text-white hover:bg-white/10"
            onClick={() => setLightbox(null)}
          >
            Close
          </button>
          <img src={lightbox} alt="Photo evidence" className="max-h-full max-w-full rounded-md hairline" />
        </div>
      )}
    </div>
  );
}
