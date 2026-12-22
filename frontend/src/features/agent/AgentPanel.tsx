import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowUp,
  ArrowUpRight,
  Check,
  Loader2,
  Plus,
  Sparkles,
  X,
} from "lucide-react";
import { photoUrl, streamChat } from "../../api/client";
import type { ChatMessage, PhotoRequest } from "../../api/types";
import { MarkdownContent } from "../../components/MarkdownContent";
import { useFleet } from "../../store/FleetContext";

function mergePhotos(existing: PhotoRequest[] | undefined, incoming: PhotoRequest[]) {
  const map = new Map<string, PhotoRequest>();
  for (const photo of existing || []) map.set(photo.request_id, photo);
  for (const photo of incoming) {
    if (photo?.request_id) map.set(photo.request_id, { ...(map.get(photo.request_id) || {}), ...photo });
  }
  return Array.from(map.values());
}

function PhotoEvidenceCard({ photo, onOpen }: { photo: PhotoRequest; onOpen: (src: string) => void }) {
  const uploaded = photo.status === "uploaded" && photo.image_ref;
  return (
    <div className="overflow-hidden rounded-lg border border-white/12 bg-[#111111]">
      <div className="flex items-start justify-between gap-2 px-2.5 py-2">
        <div>
          <div className="text-[11px] font-medium text-white">{photo.prompt}</div>
          <div className="mt-0.5 text-[10.5px] text-mute">
            {photo.car_id} · {photo.work_order_id} · {photo.request_id}
          </div>
        </div>
        <span className="shrink-0 rounded border border-white/15 bg-white/[0.06] px-1.5 py-0.5 text-[10px] font-medium text-white">
          {uploaded ? "Uploaded" : "Waiting for detailer"}
        </span>
      </div>
      {uploaded ? (
        <button type="button" className="block w-full" onClick={() => onOpen(photoUrl(photo.image_ref))}>
          <img src={photoUrl(photo.image_ref)} alt={photo.prompt} className="h-36 w-full object-cover" />
        </button>
      ) : (
        <div className="border-t border-white/10 px-2.5 py-3 text-[11px] text-mute">Photo will appear here when the detailer uploads it.</div>
      )}
    </div>
  );
}

const INVENTORY_STARTERS = [
  "Summarize the fleet",
  "Describe L9-010",
  "Show photo evidence for L9-010",
  "Request photo evidence for L9-010: Interior after vacuum",
  "Which cars need attention?",
  "Which cars lost money in November 2026?",
];

const MARGIN_STARTERS = [
  "Which cars lost money in November 2026?",
  "Compare revenue vs costs for active cars",
  "Break down L9-010 margin and costs",
  "Show idle-car maintenance drag",
  "Compare November vs December MTD",
  "Which cars have highest servicing spend?",
];

