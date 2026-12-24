import type { ReactNode } from "react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

export const CHART_TOOLTIP = {
  background: "#111113",
  border: "1px solid rgba(255,255,255,0.14)",
  borderRadius: "8px",
  color: "#FAFAFA",
  fontSize: "12px",
};

export const CHART_FILLS = ["#FFFFFF", "#D4D4D4", "#A3A3A3", "#737373", "#525252", "#3F3F46"];

export function ChartCard({
  title,
  note,
  children,
  className = "",
}: {
  title: string;
  note?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`rounded-[8px] bg-surface p-3 hairline ${className}`}>
      <header className="mb-2 flex items-start justify-between gap-2">
        <div className="text-xs font-medium text-white">{title}</div>
        {note && <div className="text-[11px] text-faint">{note}</div>}
      </header>
      {children}
    </section>
  );
}

export function DonutChart({
  data,
  center,
  caption,
}: {
  data: Array<{ name: string; value: number; fill: string }>;
  center: string;
  caption: string;
}) {
  const total = data.reduce((sum, item) => sum + item.value, 0);
  return (
    <div className="flex items-center gap-3">
      <div className="relative h-40 w-40 shrink-0">
        <ResponsiveContainer>
          <PieChart>
            <Pie data={data} dataKey="value" nameKey="name" innerRadius={46} outerRadius={68} paddingAngle={2} stroke="none">
              {data.map((item) => (
                <Cell key={item.name} fill={item.fill} />
              ))}
            </Pie>
            <Tooltip contentStyle={CHART_TOOLTIP} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <div className="tabular text-lg font-semibold text-white">{center}</div>
          <div className="text-[10px] uppercase tracking-wide text-faint">{caption}</div>
        </div>
      </div>
      <ul className="min-w-0 flex-1 space-y-1.5 text-[11px]">
        {data.map((item) => (
          <li key={item.name} className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-mute">
              <span className="h-2 w-2 rounded-sm" style={{ background: item.fill }} />
              {item.name}
            </span>
            <span className="tabular text-white">
              {item.value}
              {total ? ` · ${Math.round((item.value / total) * 100)}%` : ""}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
