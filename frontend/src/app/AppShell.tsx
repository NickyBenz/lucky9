import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { Menu, Search, Settings, Sparkles, X } from "lucide-react";
import { CommandPalette } from "../components/CommandPalette";
import { AgentPanel } from "../features/agent/AgentPanel";
import { useFleet } from "../store/FleetContext";

const NAV = [
  { to: "/", label: "Inventory" },
  { to: "/status", label: "Car Status" },
  { to: "/detailers", label: "Detailer CRM" },
  { to: "/margin", label: "Margin & Profitability" },
];

export function AppShell() {
  const { live, toast } = useFleet();
  const [palette, setPalette] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);
  const location = useLocation();

  const isDockedRoute = location.pathname === "/" || location.pathname.startsWith("/margin");
  const page = location.pathname.startsWith("/margin") ? "margin" : "inventory";

  const [dockedOpen, setDockedOpen] = useState(() => (typeof window === "undefined" ? true : window.innerWidth >= 1280));
  const [overlayOpen, setOverlayOpen] = useState(false);

  const agentOpen = isDockedRoute ? dockedOpen : overlayOpen;
  const setAgentOpen = (next: boolean) => {
    if (isDockedRoute) {
      setDockedOpen(next);
    } else {
      setOverlayOpen(next);
    }
  };

  useEffect(() => {
    setOverlayOpen(false);
    setMobileNavOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette((v) => !v);
      }
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "j") {
        e.preventDefault();
        if (isDockedRoute) {
          setDockedOpen((v) => !v);
        } else {
          setOverlayOpen((v) => !v);
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isDockedRoute]);

  const openAiWithPrompt = (prompt: string) => {
    setAgentOpen(true);
    setPendingPrompt(prompt);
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
      {/* Desktop sidebar */}
      <aside className="hidden w-52 shrink-0 flex-col border-r border-white/10 bg-canvas md:flex lg:w-56">
        {sidebarContent}
      </aside>

      {/* Mobile slide-over sidebar */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden">
          <button
            type="button"
            className="fixed inset-0 bg-black/60 backdrop-blur-[1px]"
            aria-label="Close navigation menu"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside className="relative z-10 flex h-full w-60 flex-col border-r border-white/10 bg-canvas shadow-float">
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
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

          <div className="ml-auto flex shrink-0 items-center gap-2.5">
            <span className="inline-flex items-center gap-1.5 text-[11px] text-mute">
              <span className={`h-1.5 w-1.5 rounded-full ${live ? "bg-white" : "border border-white/40 bg-transparent"}`} />
              <span className={live ? "text-white" : "text-mute"}>{live ? "Live" : "Reconnecting"}</span>
            </span>

            {!agentOpen && (
              <>
                <div className="h-4 w-px bg-white/10" />
                <button
                  type="button"
                  onClick={() => setAgentOpen(true)}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-md bg-white px-2.5 py-1 text-xs font-medium text-black transition hover:bg-neutral-200"
                  title="Open Lucky9 Agent (⌘J)"
                >
                  <Sparkles size={13} />
                  <span>Lucky9 Agent</span>
                  <kbd className="ml-0.5 hidden rounded bg-black/10 px-1 font-mono text-[10px] text-black/70 lg:inline">⌘J</kbd>
                </button>
              </>
            )}
          </div>
        </header>

        <div className="relative flex min-h-0 flex-1">
          <main className="min-w-0 flex-1 overflow-auto">
            <Outlet context={{ askAi: openAiWithPrompt }} />
          </main>
          <AgentPanel
            page={page}
            open={agentOpen}
            overlayOnly={!isDockedRoute}
            onClose={() => setAgentOpen(false)}
            pendingPrompt={pendingPrompt}
            onPromptConsumed={() => setPendingPrompt(null)}
          />
        </div>
      </div>

      <CommandPalette open={palette} onClose={() => setPalette(false)} onAskAi={openAiWithPrompt} />
      {toast && <div className="fixed bottom-4 left-1/2 z-50 -translate-x-1/2 rounded-md bg-surface px-3 py-2 text-xs shadow-float hairline">{toast}</div>}
    </div>
  );
}
