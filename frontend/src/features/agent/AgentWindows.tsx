import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router-dom";
import type { AgentWindow } from "../../api/types";

function recordHref(win: AgentWindow) {
  if (win.kind === "car") return `/?car=${win.id}`;
  if (win.kind === "rental") return `/?rental=${win.id}`;
  return win.href;
}

export function AgentWindows({ windows }: { windows: AgentWindow[] }) {
  if (windows.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-1.5">
      {windows.map((win) => (
        <Link
          key={`${win.kind}-${win.id}`}
          to={recordHref(win)}
          className="inline-flex items-center gap-1.5 rounded-md border border-white/15 bg-white/[0.06] px-2.5 py-1 text-[11px] font-medium text-white transition hover:border-white/30 hover:bg-white/[0.1]"
        >
          <span>{win.title}</span>
          <ArrowUpRight size={11} className="text-mute" />
        </Link>
      ))}
    </div>
  );
}
