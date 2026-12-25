import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { Menu, Search, Settings, X } from "lucide-react";
import { CommandPalette } from "../components/CommandPalette";
import { L9Mark } from "../components/L9Mark";
import { AgentPanel } from "../features/agent/AgentPanel";
import { useAgent } from "../features/agent/AgentContext";
import { useFleet } from "../store/FleetContext";

const NAV = [
  { to: "/", label: "Inventory" },
  { to: "/status", label: "Car Status" },
  { to: "/detailers", label: "Servicing" },
  { to: "/margin", label: "Margin & Profitability" },
];

function pageFromPath(pathname: string) {
  if (pathname.startsWith("/margin")) return "margin";
  if (pathname.startsWith("/status")) return "status";
  if (pathname.startsWith("/detailers")) return "detailers";
  if (pathname.startsWith("/settings")) return "settings";
  return "inventory";
}

export function AppShell() {
  const { live, toast, stats, rentals } = useFleet();
  const { send, setPage } = useAgent();
  const [palette, setPalette] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [agentOpen, setAgentOpen] = useState(true);
  const location = useLocation();
  const page = pageFromPath(location.pathname);
  const rentedRunning = rentals.filter((rental) => rental.on_map).length;
  const [clock, setClock] = useState(() =>
    new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Hong_Kong" }),
  );

  useEffect(() => {
    const tick = () =>
      setClock(new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Hong_Kong" }));
    tick();
    const id = window.setInterval(tick, 30000);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    setPage(page);
    setMobileNavOpen(false);
  }, [page, setPage]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette((v) => !v);
      }
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "j") {
        e.preventDefault();
        setAgentOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const openAiWithPrompt = (prompt: string) => {
    setAgentOpen(true);
    send(prompt).catch(() => undefined);
  };

  const currentTitle = location.pathname.startsWith("/settings")
    ? "Settings"
    : NAV.find((n) => (n.to === "/" ? location.pathname === "/" : location.pathname.startsWith(n.to)))?.label;

  const sidebarContent = (
    <>
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-3.5">
        <div>
          <div className="text-sm font-semibold tracking-tight text-white">Lucky9</div>
          <div className="text-[11px] text-faint">Fleet Platform</div>
        </div>
        <button
          type="button"
          className="rounded-md p-1 text-mute hover:bg-hover hover:text-white md:hidden"
          onClick={() => setMobileNavOpen(false)}
          aria-label="Close navigation menu"
        >
          <X size={16} />
        </button>
      </div>
      <nav className="flex-1 space-y-0.5 p-2">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              `flex items-center justify-between rounded-md px-2.5 py-2 text-sm transition ${
                isActive ? "bg-white font-medium text-black" : "text-mute hover:bg-hover hover:text-ink"
              }`
            }
          >
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="space-y-2 border-t border-white/10 p-3">
        <NavLink
          to="/settings"
          className={({ isActive }) =>
            `flex items-center gap-2 rounded-md px-2.5 py-2 text-xs transition ${
              isActive ? "bg-white font-medium text-black" : "text-mute hover:bg-hover hover:text-white"
            }`
          }
        >
          <Settings size={13} />
          <span>Settings</span>
        </NavLink>
        <div className="rounded-md bg-surface px-2.5 py-2 text-xs hairline">
          <div className="font-medium text-white">Lucky9 Admin</div>
          <div className="text-faint">Administrator view</div>
        </div>
      </div>
    </>
  );

  return (
    <div className="flex h-screen overflow-hidden bg-canvas text-ink">
      <aside className="hidden w-52 shrink-0 flex-col border-r border-white/10 bg-canvas md:flex lg:w-56">{sidebarContent}</aside>

      {mobileNavOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <button
            type="button"
            className="fixed inset-0 bg-black/60 backdrop-blur-[1px]"
            aria-label="Close navigation menu"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside className="relative z-10 flex h-full w-60 flex-col border-r border-white/10 bg-canvas shadow-float">{sidebarContent}</aside>
        </div>
      )}

      <div className="relative flex min-w-0 flex-1 flex-col">
        <header className="flex h-12 shrink-0 items-center gap-2 border-b border-white/10 px-3 sm:gap-3 sm:px-4">
          <button
            type="button"
            className="rounded-md p-1.5 text-mute hover:bg-hover hover:text-white md:hidden"
            onClick={() => setMobileNavOpen(true)}
            aria-label="Open navigation menu"
          >
            <Menu size={16} />
          </button>

          <div className="truncate text-sm font-medium text-white">{currentTitle}</div>

          <button
            className="inline-flex shrink-0 items-center gap-1.5 rounded-md border border-white/10 bg-surface px-2 py-1 text-[11px] text-mute transition hover:border-white/20 hover:text-white"
            onClick={() => setPalette(true)}
            title="Command palette (⌘K)"
          >
            <Search size={12} />
            <span className="hidden sm:inline">Search</span>
            <kbd className="hidden font-mono text-[10px] text-faint sm:inline">⌘K</kbd>
          </button>

          <div className="ml-auto hidden items-center gap-3 text-[11px] text-mute lg:flex">
            <span>{stats?.currently_earning ?? "—"} earning</span>
            <span>{stats?.idle_available ?? "—"} idle</span>
            <span>{stats?.with_detailers ?? "—"} detailing</span>
            <span>{rentedRunning} rented</span>
            <span className="tabular text-white">{clock} HKT</span>
          </div>

          <div className="ml-auto flex shrink-0 items-center gap-2.5 lg:ml-3">
            <span className="inline-flex items-center gap-1.5 text-[11px] text-mute">
              <span className={`h-1.5 w-1.5 rounded-full ${live ? "bg-white" : "border border-white/40 bg-transparent"}`} />
              <span className={live ? "text-white" : "text-mute"}>{live ? "Live" : "Reconnecting"}</span>
            </span>
          </div>
        </header>

        <div className="relative flex min-h-0 flex-1">
          <main className="min-w-0 flex-1 overflow-auto">
            <Outlet context={{ askAi: openAiWithPrompt }} />
          </main>
          <AgentPanel open={agentOpen} overlayOnly={false} onClose={() => setAgentOpen(false)} />
          <button
            type="button"
            onClick={() => setAgentOpen(true)}
            aria-hidden={agentOpen}
            tabIndex={agentOpen ? -1 : 0}
            className={`absolute right-0 top-1/2 z-20 flex -translate-y-1/2 flex-col items-center gap-2 rounded-l-lg border border-r-0 border-white/15 bg-white px-2 py-4 text-black shadow-float transition-[opacity,transform] duration-300 ease-out motion-reduce:transition-none ${
              agentOpen ? "pointer-events-none translate-x-3 opacity-0" : "translate-x-0 opacity-100"
            }`}
            title="Open Lucky9 Agent (⌘J)"
            aria-label="Open Lucky9 Agent"
          >
            <L9Mark size={22} inverted />
            <span className="text-[11px] font-semibold tracking-wide [writing-mode:vertical-rl]">Lucky9 Agent</span>
          </button>
        </div>
      </div>

      <CommandPalette open={palette} onClose={() => setPalette(false)} onAskAi={openAiWithPrompt} />
      {toast && (
        <div className="fixed bottom-4 left-1/2 z-50 -translate-x-1/2 rounded-md bg-surface px-3 py-2 text-xs shadow-float hairline">{toast}</div>
      )}
    </div>
  );
}
