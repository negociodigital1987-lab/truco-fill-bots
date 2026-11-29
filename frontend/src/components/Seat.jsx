import Avatar from "@/components/Avatar";
import { CardBack } from "@/components/PlayingCard";

const POS = {
  1: "right-3 top-1/2 -translate-y-1/2",
  2: "top-3 left-1/2 -translate-x-1/2",
  3: "left-3 top-1/2 -translate-y-1/2",
};

export default function Seat({ player, active, bubble }) {
  return (
    <div data-testid={`seat-${player.seat}`} className={`absolute z-10 flex flex-col items-center gap-1.5 ${POS[player.seat]}`}>
      <div className={`flex items-center gap-2 rounded-full border bg-black/50 px-2 py-1 backdrop-blur-md transition-colors sm:px-3 ${active ? "border-amber-400 shadow-[0_0_18px_rgba(245,158,11,0.45)]" : "border-white/10"}`}>
        <Avatar name={player.name} size={26} />
        <div className="leading-tight">
          <p className="text-xs font-bold text-zinc-100">{player.name}</p>
          <p className="hidden text-[10px] text-zinc-400 sm:block">{player.seat === 2 ? "Parceiro" : "Adversário"}</p>
        </div>
      </div>
      {bubble && (
        <div data-testid={`seat-bubble-${player.seat}`} className="pop-in z-30 w-max max-w-[170px] rounded-2xl border border-white/15 bg-zinc-900/95 px-3 py-1.5 text-xs text-white shadow-xl">
          {bubble}
        </div>
      )}
      <div className="hidden -space-x-5 sm:flex">
        {Array.from({ length: player.cards_left }).map((_, i) => <CardBack key={i} size="sm" />)}
      </div>
    </div>
  );
}
