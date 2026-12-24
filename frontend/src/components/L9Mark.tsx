export function L9Mark({ size = 24, inverted = false }: { size?: number; inverted?: boolean }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-md font-semibold tracking-tight ${
        inverted ? "bg-black text-white" : "bg-white text-black"
      }`}
      style={{ width: size, height: size, fontSize: Math.max(9, Math.round(size * 0.42)) }}
      aria-hidden
    >
      L9
    </span>
  );
}
