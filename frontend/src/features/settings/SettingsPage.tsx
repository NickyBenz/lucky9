import { useEffect, useState } from "react";
import { Check, RotateCcw } from "lucide-react";
import { api } from "../../api/client";
import { useFleet } from "../../store/FleetContext";

export function SettingsPage() {
  const { live, resetDemo, showToast } = useFleet();
  const [health, setHealth] = useState<{ status: string; mongo: boolean; ai_configured: boolean } | null>(null);
  const [agent, setAgent] = useState<{ configured: boolean; model: string } | null>(null);
  const [resetting, setResetting] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [justReset, setJustReset] = useState(false);

  useEffect(() => {
    api.health().then(setHealth).catch(() => undefined);
    api.agentStatus().then(setAgent).catch(() => undefined);
  }, []);

  const handleReset = async () => {
    setResetting(true);
    try {
      await resetDemo();
      setConfirming(false);
      setJustReset(true);
      showToast("Fleet data reset to baseline");
      window.setTimeout(() => setJustReset(false), 3000);
    } finally {
      setResetting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-5 p-6">
      <div>
        <h1 className="text-base font-semibold text-white">Settings</h1>
        <p className="mt-0.5 text-xs text-mute">Platform configuration, service status, and workspace data controls.</p>
      </div>

      {/* System Status */}
      <section className="rounded-lg bg-surface p-4 hairline">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-mute">System & AI Status</h2>
        <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-3">
          <div className="rounded-md bg-canvas p-3 hairline">
            <div className="text-[11px] text-faint">Realtime Stream</div>
            <div className="mt-1 inline-flex items-center gap-1.5 text-xs font-medium text-white">
              <span className={`h-1.5 w-1.5 rounded-full ${live ? "bg-white" : "border border-white/40"}`} />
              {live ? "Connected (SSE)" : "Reconnecting"}
            </div>
          </div>
          <div className="rounded-md bg-canvas p-3 hairline">
            <div className="text-[11px] text-faint">Database</div>
            <div className="mt-1 text-xs font-medium text-white">
              {health ? (health.mongo ? "MongoDB Healthy" : "Unavailable") : "Checking…"}
            </div>
          </div>
          <div className="rounded-md bg-canvas p-3 hairline">
            <div className="text-[11px] text-faint">Lucky9 Agent Model</div>
            <div className="tabular mt-1 text-xs font-medium text-white">
              {agent ? (agent.configured ? agent.model : "Not configured") : "Checking…"}
            </div>
          </div>
        </div>
      </section>

      {/* MCP Endpoint */}
      <section className="rounded-lg bg-surface p-4 hairline">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-mute">MCP Server</h2>
        <p className="mt-1 text-xs text-mute">
          External MCP clients (Cursor, Claude Desktop) can connect to the Lucky9 tool server over Streamable HTTP or stdio.
        </p>
        <div className="mt-3 rounded-md bg-canvas px-3 py-2 font-mono text-xs text-white hairline">
          http://localhost:8001/mcp
        </div>
      </section>

      {/* Data Management / Reset */}
      <section className="rounded-lg bg-surface p-4 hairline">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="space-y-1">
            <h2 className="text-sm font-medium text-white">Reset demo data</h2>
            <p className="text-xs leading-relaxed text-mute">
              Restore all vehicles, assignments, detailer checklists, photo requests, and financial records back to their initial baseline state.
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {confirming ? (
              <>
                <button
                  type="button"
                  disabled={resetting}
                  onClick={() => setConfirming(false)}
                  className="rounded-md border border-white/12 px-3 py-1.5 text-xs text-mute transition hover:bg-hover hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={resetting}
                  onClick={handleReset}
                  className="inline-flex items-center gap-1.5 rounded-md bg-white px-3 py-1.5 text-xs font-medium text-black transition hover:bg-neutral-200 disabled:opacity-50"
                >
                  <RotateCcw size={12} className={resetting ? "animate-spin" : ""} />
                  {resetting ? "Resetting…" : "Confirm reset"}
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => setConfirming(true)}
                className="inline-flex items-center gap-1.5 rounded-md border border-white/15 bg-white/[0.05] px-3 py-1.5 text-xs font-medium text-white transition hover:bg-white hover:text-black"
              >
                {justReset ? <Check size={13} /> : <RotateCcw size={13} />}
                <span>{justReset ? "Data restored" : "Reset demo data"}</span>
              </button>
            )}
          </div>
        </div>
      </section>

      {/* Support & Consultation */}
      <section className="rounded-lg bg-surface p-4 hairline">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-mute">Support & Consultation</h2>
        <p className="mt-1.5 text-xs leading-relaxed text-mute">
          Consultation: meet as needed to discuss bug fixes, updates, changes to requirements, and related matters.
        </p>
      </section>
    </div>
  );
}
