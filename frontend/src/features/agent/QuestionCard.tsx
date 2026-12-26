import { useEffect, useState } from "react";
import type { AgentQuestion } from "../../api/types";

export function QuestionCard({
  question,
  disabled,
  answered,
  onAnswer,
}: {
  question: AgentQuestion;
  disabled?: boolean;
  answered?: boolean;
  onAnswer: (answer: string) => void;
}) {
  const [custom, setCustom] = useState("");
  const locked = Boolean(disabled || answered);

  useEffect(() => {
    if (locked) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      const target = event.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA")) return;
      const index = Number(event.key);
      if (!Number.isInteger(index) || index < 1 || index > question.options.length) return;
      event.preventDefault();
      onAnswer(question.options[index - 1].label);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [locked, onAnswer, question.options]);

  return (
    <div className="rounded-xl border border-white/15 bg-[#161616] p-3">
      <div className="text-[10.5px] font-medium uppercase tracking-wider text-faint">Question</div>
      <div className="mt-1 text-[12.5px] font-medium leading-relaxed text-white">{question.question}</div>
      <div className="mt-2.5 space-y-1.5">
        {question.options.map((option, index) => (
          <button
            key={option.id || option.label}
            type="button"
            disabled={locked}
            onClick={() => onAnswer(option.label)}
            className="flex w-full items-start gap-2.5 rounded-lg border border-white/10 bg-[#111111] px-2.5 py-2 text-left transition hover:border-white/25 hover:bg-white/[0.04] disabled:cursor-default disabled:opacity-60"
          >
            <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border border-white/15 text-[10.5px] text-mute">
              {index + 1}
            </span>
            <span className="min-w-0">
              <span className="block text-xs text-white">{option.label}</span>
              {option.description ? <span className="mt-0.5 block text-[11px] text-mute">{option.description}</span> : null}
            </span>
          </button>
        ))}
      </div>
      {question.allow_custom !== false && (
        <form
          className="mt-2.5 flex gap-1.5"
          onSubmit={(event) => {
            event.preventDefault();
            if (!custom.trim() || locked) return;
            onAnswer(custom.trim());
          }}
        >
          <input
            value={custom}
            onChange={(event) => setCustom(event.target.value)}
            disabled={locked}
            placeholder="Or type another answer"
            className="min-w-0 flex-1 rounded-md border border-white/10 bg-[#0D0D0D] px-2 py-1.5 text-xs text-white outline-none placeholder:text-faint disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={locked || !custom.trim()}
            className="rounded-md bg-white px-2.5 py-1.5 text-[11px] font-medium text-black disabled:bg-white/10 disabled:text-white/30"
          >
            Send
          </button>
        </form>
      )}
      {!locked && question.options.length > 0 && (
        <div className="mt-2 text-[10.5px] text-faint">Press 1–{Math.min(question.options.length, 9)} to choose</div>
      )}
    </div>
  );
}