export function AgentPanel({
  page,
  open,
  overlayOnly = false,
  onClose,
  pendingPrompt,
  onPromptConsumed,
}: {
  page: string;
  open: boolean;
  overlayOnly?: boolean;
  onClose: () => void;
  pendingPrompt?: string | null;
  onPromptConsumed?: () => void;
}) {
  const { filters, selectedCarId, period, applyUiAction, refresh } = useFleet();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);
  const [lastFailed, setLastFailed] = useState<string | null>(null);
  const [lightbox, setLightbox] = useState<string | null>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const starters = page === "margin" ? MARGIN_STARTERS : INVENTORY_STARTERS;

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [messages, busy]);

  // Allow Escape to close the AI panel when open as an overlay or when input is empty
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        const isOverlayNow = overlayOnly || window.innerWidth < 1280;
        if (isOverlayNow || document.activeElement === textareaRef.current) {
          e.preventDefault();
          onClose();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, overlayOnly, onClose]);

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

  const resizeTextarea = (el: HTMLTextAreaElement | null) => {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
  };

  const resetConversation = () => {
    setMessages([]);
    setSessionId(null);
    setChatError(null);
    setLastFailed(null);
  };

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || busy) return;
    setBusy(true);
    setChatError(null);
    setLastFailed(null);
    const userMsg: ChatMessage = { id: crypto.randomUUID(), role: "user", content: message };
    const assistantId = crypto.randomUUID();
    setMessages((m) => [...m, userMsg, { id: assistantId, role: "assistant", content: "", pills: [], photos: [] }]);
    setInput("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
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
  };

  useEffect(() => {
    if (pendingPrompt) {
      send(pendingPrompt).catch(() => undefined);
      onPromptConsumed?.();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingPrompt]);

  if (!open) return null;

  return (
    <>
      {/* Click-outside backdrop whenever the panel is acting as a slide-over overlay */}
      <button
        type="button"
        aria-label="Close AI panel"
        onClick={onClose}
        className={`fixed inset-0 z-30 bg-black/60 backdrop-blur-[1px] ${overlayOnly ? "" : "xl:hidden"}`}
      />

      <aside
        aria-label="Lucky9 Agent"
        className={`fixed inset-y-0 right-0 z-40 flex h-full w-[min(420px,100%)] shrink-0 flex-col border-l border-white/10 bg-[#0D0D0D] shadow-float ${
          overlayOnly ? "" : "xl:static xl:z-auto xl:w-[410px] xl:shadow-none"
        }`}
      >
        {/* Header */}
        <header className="flex h-12 shrink-0 items-center justify-between border-b border-white/10 px-3.5">
          <div className="flex items-center gap-2">
            <div className="flex h-6 w-6 items-center justify-center rounded-md bg-white text-black">
              <Sparkles size={13} strokeWidth={2.2} />
            </div>
            <span className="text-xs font-semibold tracking-tight text-white">Lucky9 Agent</span>
          </div>

          <div className="flex items-center gap-1.5">
            {messages.length > 0 && (
              <button
                type="button"
                className="inline-flex items-center gap-1 rounded-md border border-white/10 bg-white/[0.04] px-2 py-1 text-[11px] text-mute transition hover:border-white/25 hover:text-white"
                onClick={resetConversation}
                title="Start a new chat"
              >
                <Plus size={12} />
                New chat
              </button>
            )}
            <button
              type="button"
              className="inline-flex items-center gap-1 rounded-md border border-white/15 bg-white/[0.06] px-2.5 py-1 text-xs font-medium text-white transition hover:bg-white hover:text-black focus-ring"
              onClick={onClose}
              aria-label="Close AI panel"
              title="Close AI panel (⌘J / Esc)"
            >
              <X size={13} />
              <span>Close</span>
            </button>
          </div>
        </header>

        {/* Chat Viewport */}
        <div ref={scroller} className="flex-1 overflow-y-auto px-3.5 py-4">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col justify-between gap-4">
              <div className="space-y-4">
                <div className="space-y-1">
                  <div className="text-sm font-medium text-white">Ask or command the fleet</div>
                  <p className="text-xs leading-relaxed text-mute">
                    Query live vehicle status, margins, and maintenance schedules, or execute operations directly via Lucky9 MCP tools.
                  </p>
                </div>
                <div className="space-y-1.5">
                  <div className="text-[10.5px] font-medium uppercase tracking-wider text-faint">Suggested prompts</div>
                  <div className="space-y-1.5">
                    {starters.map((chip) => (
                      <button
                        key={chip}
                        type="button"
                        disabled={busy}
                        className="group flex w-full items-center justify-between rounded-lg border border-white/[0.08] bg-[#161616] px-3 py-2 text-left text-xs text-[#D4D4D4] transition hover:border-white/20 hover:bg-[#1F1F1F] hover:text-white disabled:opacity-50"
                        onClick={() => send(chip)}
                      >
                        <span>{chip}</span>
                        <ArrowUpRight
                          size={13}
                          className="shrink-0 text-faint transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-white"
                        />
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-5">
              {messages.map((msg, idx) => {
                const isLast = idx === messages.length - 1;
                if (msg.role === "user") {
                  return (
                    <div key={msg.id} className="flex justify-end pl-8">
                      <div className="rounded-2xl rounded-br-sm bg-white px-3.5 py-2 text-[12.5px] font-medium leading-relaxed text-black shadow-sm">
                        {msg.content}
                      </div>
                    </div>
                  );
                }

                return (
                  <div key={msg.id} className="space-y-2">
                    <div className="flex items-center gap-2">
                      <div className="flex h-4 w-4 items-center justify-center rounded border border-white/15 bg-white/[0.06] text-white">
                        <Sparkles size={10} />
                      </div>
                      <span className="text-[11px] font-medium text-mute">Lucky9 Agent</span>
                    </div>

                    {msg.pills && msg.pills.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pl-6">
                        {msg.pills.map((pill, i) => (
                          <span
                            key={i}
                            className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-[11px] font-medium ${
                              pill.ok
                                ? "border-white/20 bg-white/[0.08] text-white"
                                : "border-white/15 bg-white/[0.03] text-mute"
                            }`}
                          >
                            {pill.ok ? <Check size={11} className="text-white" /> : <AlertCircle size={11} className="text-mute" />}
                            {pill.text}
                          </span>
                        ))}
                      </div>
                    )}

                    {msg.photos && msg.photos.length > 0 && (
                      <div className="space-y-2 pl-6">
                        {msg.photos.map((photo) => (
                          <PhotoEvidenceCard key={photo.request_id} photo={photo} onOpen={setLightbox} />
                        ))}
                      </div>
                    )}

                    <div className="pl-6">
                      {msg.error ? (
                        <div className="rounded-lg border border-white/15 bg-white/[0.04] p-2.5 text-xs text-mute">
                          <div className="text-white">{msg.content}</div>
                          {chatError && lastFailed && isLast && (
                            <button
                              type="button"
                              className="mt-1.5 font-medium text-white underline underline-offset-2"
                              onClick={() => send(lastFailed)}
                            >
                              Retry request
                            </button>
                          )}
                        </div>
                      ) : msg.content ? (
                        <MarkdownContent content={msg.content} />
                      ) : busy && isLast ? (
                        <div className="inline-flex items-center gap-2 py-1 text-xs text-mute">
                          <Loader2 size={13} className="animate-spin text-white" />
                          <span>Inspecting live fleet via MCP…</span>
                        </div>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Composer */}
        <div className="shrink-0 border-t border-white/10 bg-[#0D0D0D] p-3">
          {messages.length > 0 && (
            <div className="no-scrollbar mb-2 flex gap-1.5 overflow-x-auto pb-0.5">
              {starters.slice(0, 4).map((chip) => (
                <button
                  key={chip}
                  type="button"
                  disabled={busy}
                  className="shrink-0 rounded-full border border-white/10 bg-[#161616] px-2.5 py-1 text-[11px] text-mute transition hover:border-white/25 hover:text-white disabled:opacity-40"
                  onClick={() => send(chip)}
                >
                  {chip}
                </button>
              ))}
            </div>
          )}
          <form
            className="rounded-xl border border-white/15 bg-[#161616] p-2 transition focus-within:border-white/35"
            onSubmit={(e) => {
              e.preventDefault();
              send(input);
            }}
          >
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => {
                setInput(e.target.value);
                resizeTextarea(e.target);
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send(input);
                }
              }}
              rows={1}
              placeholder="Ask about cars, margins, or send a command…"
              className="max-h-32 min-h-[28px] w-full resize-none bg-transparent px-1.5 py-1 text-[12.5px] leading-relaxed text-white placeholder:text-faint outline-none"
              disabled={busy}
            />
            <div className="mt-1.5 flex items-center justify-between px-1">
              <span className="text-[10.5px] text-faint">Enter to send · Esc to close</span>
              <button
                type="submit"
                disabled={busy || !input.trim()}
                aria-label="Send message"
                className="flex h-7 w-7 items-center justify-center rounded-lg bg-white text-black transition hover:bg-neutral-200 disabled:bg-white/10 disabled:text-white/25"
              >
                {busy ? <Loader2 size={13} className="animate-spin" /> : <ArrowUp size={14} strokeWidth={2.4} />}
              </button>
            </div>
          </form>
        </div>
      </aside>
      {lightbox && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-8" onClick={() => setLightbox(null)}>
          <img src={lightbox} alt="Photo evidence" className="max-h-full max-w-full rounded-md hairline" />
        </div>
      )}
    </>
  );
}
