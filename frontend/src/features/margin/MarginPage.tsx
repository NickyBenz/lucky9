import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import type { FinancialPeriods, FinancialRow, MarginsSummary, PeriodTotal } from "../../api/types";
import { ChartCard, CHART_TOOLTIP, DonutChart } from "../../components/charts";
import { Drawer } from "../../components/Drawer";
import { hkd, pct } from "../../lib/format";
import { useFleet } from "../../store/FleetContext";

const TOOLTIP_STYLE = CHART_TOOLTIP;

export function MarginPage() {
  const { period, setPeriod, allCars: cars } = useFleet();
  const [data, setData] = useState<MarginsSummary | null>(null);
  const [periods, setPeriods] = useState<FinancialPeriods | null>(null);
  const [selected, setSelected] = useState<FinancialRow | null>(null);

  const load = () => api.financials(period).then(setData);

  useEffect(() => {
    load().catch(() => undefined);
    api.financialPeriods().then(setPeriods).catch(() => undefined);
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
          <optgroup label="To date">
            <option value="mtd">{periods?.mtd.label || "Month to date"}</option>
            <option value="ytd">{periods?.ytd.label || "Year to date"}</option>
          </optgroup>
          <optgroup label="Months">
            {(periods?.months || [
              { id: "2026-12", label: "December 2026 MTD" },
              { id: "2026-11", label: "November 2026" },
            ]).map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
              </option>
            ))}
          </optgroup>
          <optgroup label="Years">
            {(periods?.years || [
              { id: "2026", label: "2026" },
              { id: "2025", label: "2025" },
            ]).map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
              </option>
            ))}
          </optgroup>
        </select>
        <span className="text-[11px] text-faint">{data.period_label || period}</span>
        <span className="text-[11px] text-faint">{data.company_share_note}</span>
      </div>
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {[
          ["Own fleet margin", hkd(data.own_fleet?.total_margin ?? data.total_margin), "Own cars this period"],
          ["Rented cars margin", hkd(data.rented?.total_margin ?? 0), "Rented cars this period"],
          ["Combined margin", hkd(data.combined?.total_margin ?? data.total_margin), "Own fleet and rented cars"],
        ].map(([label, value, note]) => (
          <div key={label} className="rounded-[8px] bg-surface p-3 hairline">
            <div className="text-[11px] uppercase tracking-wide text-faint">{label}</div>
            <div className="tabular mt-1 text-lg font-semibold text-white">{value}</div>
            <div className="mt-1 text-[11px] text-mute">{note}</div>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
        <ChartCard title="Own-fleet profitability" note="Counts, not individual cars">
          <DonutChart
            center={String(data.cars.length)}
            caption="Own cars"
            data={[
              { name: "Profitable", value: data.cars.filter((row) => row.margin >= 0).length, fill: "#FFFFFF" },
              { name: "Loss-making", value: data.cars.filter((row) => row.margin < 0).length, fill: "#525252" },
            ]}
          />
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

        <ChartCard title="Rented-car profitability" note="Booked rentals excluded">
          <DonutChart
            center={String((data.rented?.rentals || []).filter((row) => row.status !== "booked").length)}
            caption="Rentals"
            data={[
              {
                name: "Profitable",
                value: (data.rented?.rentals || []).filter((row) => row.status !== "booked" && row.margin >= 0).length,
                fill: "#FFFFFF",
              },
              {
                name: "Loss-making",
                value: (data.rented?.rentals || []).filter((row) => row.status !== "booked" && row.margin < 0).length,
                fill: "#525252",
              },
            ]}
          />
        </ChartCard>
      </div>

      <div className="grid grid-cols-2 gap-3">
        {[
          ["Company revenue", hkd(data.total_company_revenue)],
          ["Total costs", hkd(data.total_costs)],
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
        <header className="mb-2 text-xs font-medium text-white">Cars currently in use</header>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {[
            ["Cars earning", String(data.in_use_comparison.length)],
            ["Company revenue", hkd(data.in_use_comparison.reduce((sum, row) => sum + row.company_share, 0))],
            ["Costs", hkd(data.in_use_comparison.reduce((sum, row) => sum + row.company_costs, 0))],
          ].map(([label, value]) => (
            <div key={label} className="rounded-md bg-canvas p-3 hairline">
              <div className="text-[11px] uppercase tracking-wide text-faint">{label}</div>
              <div className="tabular mt-1 text-lg font-semibold text-white">{value}</div>
            </div>
          ))}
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
        <header className="mb-2 flex items-center justify-between text-xs font-medium text-white">
          <span>Servicing expenditure</span>
          <span className="tabular text-mute">{hkd(data.servicing.reduce((sum, row) => sum + row.servicing, 0))} this period</span>
        </header>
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

      {periods && (
        <div className="grid grid-cols-1 gap-3 xl:grid-cols-2">
          <PeriodTable title="Each month" rows={periods.month_totals} selected={period} onSelect={setPeriod} scroll />
          <PeriodTable title="Each year" rows={periods.year_totals} selected={period} onSelect={setPeriod} />
        </div>
      )}

      <Drawer open={!!selected} title={selected ? `${selected.car_id} margin · ${data.period_label || period}` : "Margin"} onClose={() => setSelected(null)} wide>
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
    </div>
  );
}

function PeriodTable({
  title,
  rows,
  selected,
  onSelect,
  scroll = false,
}: {
  title: string;
  rows: PeriodTotal[];
  selected: string;
  onSelect: (period: string) => void;
  scroll?: boolean;
}) {
  return (
    <section className="rounded-[8px] bg-surface p-3 hairline">
      <header className="mb-2 text-xs font-medium text-white">{title}</header>
      <div className={scroll ? "max-h-72 overflow-auto" : undefined}>
      <table className="w-full text-left text-xs">
        <thead className="text-faint">
          <tr>
            <th className="font-medium">Period</th>
            <th className="font-medium">Own fleet</th>
            <th className="font-medium">Rented</th>
            <th className="font-medium">Combined</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={row.id}
              className={`cursor-pointer border-t border-white/5 ${selected === row.id ? "bg-white/5" : ""}`}
              onClick={() => onSelect(row.id)}
            >
              <td className="py-1.5 text-white">{row.label}</td>
              <td className={`tabular ${row.own_margin < 0 ? "text-mute" : "text-white"}`}>{hkd(row.own_margin)}</td>
              <td className={`tabular ${row.rented_margin < 0 ? "text-mute" : "text-white"}`}>{hkd(row.rented_margin)}</td>
              <td className={`tabular ${row.combined_margin < 0 ? "text-mute" : "text-white"}`}>{hkd(row.combined_margin)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </section>
  );
}
