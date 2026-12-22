import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export function MarkdownContent({ content, compact = false }: { content: string; compact?: boolean }) {
  if (!content) return null;

  return (
    <div className={compact ? "space-y-2 text-xs leading-relaxed text-[#D4D4D8]" : "space-y-2.5 text-[12.5px] leading-relaxed text-[#E4E4E7]"}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: ({ children }) => <p className="leading-relaxed">{children}</p>,
          strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
          em: ({ children }) => <em className="italic text-[#A1A1AA]">{children}</em>,
          h1: ({ children }) => <h3 className="pt-1 text-xs font-semibold uppercase tracking-wider text-white">{children}</h3>,
          h2: ({ children }) => <h3 className="pt-1 text-xs font-semibold uppercase tracking-wider text-white">{children}</h3>,
          h3: ({ children }) => <h4 className="pt-0.5 text-xs font-semibold text-white">{children}</h4>,
          ul: ({ children }) => <ul className="list-disc space-y-1 pl-4 marker:text-[#71717A]">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal space-y-1 pl-4 marker:text-[#71717A]">{children}</ol>,
          li: ({ children }) => <li className="leading-relaxed">{children}</li>,
          hr: () => <hr className="border-white/10" />,
          blockquote: ({ children }) => (
            <blockquote className="border-l-2 border-white/25 pl-3 text-xs text-[#A1A1AA]">{children}</blockquote>
          ),
          code: ({ className, children }) => {
            const isBlock = Boolean(className);
            if (isBlock) {
              return (
                <pre className="overflow-x-auto rounded-lg border border-white/10 bg-[#09090B] p-2.5 font-mono text-[11px] text-[#E4E4E7]">
                  <code>{children}</code>
                </pre>
              );
            }
            return (
              <code className="rounded border border-white/12 bg-white/[0.06] px-1 py-0.5 font-mono text-[11px] text-white">
                {children}
              </code>
            );
          },
          table: ({ children }) => (
            <div className="my-2 overflow-x-auto rounded-lg border border-white/10 bg-[#09090B]">
              <table className="w-full border-collapse text-left text-[11.5px]">{children}</table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="border-b border-white/10 bg-white/[0.04] text-[10px] uppercase tracking-wider text-[#A1A1AA]">
              {children}
            </thead>
          ),
          tbody: ({ children }) => <tbody className="divide-y divide-white/[0.06]">{children}</tbody>,
          tr: ({ children }) => <tr className="hover:bg-white/[0.02]">{children}</tr>,
          th: ({ children }) => <th className="px-2.5 py-1.5 font-medium text-[#D4D4D8]">{children}</th>,
          td: ({ children }) => <td className="px-2.5 py-1.5 align-top tabular text-[#E4E4E7]">{children}</td>,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
