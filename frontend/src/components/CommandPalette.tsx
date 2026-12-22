import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useFleet } from "../store/FleetContext";

const MODULES = [
  { label: "Inventory", path: "/" },
  { label: "Car Status", path: "/status" },
  { label: "Detailer CRM", path: "/detailers" },
  { label: "Margin & Profitability", path: "/margin" },
  { label: "Settings", path: "/settings" },
];

export function CommandPalette({
  open,
  onClose,
  onAskAi,
}: {
  open: boolean;
  onClose: () => void;
  onAskAi: (prompt: string) => void;
}) {
  const { allCars: cars, setFilters, setSelectedCarId } = useFleet();
  const [q, setQ] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    if (open) setQ("");
  }, [open]);

  const results = useMemo(() => {
    const query = q.trim().toLowerCase();
    const carsHits = cars
      .filter((c) => !query || `${c.car_id} ${c.plate} ${c.make} ${c.model}`.toLowerCase().includes(query))
      .slice(0, 8)
      .map((c) => ({ type: "car" as const, label: `${c.car_id} · ${c.plate} · ${c.make} ${c.model}`, car: c }));
    const mods = MODULES.filter((m) => !query || m.label.toLowerCase().includes(query)).map((m) => ({
      type: "mod" as const,
      label: m.label,
      path: m.path,
    }));
    const filters = [
      { type: "filter" as const, label: "Filter: Toyotas", filters: { make: "Toyota" } },
      { type: "filter" as const, label: "Filter: With detailer", filters: { status: "detailing" } },
      { type: "filter" as const, label: "Filter: Idle", filters: { status: "idle" } },
      { type: "ai" as const, label: q ? `Ask Lucky9 Agent: ${q}` : "Ask Lucky9 Agent: Summarize the fleet", prompt: q || "Summarize the fleet" },
    ].filter((item) => !query || item.label.toLowerCase().includes(query) || item.type === "ai");
    return [...mods, ...carsHits, ...filters];
  }, [cars, q]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[12vh]">
      <button className="absolute inset-0 bg-black/55" onClick={onClose} aria-label="Close command palette" />
      <div className="relative z-10 w-full max-w-xl overflow-hidden rounded-[10px] border border-white/10 bg-surface shadow-float">
        <input
          autoFocus
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search cars, jump to a module, apply a filter, or ask the AI…"
          className="w-full border-b border-white/10 bg-transparent px-4 py-3 text-sm outline-none"
        />
        <ul className="max-h-80 overflow-y-auto py-1">
          {results.map((item, idx) => (
            <li key={`${item.type}-${idx}`}>
              <button
                className="flex w-full px-4 py-2 text-left text-sm hover:bg-hover"
                onClick={() => {
                  if (item.type === "mod") navigate(item.path);
                  if (item.type === "car") {
                    navigate("/");
                    setSelectedCarId(item.car.car_id);
                  }
                  if (item.type === "filter") {
                    navigate("/");
                    setFilters(item.filters);
                  }
                  if (item.type === "ai") {
                    navigate("/");
                    onAskAi(item.prompt);
                  }
                  onClose();
                }}
              >
                {item.label}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
