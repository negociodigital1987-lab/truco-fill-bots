const BTN = {
  TRUCO: "bg-amber-500 hover:bg-amber-400 text-zinc-950",
  SEIS: "bg-orange-600 hover:bg-orange-500 text-white",
  NOVE: "bg-red-600 hover:bg-red-500 text-white",
  DOZE: "bg-purple-600 hover:bg-purple-500 text-white",
};
const base = "rounded-full px-5 py-2.5 font-display text-sm font-black uppercase tracking-wider transition-colors disabled:opacity-30";

export default function ActionBar({ view, busy, onAction }) {
  if (view.status !== "playing") return null;
  if (view.must_respond) {
    const next = { TRUCO: "SEIS", SEIS: "NOVE", NOVE: "DOZE" }[view.pending.name];
    return (
      <div data-testid="respond-bar" className="pop-in flex flex-wrap items-center justify-center gap-3">
        <span className="font-display font-black uppercase text-amber-400">{view.pending.name}! Vale {view.pending.value}</span>
        <button disabled={busy} onClick={() => onAction({ type: "respond", answer: "accept" })} data-testid="respond-accept-btn" className={`${base} bg-emerald-500 text-zinc-950 hover:bg-emerald-400`}>Aceitar</button>
        <button disabled={busy} onClick={() => onAction({ type: "respond", answer: "refuse" })} data-testid="respond-refuse-btn" className={`${base} border border-zinc-600 text-zinc-200 hover:bg-zinc-800`}>Correr</button>
        {view.can_reraise && next && (
          <button disabled={busy} onClick={() => onAction({ type: "respond", answer: "raise" })} data-testid="respond-raise-btn" className={`${base} ${BTN[next]}`}>{next}!</button>
        )}
      </div>
    );
  }
  return (
    <div className="flex items-center justify-center gap-3">
      {view.truco_label && (
        <button disabled={busy || !view.can_truco} onClick={() => onAction({ type: "truco" })} data-testid="truco-call-btn" className={`${base} ${BTN[view.truco_label]}`}>
          {view.truco_label}!
        </button>
      )}
      <span data-testid="turn-indicator" className="text-xs text-zinc-400">
        {busy ? "Aguardando jogadas..." : view.can_play ? "Sua vez: escolha uma carta" : "Vez de outro jogador"}
      </span>
    </div>
  );
}
