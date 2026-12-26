import { useEffect, useRef, useState } from "react";
import { AlertCircle, ArrowUp, ArrowUpRight, Check, History, Loader2, Plus, X } from "lucide-react";
import { photoUrl } from "../../api/client";
import type { ChatMessage, PhotoRequest } from "../../api/types";
import { L9Mark } from "../../components/L9Mark";
import { MarkdownContent } from "../../components/MarkdownContent";
import { useFleet } from "../../store/FleetContext";
import { useAgent } from "./AgentContext";
import { AgentWindows } from "./AgentWindows";
import { QuestionCard } from "./QuestionCard";
import { ServicingComposer, wantsServicingPicker } from "./ServicingComposer";
import { AGENT_TEMPLATES } from "./suggestions";

function chatTime(value?: string) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Asia/Hong_Kong",
  });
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
        <button type="button" className="block w-full" onClick={() => onOpen(photoUrl(photo.image_ref!))}>
          <img src={photoUrl(photo.image_ref)} alt={photo.prompt} className="h-36 w-full object-cover" />
        </button>
      ) : (
        <div className="border-t border-white/10 px-2.5 py-3 text-[11px] text-mute">Photo will appear here when the detailer uploads it.</div>
      )}
    </div>
  );
}

export function AgentConversation({
  compact = false,
  showClose = false,
  onClose,
}: {
  compact?: boolean;
  showClose?: boolean;
  onClose?: () => void;
}) {
  const { allCars, detailers } = useFleet();
  const { messages, input, setInput, busy, chatError, lastFailed, send, resetConversation, chats, sessionId, openChat, refreshChats } = useAgent();
  const [lightbox, setLightbox] = useState<string | null>(null);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [servicingOpen, setServicingOpen] = useState(false);
  const scroller = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const ask = (text: string) => {
    setServicingOpen(wantsServicingPicker(text));
    return send(text);
  };

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [messages, busy]);

  const resizeTextarea = (el: HTMLTextAreaElement | null) => {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
  };

  return (
    <>
      <header className="flex h-12 shrink-0 items-center justify-between gap-2 border-b border-white/10 px-3.5">
        <div className="flex min-w-0 items-center gap-2">
          <L9Mark size={24} />
          <span className="truncate text-sm font-semibold tracking-tight text-white">Lucky9 Agent</span>
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[11px] transition ${
              historyOpen ? "border-white/30 bg-white/[0.08] text-white" : "border-white/10 bg-white/[0.04] text-mute hover:border-white/25 hover:text-white"
            }`}
            onClick={() => {
              setHistoryOpen((open) => !open);
              refreshChats().catch(() => undefined);
            }}
            title="Chat history"
          >
            <History size={12} />
            Chats
          </button>
          <button
            type="button"
            className="inline-flex items-center gap-1 rounded-md border border-white/10 bg-white/[0.04] px-2 py-1 text-[11px] text-mute transition hover:border-white/25 hover:text-white"
            onClick={() => {
              resetConversation();
              setHistoryOpen(false);
              setServicingOpen(false);
            }}
            title="Start a new chat"
          >
            <Plus size={12} />
            New chat
          </button>
          {showClose && onClose && (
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
          )}
        </div>
      </header>

      {historyOpen && (
        <div className="max-h-56 shrink-0 overflow-y-auto border-b border-white/10 px-3 py-2">
          <div className="px-1 pb-1.5 text-[10.5px] font-medium uppercase tracking-wider text-faint">Chat history</div>
          {chats.length === 0 ? (
            <div className="px-1 py-2 text-xs text-mute">No chats yet.</div>
          ) : (
            <div className="space-y-1">
              {chats.map((chat) => (
                <button
                  key={chat.session_id}
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    openChat(chat.session_id)
                      .then(() => setHistoryOpen(false))
                      .catch(() => undefined);
                  }}
                  className={`flex w-full items-start justify-between gap-2 rounded-md px-2 py-1.5 text-left transition ${
                    chat.session_id === sessionId ? "bg-white/[0.08] text-white" : "text-mute hover:bg-white/[0.04] hover:text-white"
                  }`}
                >
                  <span className="min-w-0 truncate text-xs">{chat.title}</span>
                  <span className="shrink-0 text-[10.5px] text-faint">{chatTime(chat.updated_at)}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      <div ref={scroller} className="flex-1 overflow-y-auto px-3.5 py-4">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col justify-between gap-4">
            <div className="space-y-4">
              <div className="space-y-1">
                <div className="text-lg font-semibold tracking-tight text-white">What should Lucky9 Agent do?</div>
                <p className="text-xs leading-relaxed text-mute">
                  Ask about cars, rented cars, margins and photo evidence, or give a command.
                </p>
              </div>
              <div className="space-y-1.5">
                <div className="text-[10.5px] font-medium uppercase tracking-wider text-faint">Templates</div>
                <div className="space-y-1.5">
                  {AGENT_TEMPLATES.map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      disabled={busy}
                      className="group flex w-full items-center justify-between rounded-lg border border-white/[0.08] bg-[#161616] px-3 py-2 text-left text-xs text-[#D4D4D4] transition hover:border-white/20 hover:bg-[#1F1F1F] hover:text-white disabled:opacity-50"
                      onClick={() => ask(chip)}
                    >
                      <span>{chip}</span>
                      <ArrowUpRight size={13} className="shrink-0 text-faint transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-white" />
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="space-y-5">
            {messages.map((msg, idx) => (
              <MessageBlock
                key={msg.id}
                msg={msg}
                busy={busy}
                isLast={idx === messages.length - 1}
                chatError={chatError}
                lastFailed={lastFailed}
                onRetry={ask}
                onAnswer={ask}
                onOpenPhoto={setLightbox}
              />
            ))}
          </div>
        )}
      </div>

      <div className="shrink-0 border-t border-white/10 bg-[#0D0D0D] p-3">
        {servicingOpen && (
          <ServicingComposer
            cars={allCars}
            detailers={detailers}
            busy={busy}
            onCancel={() => setServicingOpen(false)}
            onSend={(prompt) => {
              setServicingOpen(false);
              send(prompt).catch(() => undefined);
            }}
          />
        )}
        {messages.length > 0 && (
          <div className="no-scrollbar mb-2 flex gap-1.5 overflow-x-auto pb-0.5">
            {AGENT_TEMPLATES.map((chip) => (
              <button
                key={chip}
                type="button"
                disabled={busy}
                className="shrink-0 rounded-full border border-white/10 bg-[#161616] px-2.5 py-1 text-[11px] text-mute transition hover:border-white/25 hover:text-white disabled:opacity-40"
                onClick={() => ask(chip)}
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
            ask(input);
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
                ask(input);
              }
            }}
            rows={1}
            placeholder="Tell Lucky9 Agent what to do…"
            className="max-h-32 min-h-[28px] w-full resize-none bg-transparent px-1.5 py-1 text-[12.5px] leading-relaxed text-white placeholder:text-faint outline-none"
            disabled={busy}
          />
          <div className="mt-1.5 flex items-center justify-between px-1">
            <span className="text-[10.5px] text-faint">Enter to send</span>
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
      {lightbox && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-8" onClick={() => setLightbox(null)}>
          <img src={lightbox} alt="Photo evidence" className="max-h-full max-w-full rounded-md hairline" />
        </div>
      )}
    </>
  );
}

function MessageBlock({
  msg,
  busy,
  isLast,
  chatError,
  lastFailed,
  onRetry,
  onAnswer,
  onOpenPhoto,
}: {
  msg: ChatMessage;
  busy: boolean;
  isLast: boolean;
  chatError: string | null;
  lastFailed: string | null;
  onRetry: (text: string) => void;
  onAnswer: (text: string) => void;
  onOpenPhoto: (src: string) => void;
}) {
  if (msg.role === "user") {
    return (
      <div className="flex justify-end pl-8">
        <div className="rounded-2xl rounded-br-sm bg-white px-3.5 py-2 text-[12.5px] font-medium leading-relaxed text-black shadow-sm">{msg.content}</div>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <L9Mark size={16} />
        <span className="text-[11px] font-medium text-mute">Lucky9 Agent</span>
      </div>
      {msg.steps && msg.steps.length > 0 && (
        <div className="space-y-1 pl-6">
          {msg.steps.map((step) => (
            <div key={step.id} className="flex items-center gap-2 text-[11px] text-mute">
              {step.status === "working" ? (
                <Loader2 size={11} className="animate-spin text-white" />
              ) : step.status === "done" ? (
                <Check size={11} className="text-white" />
              ) : (
                <AlertCircle size={11} className="text-mute" />
              )}
              {step.status !== "done" && (
                <span className={step.status === "working" ? "text-white" : ""}>{step.status === "working" ? "working" : step.status}</span>
              )}
              <span>{step.text}</span>
            </div>
          ))}
        </div>
      )}
      {msg.pills && msg.pills.length > 0 && (
        <div className="flex flex-wrap gap-1.5 pl-6">
          {msg.pills.map((pill, i) => (
            <span
              key={i}
              className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-[11px] font-medium ${
                pill.ok ? "border-white/20 bg-white/[0.08] text-white" : "border-white/15 bg-white/[0.03] text-mute"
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
            <PhotoEvidenceCard key={photo.request_id} photo={photo} onOpen={onOpenPhoto} />
          ))}
        </div>
      )}
      <div className="pl-6">
        {msg.error ? (
          <div className="rounded-lg border border-white/15 bg-white/[0.04] p-2.5 text-xs text-mute">
            <div className="text-white">{msg.content}</div>
            {chatError && lastFailed && isLast && (
              <button type="button" className="mt-1.5 font-medium text-white underline underline-offset-2" onClick={() => onRetry(lastFailed)}>
                Retry request
              </button>
            )}
          </div>
        ) : msg.question ? null : msg.content ? (
          <MarkdownContent content={msg.content} />
        ) : busy && isLast ? (
          <div className="inline-flex items-center gap-2 py-1 text-xs text-mute">
            <Loader2 size={13} className="animate-spin text-white" />
            <span>Working through live fleet tools…</span>
          </div>
        ) : null}
      </div>
      {msg.windows && msg.windows.length > 0 && (
        <div className="pl-6">
          <AgentWindows
            windows={msg.windows.filter(
              (win) => win.kind !== "photo" || !(msg.photos || []).some((photo) => photo.request_id === win.id),
            )}
          />
        </div>
      )}
      {msg.question && msg.question.options.length > 0 && (
        <div className="pl-6">
          <QuestionCard question={msg.question} disabled={busy} answered={!isLast} onAnswer={onAnswer} />
        </div>
      )}
    </div>
  );
}

export function AgentPanel({
  open,
  overlayOnly = false,
  onClose,
}: {
  page?: string;
  open: boolean;
  overlayOnly?: boolean;
  onClose: () => void;
  pendingPrompt?: string | null;
  onPromptConsumed?: () => void;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        const isOverlayNow = overlayOnly || window.innerWidth < 768;
        if (isOverlayNow) {
          e.preventDefault();
          onClose();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, overlayOnly, onClose]);

  return (
    <>
      <button
        type="button"
        aria-label="Close AI panel"
        onClick={onClose}
        tabIndex={open ? 0 : -1}
        className={`fixed inset-0 z-30 bg-black/60 backdrop-blur-[1px] transition-opacity duration-300 ease-out motion-reduce:transition-none ${
          open ? "opacity-100" : "pointer-events-none opacity-0"
        } ${overlayOnly ? "" : "md:hidden"}`}
      />
      <aside
        aria-label="Lucky9 Agent"
        aria-hidden={!open}
        className={`fixed inset-y-0 right-0 z-40 flex h-full shrink-0 flex-col overflow-hidden border-l-2 bg-[#0D0D0D] shadow-float transition-[width,min-width,transform,border-color] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] motion-reduce:transition-none ${
          overlayOnly
            ? `w-[min(560px,100%)] border-white ${open ? "translate-x-0" : "pointer-events-none translate-x-full"}`
            : `w-[min(560px,100%)] ${
                open
                  ? "translate-x-0 border-white md:static md:z-auto md:w-[min(46%,680px)] md:min-w-[440px] md:shadow-none"
                  : "pointer-events-none translate-x-full border-white md:static md:z-auto md:w-0 md:min-w-0 md:translate-x-0 md:border-l-0 md:shadow-none"
              }`
        }`}
      >
        <div className="flex h-full w-full min-w-0 flex-col">
          <AgentConversation compact showClose onClose={onClose} />
        </div>
      </aside>
    </>
  );
}
