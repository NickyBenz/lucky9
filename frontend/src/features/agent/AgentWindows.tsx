import { Link } from "react-router-dom";
import { photoUrl } from "../../api/client";
import type { AgentWindow } from "../../api/types";
import { hkd } from "../../lib/format";

function field(record: Record<string, unknown>, key: string) {
  const value = record[key];
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}

export function AgentWindows({ windows, onOpenPhoto }: { windows: AgentWindow[]; onOpenPhoto?: (src: string) => void }) {
  if (windows.length === 0) {
    return (
      <div className="flex h-full items-center justify-center p-6 text-center text-xs text-faint">
        Records the agent opens will appear here.
      </div>
    );
  }

  return (
    <div className="space-y-3 overflow-y-auto p-3">
      {windows.map((win) => (
        <article key={`${win.kind}-${win.id}`} className="rounded-lg border border-white/10 bg-[#111111] p-3">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="text-[10px] uppercase tracking-wider text-faint">{win.kind.replace("_", " ")}</div>
              <div className="mt-0.5 text-sm font-medium text-white">{win.title}</div>
            </div>
            <Link to={win.href} className="shrink-0 text-[11px] text-mute underline underline-offset-2 hover:text-white">
              Open
            </Link>
          </div>
          {win.kind === "car" && (
            <dl className="mt-2 grid grid-cols-2 gap-2 text-[11px]">
              <div>
                <div className="text-faint">Status</div>
                <div className="text-white">{field(win.record, "status_label")}</div>
              </div>
              <div>
                <div className="text-faint">Assignee</div>
                <div className="text-white">{field(win.record, "assignee")}</div>
              </div>
              <div>
                <div className="text-faint">Location</div>
                <div className="text-white">{field(win.record, "location")}</div>
              </div>
              <div>
                <div className="text-faint">Car</div>
                <div className="text-white">
                  {field(win.record, "make")} {field(win.record, "model")}
                </div>
              </div>
            </dl>
          )}
          {win.kind === "work_order" && (
            <div className="mt-2 text-[11px] text-mute">
              {field(win.record, "detailer_name")} · {field(win.record, "progress_label")} done · {field(win.record, "reason")}
            </div>
          )}
          {win.kind === "rental" && (
            <dl className="mt-2 grid grid-cols-2 gap-2 text-[11px]">
              <div>
                <div className="text-faint">Status</div>
                <div className="text-white">{field(win.record, "status_label")}</div>
              </div>
              <div>
                <div className="text-faint">Driver</div>
                <div className="text-white">{field(win.record, "driver_name")}</div>
              </div>
              <div>
                <div className="text-faint">Margin</div>
                <div className="tabular text-white">{hkd(Number(win.record.margin || 0))}</div>
              </div>
              <div>
                <div className="text-faint">Time</div>
                <div className="text-white">{field(win.record, "time_left_label")}</div>
              </div>
            </dl>
          )}
          {win.kind === "photo" && (
            <div className="mt-2">
              <div className="text-[11px] text-mute">{field(win.record, "status") === "uploaded" ? "Uploaded" : "Waiting for detailer"}</div>
              {typeof win.record.image_ref === "string" && win.record.image_ref && (
                <button type="button" className="mt-2 block w-full" onClick={() => onOpenPhoto?.(photoUrl(String(win.record.image_ref)))}>
                  <img src={photoUrl(String(win.record.image_ref))} alt={win.title} className="h-28 w-full rounded-md object-cover" />
                </button>
              )}
            </div>
          )}
          {win.kind === "margin" && (
            <div className="mt-2 text-[11px] text-mute">
              {win.record.total_margin !== undefined ? `Fleet margin ${hkd(Number(win.record.total_margin))}` : `Margin ${hkd(Number(win.record.margin || 0))}`}
            </div>
          )}
        </article>
      ))}
    </div>
  );
}
