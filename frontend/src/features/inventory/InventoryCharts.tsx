import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import type { MarginsSummary } from "../../api/types";
import { ChartCard, CHART_FILLS, CHART_TOOLTIP, DonutChart } from "../../components/charts";
import { hkd } from "../../lib/format";
import { useFleet } from "../../store/FleetContext";

export function InventoryCharts() {
  const { allCars, stats, rentals, workOrders, period } = useFleet();
  const [margins, setMargins] = useState<MarginsSummary | null>(null);

  useEffect(() => {
    api.financials(period).then(setMargins).catch(() => undefined);
  }, [period, allCars, rentals]);

  const statusData = useMemo(
    () => [
      { name: "Currently earning", value: stats?.currently_earning ?? 0, fill: "#FFFFFF" },
      { name: "Idle", value: stats?.idle_available ?? 0, fill: "#A3A3A3" },
      { name: "With detailers", value: stats?.with_detailers ?? 0, fill: "#525252" },
    ],
    [stats],
  );

  const makeData = useMemo(() => {
    const counts = new Map<string, number>();
    for (const car of allCars) counts.set(car.make, (counts.get(car.make) || 0) + 1);
    return Array.from(counts.entries())
      .map(([name, value]) => ({ name, value }))
      .sort((a, b) => b.value - a.value);
  }, [allCars]);

  const attentionData = useMemo(
    () => [
      { name: "Clean overdue", value: stats?.overdue_cleaning_count ?? 0 },
      { name: "Service overdue", value: stats?.overdue_service_count ?? 0 },
      { name: "Service due soon", value: stats?.service_due_soon?.length ?? 0 },
    ],
    [stats],
  );

  const rentalMargins = rentals
    .filter((rental) => rental.status !== "booked")
    .map((rental) => ({ name: rental.rental_id, margin: rental.margin }));

  const marginBars = (margins?.cars || []).map((row) => ({ name: row.car_id, margin: row.margin }));

  const workOrderProgress = workOrders
    .filter((wo) => wo.status === "open")
    .map((wo) => ({
      name: wo.car_id,
      done: wo.tasks_completed,
      left: Math.max(wo.tasks_total - wo.tasks_completed, 0),
    }));

  const earningShare = stats?.total ? Math.round(((stats.currently_earning || 0) / stats.total) * 100) : 0;

  return (
    <div className="space-y-3 px-4 pb-4">
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          ["Fleet", stats?.total ?? "—"],
          ["Currently earning", stats?.currently_earning ?? "—"],
          ["Idle — available to earn", stats?.idle_available ?? "—"],
          ["With detailers", stats?.with_detailers ?? "—"],
          ["Rented and running", rentals.filter((rental) => rental.on_map).length],
          ["Clean overdue", stats?.overdue_cleaning_count ?? "—"],
          ["Service overdue", stats?.overdue_service_count ?? "—"],
          ["Own fleet margin", margins ? hkd(margins.total_margin) : "—"],
        ].map(([label, value]) => (
          <div key={String(label)} className="rounded-[8px] bg-surface p-3 hairline">
            <div className="text-[11px] uppercase tracking-wide text-faint">{label}</div>
            <div className="tabular mt-1 text-xl font-semibold text-white">{value}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
        <ChartCard title="Fleet status" note={`${earningShare}% earning`}>
          <DonutChart data={statusData} center={`${earningShare}%`} caption="Earning" />
        </ChartCard>

        <ChartCard title="Cars by make">
          <div className="h-40">
            <ResponsiveContainer>
              <BarChart data={makeData}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={11} />
                <YAxis allowDecimals={false} stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                <Bar dataKey="value" name="Cars" radius={[3, 3, 0, 0]}>
                  {makeData.map((item, index) => (
                    <Cell key={item.name} fill={CHART_FILLS[index % CHART_FILLS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Own-fleet margin by car" note={period === "2026-12" ? "December MTD" : "November 2026"}>
          <div className="h-44">
            <ResponsiveContainer>
              <BarChart data={marginBars}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={10} interval={0} />
                <YAxis stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} formatter={(value) => hkd(Number(value))} />
                <Bar dataKey="margin" name="Margin" radius={[3, 3, 0, 0]}>
                  {marginBars.map((row) => (
                    <Cell key={row.name} fill={row.margin < 0 ? "#525252" : "#FFFFFF"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Rented-car margin" note="Booked rentals excluded">
          <div className="h-44">
            <ResponsiveContainer>
              <BarChart data={rentalMargins}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={11} />
                <YAxis stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} formatter={(value) => hkd(Number(value))} />
                <Bar dataKey="margin" name="Margin" radius={[3, 3, 0, 0]}>
                  {rentalMargins.map((row) => (
                    <Cell key={row.name} fill={row.margin < 0 ? "#525252" : "#FFFFFF"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Cars needing attention">
          <div className="h-40">
            <ResponsiveContainer>
              <BarChart data={attentionData} layout="vertical" margin={{ left: 16 }}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" horizontal={false} />
                <XAxis type="number" allowDecimals={false} stroke="#A1A1AA" fontSize={11} />
                <YAxis type="category" dataKey="name" stroke="#A1A1AA" fontSize={11} width={110} />
                <Tooltip contentStyle={CHART_TOOLTIP} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                <Bar dataKey="value" name="Cars" fill="#FFFFFF" radius={[0, 3, 3, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Open servicing work" note="Signed off vs remaining">
          <div className="h-40">
            <ResponsiveContainer>
              <BarChart data={workOrderProgress}>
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
      </div>
    </div>
  );
}
