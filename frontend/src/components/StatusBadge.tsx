import type { CarStatus } from "../api/types";

const STYLES: Record<CarStatus, { badge: string; dot: string }> = {
  in_use: {
    badge: "bg-white text-black font-medium",
    dot: "bg-black",
  },
  detailing: {
    badge: "border border-white/20 bg-white/[0.08] text-white font-medium",
    dot: "bg-white",
  },
  pending: {
    badge: "border border-white/30 bg-white/[0.12] text-white font-medium",
    dot: "bg-white",
  },
  idle: {
    badge: "border border-white/12 bg-transparent text-[#A1A1AA]",
    dot: "bg-[#71717A]",
  },
};

const LABELS: Record<CarStatus, string> = {
  in_use: "Currently earning",
  idle: "Idle — available to earn",
  detailing: "With detailer",
  pending: "Pending review",
};

export function StatusBadge({ status, board = false }: { status: CarStatus; board?: boolean }) {
  const label = board
    ? status === "in_use"
      ? "Currently being used"
      : status === "detailing"
        ? "In maintenance (detailing)"
        : status === "pending"
          ? "Pending"
          : "Idle"
    : LABELS[status];
  const style = STYLES[status];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-[11px] ${style.badge}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      {label}
    </span>
  );
}
