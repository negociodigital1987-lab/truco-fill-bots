const SUIT = {
  ouros: { sym: "♦", color: "#ea580c" },
  espadas: { sym: "♠", color: "#0f172a" },
  copas: { sym: "♥", color: "#dc2626" },
  paus: { sym: "♣", color: "#047857" },
};

const SIZES = {
  sm: "w-10 h-14 text-xs",
  md: "w-14 h-20 sm:w-16 sm:h-24 text-sm",
  lg: "w-16 h-24 sm:w-20 sm:h-28 md:w-24 md:h-36 text-base",
};

export const CardBack = ({ size = "sm", testId }) => (
  <div data-testid={testId} className={`${SIZES[size]} card-back rounded-md border-2 border-amber-500/40 shadow-lg`} />
);

export default function PlayingCard({ card, size = "md", onClick, disabled, testId, className = "" }) {
  const s = SUIT[card.s];
  const interactive = onClick && !disabled;
  return (
    <button
      type="button"
      data-testid={testId}
      onClick={interactive ? onClick : undefined}
      disabled={!interactive}
      className={`${SIZES[size]} relative flex flex-col justify-between rounded-lg border border-[#d4cebe] bg-[#fcfbf7] p-1.5 font-display font-black shadow-[0_8px_24px_-4px_rgba(0,0,0,0.45)] transition-transform duration-200 ${interactive ? "cursor-pointer hover:-translate-y-3" : "cursor-default"} ${disabled && onClick ? "opacity-70" : ""} ${className}`}
      style={{ color: s.color }}
    >
      {card.manilha && (
        <span className="absolute -right-2 -top-2 rounded bg-amber-400 px-1.5 py-0.5 text-[10px] font-black text-zinc-950 shadow">MANILHA</span>
      )}
      <span className="leading-none">{card.r}<br />{s.sym}</span>
      <span className="self-center text-[1.8em] leading-none">{s.sym}</span>
      <span className="rotate-180 self-end leading-none">{card.r}<br />{s.sym}</span>
    </button>
  );
}
