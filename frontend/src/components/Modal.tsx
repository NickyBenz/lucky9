import { useEffect, type ReactNode } from "react";

export function Modal({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <button className="absolute inset-0 bg-black/55" onClick={onClose} aria-label="Close modal" />
      <div className="relative z-10 max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-[10px] border border-white/10 bg-surface p-4 shadow-float">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold">{title}</h3>
          <button className="text-mute hover:text-ink" onClick={onClose}>
            Close
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function ModalActions({
  onCancel,
  children,
}: {
  onCancel: () => void;
  children: ReactNode;
}) {
  return (
    <div className="mt-3 flex gap-2">
      <button
        type="button"
        className="flex-1 rounded-md border border-white/12 py-2 text-sm text-ink hover:bg-white/[0.04]"
        onClick={onCancel}
      >
        Cancel
      </button>
      <div className="flex-1 [&>button]:w-full">{children}</div>
    </div>
  );
}
