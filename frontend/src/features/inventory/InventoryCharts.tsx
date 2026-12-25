import { useMemo } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ChartCard, CHART_TOOLTIP, DonutChart } from "../../components/charts";
import { useFleet } from "../../store/FleetContext";

export function InventoryCharts() {
  const { allCars, stats, rentals, workOrders } = useFleet();

  const pending = stats?.pending ?? allCars.filter((car) => car.status === "pending").length;
  const servicing = stats?.detailing ?? allCars.filter((car) => car.status === "detailing").length;
  const rentedRunning = rentals.filter((rental) => rental.on_map).length;
  const openOrders = workOrders.filter((order) => order.status === "open");
  const photosWaiting = openOrders.filter((order) => order.pending_photo_count > 0).length;
  const photosUploaded = openOrders.filter((order) => order.uploaded_photo_count > 0 && order.pending_photo_count === 0).length;
  const photosNone = Math.max(openOrders.length - photosWaiting - photosUploaded, 0);
  const attentionCars = allCars.filter((car) => car.needs_attention || car.status === "pending");
  const earningShare = stats?.total ? Math.round(((stats.currently_earning || 0) / stats.total) * 100) : 0;
  const cleanOverdue = stats?.overdue_cleaning_count ?? 0;
  const serviceOverdue = stats?.overdue_service_count ?? 0;

  const statusData = useMemo(
    () => [
      { name: "Currently earning", value: stats?.currently_earning ?? 0, fill: "#FFFFFF" },
      { name: "Idle", value: stats?.idle_available ?? 0, fill: "#A3A3A3" },
      { name: "Servicing", value: servicing, fill: "#525252" },
      { name: "Pending review", value: pending, fill: "#D4D4D4" },
    ],
    [stats, servicing, pending],
  );

  const maintenanceData = useMemo(
    () => [
      { name: "Cleaning overdue", value: stats?.overdue_cleaning_count ?? 0 },
      { name: "Service overdue", value: stats?.overdue_service_count ?? 0 },
      { name: "Service due soon", value: stats?.service_due_soon?.length ?? 0 },
    ],
    [stats],
  );

  return (
    <div className="space-y-3 px-4 pb-4">
      <div className="rounded-[8px] bg-surface p-3 hairline">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div className="text-[11px] text-faint">Own fleet</div>
            <div className="tabular mt-0.5 text-2xl font-semibold text-white">{stats?.total ?? "—"}</div>
          </div>
          <div className="text-xs text-mute">{rentedRunning} rented {rentedRunning === 1 ? "car" : "cars"} running</div>
        </div>
        <div className="mt-3 grid grid-cols-2 gap-2 md:grid-cols-4">
          {[
            ["Earning", stats?.currently_earning ?? "—"],
            ["Idle", stats?.idle_available ?? "—"],
            ["Servicing", servicing],
            ["Pending review", pending],
          ].map(([label, value]) => (
            <div key={String(label)} className="rounded-md bg-canvas px-2.5 py-2 hairline">
              <div className="text-[11px] text-faint">{label}</div>
              <div className="tabular mt-0.5 text-lg font-semibold text-white">{value}</div>
            </div>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap gap-2 text-xs">
          <div className={`rounded-md px-2.5 py-1.5 hairline ${cleanOverdue ? "bg-white/[0.06] text-white" : "text-mute"}`}>
            Cleaning overdue <span className="tabular font-medium">{cleanOverdue}</span>
          </div>
          <div className={`rounded-md px-2.5 py-1.5 hairline ${serviceOverdue ? "bg-white/[0.06] text-white" : "text-mute"}`}>
            Service overdue <span className="tabular font-medium">{serviceOverdue}</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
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

        <ChartCard title="Needs action" note={`${attentionCars.length} cars`}>
          {attentionCars.length === 0 ? (
            <div className="py-8 text-center text-xs text-mute">No cars need attention right now.</div>
          ) : (
            <ul className="max-h-40 space-y-1.5 overflow-y-auto text-xs">
              {attentionCars.map((car) => (
                <li key={car.car_id} className="flex items-center justify-between gap-2 rounded-md bg-canvas px-2 py-1.5 hairline">
                  <span className="tabular text-white">
                    {car.car_id} · {car.plate}
                  </span>
                  <span className="truncate text-mute">
                    {car.status === "pending"
                      ? "Pending review"
                      : car.clean_overdue && car.service_overdue
                        ? "Cleaning and service overdue"
                        : car.clean_overdue
                          ? "Cleaning overdue"
                          : "Service overdue"}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </ChartCard>
      </div>
    </div>
  );
}
