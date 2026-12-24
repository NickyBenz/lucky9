import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import type { FinancialRow, MarginsSummary } from "../../api/types";
import { ChartCard, CHART_TOOLTIP, DonutChart } from "../../components/charts";
import { Drawer } from "../../components/Drawer";
import { Modal, ModalActions } from "../../components/Modal";
import { hkd, pct } from "../../lib/format";
import { useFleet } from "../../store/FleetContext";

const TOOLTIP_STYLE = CHART_TOOLTIP;

export function MarginPage() {
  const { period, setPeriod, allCars: cars } = useFleet();
  const [data, setData] = useState<MarginsSummary | null>(null);
  const [selected, setSelected] = useState<FinancialRow | null>(null);
  const [costOpen, setCostOpen] = useState(false);
  const [costCar, setCostCar] = useState("L9-007");
  const [amount, setAmount] = useState("1200");
  const [category, setCategory] = useState("servicing");

  const load = () => api.financials(period).then(setData);

  useEffect(() => {
    load().catch(() => undefined);
  }, [period, cars]);

  if (!data)
    return (
      <div className="p-4">
        <div className="skeleton h-40 rounded-md" />
      </div>
    );

  const waterfall = selected
    ? [
        { name: "Driver revenue", value: selected.driver_revenue ?? selected.gross_trip_revenue },
        { name: "Company share", value: selected.company_share },
        { name: "Cleaning", value: -selected.cleaning },
        { name: "Servicing", value: -selected.servicing },
        { name: "Idle maint.", value: -selected.idle_maintenance },
        { name: "Insurance", value: -selected.insurance },
        { name: "Other", value: -selected.other_operating },
        { name: "Margin", value: selected.margin },
      ]
    : [];

  return (
    <div className="space-y-4 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <select
          className="rounded-md border border-white/12 bg-surface px-2.5 py-1 text-xs text-white"
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
        >
          <option value="2026-11">November 2026</option>
          <option value="2026-12">December 2026 MTD</option>
        </select>
        <button
          className="rounded-md bg-white px-3 py-1 text-xs font-medium text-black transition hover:bg-neutral-200"
          onClick={() => setCostOpen(true)}
        >
          Log cost
        </button>
        <span className="text-[11px] text-faint">{data.company_share_note}</span>
      </div>
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {[
          ["Own fleet margin", hkd(data.own_fleet?.total_margin ?? data.total_margin), `${hkd(data.own_fleet?.total_company_revenue ?? data.total_company_revenue)} share`],
          ["Rented cars margin", hkd(data.rented?.total_margin ?? 0), `${data.rented?.running_count ?? 0} running`],
          ["Combined margin", hkd(data.combined?.total_margin ?? data.total_margin), `${data.combined?.loss_making_count ?? data.loss_making_count} loss-making`],
        ].map(([label, value, note]) => (
          <div key={label} className="rounded-[8px] bg-surface p-3 hairline">
            <div className="text-[11px] uppercase tracking-wide text-faint">{label}</div>
            <div className="tabular mt-1 text-lg font-semibold text-white">{value}</div>
            <div className="mt-1 text-[11px] text-mute">{note}</div>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
        <ChartCard title="Margin by car" note="White is profit, grey is a loss">
          <div className="h-52">
            <ResponsiveContainer>
              <BarChart data={data.cars.map((row) => ({ name: row.car_id, margin: row.margin }))}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={10} interval={0} />
                <YAxis stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "rgba(255,255,255,0.04)" }} formatter={(value) => hkd(Number(value))} />
                <Bar dataKey="margin" name="Margin" radius={[3, 3, 0, 0]}>
                  {data.cars.map((row) => (
                    <Cell key={row.car_id} fill={row.margin < 0 ? "#525252" : "#FFFFFF"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Own fleet and rented margin">
          <div className="h-52">
            <ResponsiveContainer>
              <BarChart
                data={[
                  { name: "Own fleet", margin: data.own_fleet?.total_margin ?? data.total_margin },
                  { name: "Rented cars", margin: data.rented?.total_margin ?? 0 },
                  { name: "Combined", margin: data.combined?.total_margin ?? data.total_margin },
                ]}
              >
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={11} />
                <YAxis stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "rgba(255,255,255,0.04)" }} formatter={(value) => hkd(Number(value))} />
                <Bar dataKey="margin" name="Margin" fill="#FFFFFF" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Cost mix">
          <DonutChart
            center={hkd(data.total_costs).replace(" HKD", "")}
            caption="Costs"
            data={[
              { name: "Cleaning", value: data.cars.reduce((sum, row) => sum + row.cleaning, 0), fill: "#FFFFFF" },
              { name: "Servicing", value: data.cars.reduce((sum, row) => sum + row.servicing, 0), fill: "#D4D4D4" },
              { name: "Idle maintenance", value: data.cars.reduce((sum, row) => sum + row.idle_maintenance, 0), fill: "#A3A3A3" },
              { name: "Insurance", value: data.cars.reduce((sum, row) => sum + row.insurance, 0), fill: "#737373" },
              { name: "Other", value: data.cars.reduce((sum, row) => sum + row.other_operating, 0), fill: "#525252" },
            ]}
          />
        </ChartCard>

        <ChartCard title="Rented-car margin">
          <div className="h-52">
            <ResponsiveContainer>
              <BarChart data={(data.rented?.rentals || []).filter((row) => row.status !== "booked").map((row) => ({ name: row.rental_id, margin: row.margin }))}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="name" stroke="#A1A1AA" fontSize={11} />
                <YAxis stroke="#A1A1AA" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "rgba(255,255,255,0.04)" }} formatter={(value) => hkd(Number(value))} />
                <Bar dataKey="margin" name="Margin" radius={[3, 3, 0, 0]}>
                  {(data.rented?.rentals || [])
                    .filter((row) => row.status !== "booked")
                    .map((row) => (
                      <Cell key={row.rental_id} fill={row.margin < 0 ? "#525252" : "#FFFFFF"} />
                    ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          ["Company revenue", hkd(data.total_company_revenue)],
          ["Total costs", hkd(data.total_costs)],
          ["Total margin", hkd(data.total_margin)],
          ["Loss-making cars", String(data.loss_making_count)],
        ].map(([label, value]) => (
          <div key={label} className="rounded-[8px] bg-surface p-3 hairline">
            <div className="text-[11px] uppercase tracking-wide text-faint">{label}</div>
            <div className="tabular mt-1 text-lg font-semibold text-white">{value}</div>
          </div>
        ))}
      </div>

      <section className="overflow-hidden rounded-[8px] bg-surface hairline">
        <header className="border-b border-white/10 px-3 py-2 text-xs font-medium text-white">Per-car margin breakdown</header>
        <table className="w-full text-left text-xs">
          <thead className="text-[11px] uppercase tracking-wide text-faint">
            <tr>
              {["Car", "Status", "Driver revenue", "Share 30%", "Costs", "Margin", "Margin %"].map((h) => (
                <th key={h} className="px-3 py-2 font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.cars.map((row) => (
              <tr key={row.car_id} className="cursor-pointer border-t border-white/5 hover:bg-hover" onClick={() => setSelected(row)}>
                <td className="tabular px-3 py-2 text-white">
                  {row.car_id} · {row.plate}
                </td>
                <td className="px-3 py-2 text-mute">{row.status_label}</td>
                <td className="tabular px-3 py-2 text-mute">{hkd(row.driver_revenue ?? row.gross_trip_revenue)}</td>
                <td className="tabular px-3 py-2 text-white">{hkd(row.company_share)}</td>
                <td className="tabular px-3 py-2 text-mute">{hkd(row.company_costs)}</td>
                <td className="tabular px-3 py-2">
                  <span
                    className={
                      row.margin < 0
                        ? "rounded border border-white/15 bg-white/[0.06] px-1.5 py-0.5 font-medium text-[#A1A1AA]"
                        : "font-semibold text-white"
                    }
                  >
                    {hkd(row.margin)}
                  </span>
                </td>
                <td className={`tabular px-3 py-2 ${row.margin < 0 ? "text-mute" : "text-white"}`}>{pct(row.margin_pct)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {data.rented && data.rented.rentals.length > 0 && (
        <section className="overflow-hidden rounded-[8px] bg-surface hairline">
          <header className="border-b border-white/10 px-3 py-2 text-xs font-medium text-white">Rented cars this period</header>
          <table className="w-full text-left text-xs">
            <thead className="text-[11px] uppercase tracking-wide text-faint">
              <tr>
                {["Rental", "Driver revenue", "Share", "Rent", "Fuel", "Tolls", "Other", "Margin", "Status"].map((h) => (
                  <th key={h} className="px-3 py-2 font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.rented.rentals.map((row) => (
                <tr key={row.rental_id} className="border-t border-white/5">
                  <td className="tabular px-3 py-2 text-white">
                    {row.rental_id} · {row.plate}
                  </td>
                  <td className="tabular px-3 py-2 text-mute">{hkd(row.driver_revenue)}</td>
                  <td className="tabular px-3 py-2 text-white">{hkd(row.company_share)}</td>
                  <td className="tabular px-3 py-2 text-mute">{hkd(row.rent_hkd)}</td>
                  <td className="tabular px-3 py-2 text-mute">{hkd(row.fuel)}</td>
                  <td className="tabular px-3 py-2 text-mute">{hkd(row.tolls)}</td>
                  <td className="tabular px-3 py-2 text-mute">{hkd(row.other_costs)}</td>
                  <td className={`tabular px-3 py-2 ${row.margin < 0 ? "text-mute" : "font-semibold text-white"}`}>{hkd(row.margin)}</td>
                  <td className="px-3 py-2 text-mute">{row.status_label}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      <section className="rounded-[8px] bg-surface p-3 hairline">
        <header className="mb-2 flex items-center justify-between text-xs font-medium text-white">
          <span>Revenue vs costs for cars currently in use</span>
          <span className="flex items-center gap-3 text-[11px] font-normal text-mute">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-sm bg-white" />
              Company revenue
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-sm bg-[#52525B]" />
              Costs
            </span>
          </span>
        </header>
        <div className="h-64">
          <ResponsiveContainer>
            <BarChart data={data.in_use_comparison}>
              <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
              <XAxis dataKey="car_id" stroke="#A1A1AA" fontSize={11} />
              <YAxis stroke="#A1A1AA" fontSize={11} />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
              <Bar dataKey="company_share" name="Company revenue" fill="#FFFFFF" radius={[3, 3, 0, 0]} />
              <Bar dataKey="company_costs" name="Costs" fill="#52525B" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="rounded-[8px] bg-surface p-3 hairline">
        <header className="mb-2 text-xs font-medium text-white">Idle-car maintenance costs (current idle cars)</header>
        <p className="mb-2 text-[11px] text-faint">
          Idle cars can still incur maintenance cost while not earning. Total {hkd(data.idle_maintenance_total)}.
        </p>
        <table className="w-full text-left text-xs">
          <thead className="text-faint">
            <tr>
              <th className="py-1 font-medium">Car</th>
              <th className="font-medium">Idle maintenance</th>
              <th className="font-medium">Company share</th>
              <th className="font-medium">Margin</th>
            </tr>
          </thead>
          <tbody>
            {data.idle_maintenance.map((row) => (
              <tr key={row.car_id} className="border-t border-white/5">
                <td className="tabular py-1.5 text-white">
                  {row.car_id} · {row.plate}
                </td>
                <td className="tabular text-mute">{hkd(row.idle_maintenance)}</td>
                <td className="tabular text-mute">{hkd(row.company_share)}</td>
                <td className={`tabular ${row.margin < 0 ? "text-mute" : "text-white"}`}>{hkd(row.margin)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="rounded-[8px] bg-surface p-3 hairline">
        <header className="mb-2 text-xs font-medium text-white">Servicing expenditure per car</header>
        <div className="h-56">
          <ResponsiveContainer>
            <BarChart data={data.servicing}>
              <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
              <XAxis dataKey="car_id" stroke="#A1A1AA" fontSize={11} />
              <YAxis stroke="#A1A1AA" fontSize={11} />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
              <Bar dataKey="servicing" name="Period servicing" fill="#E4E4E7" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <table className="mt-2 w-full text-left text-xs">
          <thead className="text-faint">
            <tr>
              <th className="font-medium">Car</th>
              <th className="font-medium">Period spend</th>
              <th className="font-medium">Last service cost</th>
              <th className="font-medium">Next due</th>
            </tr>
          </thead>
          <tbody>
            {data.servicing.map((row) => (
              <tr key={row.car_id} className="border-t border-white/5">
                <td className="tabular py-1.5 text-white">{row.car_id}</td>
                <td className="tabular text-white">{hkd(row.servicing)}</td>
                <td className="tabular text-mute">{hkd(row.last_service_cost_hkd)}</td>
                <td className={`tabular ${row.service_overdue ? "font-semibold text-white underline decoration-white/40 underline-offset-4" : "text-mute"}`}>
                  {row.next_service_due}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <Drawer open={!!selected} title={selected ? `${selected.car_id} margin` : "Margin"} onClose={() => setSelected(null)} wide>
        {selected && (
          <div className="space-y-3">
            <div className="tabular text-xl font-semibold text-white">{hkd(selected.margin)}</div>
            <div className="h-64">
              <ResponsiveContainer>
                <BarChart data={waterfall}>
                  <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                  <XAxis dataKey="name" stroke="#A1A1AA" fontSize={10} interval={0} angle={-20} height={50} />
                  <YAxis stroke="#A1A1AA" fontSize={11} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
                  <Bar dataKey="value" fill="#FAFAFA" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <dl className="grid grid-cols-2 gap-2 text-xs">
              {[
                ["Driver revenue (after Uber's cut)", hkd(selected.driver_revenue ?? selected.gross_trip_revenue)],
                ["Company share", hkd(selected.company_share)],
                ["Cleaning", hkd(selected.cleaning)],
                ["Servicing", hkd(selected.servicing)],
                ["Idle maintenance", hkd(selected.idle_maintenance)],
                ["Insurance", hkd(selected.insurance)],
                ["Other", hkd(selected.other_operating)],
                ["Margin %", pct(selected.margin_pct)],
              ].map(([k, v]) => (
                <div key={k} className="rounded-md bg-canvas p-2.5 hairline">
                  <div className="text-faint">{k}</div>
                  <div className="tabular mt-0.5 text-white">{v}</div>
                </div>
              ))}
            </dl>
          </div>
        )}
      </Drawer>

      <Modal open={costOpen} title="Log cost" onClose={() => setCostOpen(false)}>
        <select
          className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
          value={costCar}
          onChange={(e) => setCostCar(e.target.value)}
        >
          {data.cars.map((c) => (
            <option key={c.car_id}>{c.car_id}</option>
          ))}
        </select>
        <select
          className="mb-2 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          {["servicing", "cleaning", "repair", "idle_maintenance"].map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        <input
          className="mb-3 w-full rounded-md border border-white/10 bg-canvas px-2 py-2 text-sm"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
        <ModalActions onCancel={() => setCostOpen(false)}>
          <button
            className="w-full rounded-md bg-white py-2 text-sm font-medium text-black transition hover:bg-neutral-200"
            onClick={async () => {
              await api.logCost({ car_id: costCar, category, amount_hkd: Number(amount), period: "2026-12" });
              setCostOpen(false);
              await load();
            }}
          >
            Save cost
          </button>
        </ModalActions>
      </Modal>
    </div>
  );
}
