import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { streamChat } from "../../api/client";
import type { AgentStep, AgentWindow, ChatMessage, PhotoRequest } from "../../api/types";
import { useFleet } from "../../store/FleetContext";

function mergePhotos(existing: PhotoRequest[] | undefined, incoming: PhotoRequest[]) {
  const map = new Map<string, PhotoRequest>();
  for (const photo of existing || []) map.set(photo.request_id, photo);
  for (const photo of incoming) {
    if (photo?.request_id) map.set(photo.request_id, { ...(map.get(photo.request_id) || {}), ...photo });
  }
  return Array.from(map.values());
}

function mergeWindows(existing: AgentWindow[] | undefined, incoming: AgentWindow) {
  const next = [...(existing || [])];
  const idx = next.findIndex((item) => item.kind === incoming.kind && item.id === incoming.id);
  if (idx >= 0) next[idx] = incoming;
  else next.push(incoming);
  return next;
}

function mergeStep(existing: AgentStep[] | undefined, incoming: AgentStep) {
  const next = [...(existing || [])];
  const idx = next.findIndex((item) => item.id === incoming.id);
  if (idx >= 0) next[idx] = incoming;
  else next.push(incoming);
  return next;
}

interface AgentState {
  messages: ChatMessage[];
  input: string;
  busy: boolean;
  chatError: string | null;
  lastFailed: string | null;
  windows: AgentWindow[];
  setInput: (value: string) => void;
  send: (text: string) => Promise<void>;
  resetConversation: () => void;
  page: string;
  setPage: (page: string) => void;
}

const Ctx = createContext<AgentState | null>(null);

export function AgentProvider({ children }: { children: ReactNode }) {
  const { filters, selectedCarId, period, applyUiAction, refresh } = useFleet();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);
  const [lastFailed, setLastFailed] = useState<string | null>(null);
  const [page, setPage] = useState("inventory");

  const windows = useMemo(() => {
    const all: AgentWindow[] = [];
    for (const msg of messages) {
      for (const win of msg.windows || []) {
        const idx = all.findIndex((item) => item.kind === win.kind && item.id === win.id);
        if (idx >= 0) all[idx] = win;
        else all.push(win);
      }
    }
    return all;
  }, [messages]);

  useEffect(() => {
    const es = new EventSource("/api/v1/events");
    es.addEventListener("photo_request.uploaded", (ev) => {
      try {
        const data = JSON.parse((ev as MessageEvent).data);
        const photo = (data.payload?.photo_request || data.photo_request) as PhotoRequest | undefined;
        if (!photo?.request_id) return;
        setMessages((prev) =>
          prev.map((msg) =>
            msg.photos?.some((item) => item.request_id === photo.request_id)
              ? { ...msg, photos: mergePhotos(msg.photos, [photo]) }
              : msg,
          ),
        );
      } catch {
        /* ignore malformed events */
      }
    });
    return () => es.close();
  }, []);

  const resetConversation = useCallback(() => {
    setMessages([]);
    setSessionId(null);
    setChatError(null);
    setLastFailed(null);
  }, []);

  const send = useCallback(
    async (text: string) => {
      const message = text.trim();
      if (!message || busy) return;
      setBusy(true);
      setChatError(null);
      setLastFailed(null);
      const userMsg: ChatMessage = { id: crypto.randomUUID(), role: "user", content: message };
      const assistantId = crypto.randomUUID();
      setMessages((m) => [...m, userMsg, { id: assistantId, role: "assistant", content: "", pills: [], photos: [], steps: [], windows: [] }]);
      setInput("");
      try {
        await streamChat(
          {
            message,
            session_id: sessionId,
            filters,
            selected_car_id: selectedCarId,
            period,
            page,
          },
          (event, data) => {
            if (event === "session" && data.session_id) setSessionId(String(data.session_id));
            if (event === "token") {
              setMessages((prev) =>
                prev.map((msg) => (msg.id === assistantId ? { ...msg, content: msg.content + String(data.text || "") } : msg)),
              );
            }
            if (event === "step") {
              const step: AgentStep = {
                id: String(data.id || crypto.randomUUID()),
                status: (data.status as AgentStep["status"]) || "working",
                text: String(data.text || ""),
                tool: data.tool ? String(data.tool) : undefined,
              };
              setMessages((prev) =>
                prev.map((msg) => (msg.id === assistantId ? { ...msg, steps: mergeStep(msg.steps, step) } : msg)),
              );
            }
            if (event === "window" && data.window) {
              const win = data.window as AgentWindow;
              setMessages((prev) =>
                prev.map((msg) => (msg.id === assistantId ? { ...msg, windows: mergeWindows(msg.windows, win) } : msg)),
              );
            }
            if (event === "action_pill") {
              setMessages((prev) =>
                prev.map((msg) =>
                  msg.id === assistantId
                    ? { ...msg, pills: [...(msg.pills || []), { text: String(data.text || ""), ok: Boolean(data.ok) }] }
                    : msg,
                ),
              );
              refresh().catch(() => undefined);
            }
            if (event === "photo_evidence") {
              const photos = Array.isArray(data.photos) ? (data.photos as PhotoRequest[]) : [];
              setMessages((prev) =>
                prev.map((msg) => (msg.id === assistantId ? { ...msg, photos: mergePhotos(msg.photos, photos) } : msg)),
              );
            }
            if (event === "ui_action") {
              applyUiAction((data.action || data) as never);
            }
            if (event === "error") {
              const err = data.error as { message?: string } | undefined;
              const messageText = err?.message || String(data.message || "AI agent unavailable");
              setChatError(messageText);
              setLastFailed(message);
              setMessages((prev) => prev.map((msg) => (msg.id === assistantId ? { ...msg, error: true, content: messageText } : msg)));
            }
          },
        );
      } catch (err) {
        const messageText = err instanceof Error ? err.message : "AI agent unavailable";
        setChatError(messageText);
        setLastFailed(message);
        setMessages((prev) => prev.map((msg) => (msg.id === assistantId ? { ...msg, error: true, content: messageText } : msg)));
      } finally {
        setBusy(false);
      }
    },
    [applyUiAction, busy, filters, page, period, refresh, selectedCarId, sessionId],
  );

  const value = useMemo(
    () => ({
      messages,
      input,
      busy,
      chatError,
      lastFailed,
      windows,
      setInput,
      send,
      resetConversation,
      page,
      setPage,
    }),
    [messages, input, busy, chatError, lastFailed, windows, send, resetConversation, page],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAgent() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("AgentProvider missing");
  return ctx;
}

export { mergePhotos };
