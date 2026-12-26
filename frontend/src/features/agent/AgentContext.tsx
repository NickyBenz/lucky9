import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, streamChat, type StoredChatMessage } from "../../api/client";
import type { AgentStep, AgentWindow, ChatMessage, PhotoRequest } from "../../api/types";
import { useFleet } from "../../store/FleetContext";

const SESSION_KEY = "lucky9.agent.session";
const CLEARED_KEY = "lucky9.agent.cleared";

function restoreMessages(sessionId: string, stored: StoredChatMessage[]): ChatMessage[] {
  return stored
    .filter((msg) => msg.role === "user" || msg.role === "assistant")
    .map((msg, index) => ({
      id: `${sessionId}-${index}`,
      role: msg.role,
      content: msg.content || "",
      pills: (msg.action_pills || []).map((pill) => ({ text: String(pill.text || ""), ok: Boolean(pill.ok) })),
      photos: msg.photos || [],
      steps: msg.steps || [],
      windows: msg.windows || [],
      question: msg.question || null,
    }));
}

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

export interface ChatSummary {
  session_id: string;
  title: string;
  updated_at?: string;
  message_count: number;
}

interface AgentState {
  messages: ChatMessage[];
  input: string;
  busy: boolean;
  chatError: string | null;
  lastFailed: string | null;
  sessionId: string | null;
  chats: ChatSummary[];
  setInput: (value: string) => void;
  send: (text: string) => Promise<void>;
  resetConversation: () => void;
  openChat: (sessionId: string) => Promise<void>;
  refreshChats: () => Promise<void>;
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
  const [chats, setChats] = useState<ChatSummary[]>([]);
  const [chatError, setChatError] = useState<string | null>(null);
  const [lastFailed, setLastFailed] = useState<string | null>(null);
  const [page, setPage] = useState("inventory");

  const refreshChats = useCallback(async () => {
    try {
      const res = await api.chatSessions();
      setChats(res.sessions || []);
    } catch {
      /* keep the last known list */
    }
  }, []);

  const openChat = useCallback(async (nextId: string) => {
    const session = await api.chatSession(nextId);
    if (!session.session_id) return;
    setSessionId(session.session_id);
    setMessages(restoreMessages(session.session_id, session.messages || []));
    setChatError(null);
    setLastFailed(null);
    localStorage.setItem(SESSION_KEY, session.session_id);
    localStorage.removeItem(CLEARED_KEY);
  }, []);

  useEffect(() => {
    const cleared = localStorage.getItem(CLEARED_KEY) === "1";
    const saved = localStorage.getItem(SESSION_KEY);
    const load = saved ? api.chatSession(saved) : cleared ? Promise.resolve({ session_id: null, messages: [] }) : api.latestChatSession();
    load
      .then((session) => {
        if (!session.session_id || session.messages.length === 0) return;
        setSessionId(session.session_id);
        setMessages(restoreMessages(session.session_id, session.messages));
        localStorage.setItem(SESSION_KEY, session.session_id);
        localStorage.removeItem(CLEARED_KEY);
      })
      .catch(() => undefined);
    refreshChats().catch(() => undefined);
  }, [refreshChats]);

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
    localStorage.removeItem(SESSION_KEY);
    localStorage.setItem(CLEARED_KEY, "1");
    refreshChats().catch(() => undefined);
  }, [refreshChats]);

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
            if (event === "session" && data.session_id) {
              const nextId = String(data.session_id);
              setSessionId(nextId);
              localStorage.setItem(SESSION_KEY, nextId);
              localStorage.removeItem(CLEARED_KEY);
            }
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
            if (event === "question" && data.question) {
              setMessages((prev) =>
                prev.map((msg) => (msg.id === assistantId ? { ...msg, question: data.question as ChatMessage["question"] } : msg)),
              );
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
        refreshChats().catch(() => undefined);
      }
    },
    [applyUiAction, busy, filters, page, period, refresh, refreshChats, selectedCarId, sessionId],
  );

  const value = useMemo(
    () => ({
      messages,
      input,
      busy,
      chatError,
      lastFailed,
      sessionId,
      chats,
      setInput,
      send,
      resetConversation,
      openChat,
      refreshChats,
      page,
      setPage,
    }),
    [messages, input, busy, chatError, lastFailed, sessionId, chats, send, resetConversation, openChat, refreshChats, page],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAgent() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("AgentProvider missing");
  return ctx;
}

export { mergePhotos };
