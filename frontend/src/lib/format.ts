export function hkd(value: number | null | undefined) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const sign = value < 0 ? "−" : "";
  return `${sign}${Math.abs(value).toLocaleString("en-HK")} HKD`;
}

export function pct(value: number | null | undefined) {
  if (value === null || value === undefined) return "n/a";
  const n = value * 100;
  const sign = n < 0 ? "−" : "";
  return `${sign}${Math.abs(Math.round(n))}%`;
}

export function km(value: number | null | undefined) {
  if (value === null || value === undefined) return "—";
  return `${value.toLocaleString("en-HK")} km`;
}

export function formatDate(value: string | null | undefined) {
  if (!value) return "—";
  const d = new Date(value.length === 10 ? `${value}T00:00:00+08:00` : value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Hong_Kong" });
}

export function formatTime(value: string | null | undefined) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return `${d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Hong_Kong" })} HKT`;
}

export function formatDateTime(value: string | null | undefined) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return `${d.toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Asia/Hong_Kong",
  })} HKT`;
}

export function rentalEntryLabel(kind: string) {
  if (kind === "revenue") return "Driver revenue";
  if (kind === "fuel") return "Fuel";
  if (kind === "tolls") return "Tolls";
  if (kind === "cost") return "Other cost";
  return kind;
}

export function sourceLabel(source: string) {
  if (source === "ai_agent_mcp") return "AI agent (chat)";
  if (source === "detailer_ios") return "Detailer (iOS)";
  if (source === "admin_web") return "Administrator (web)";
  return source;
}
