import { Bot } from "lucide-react";
import { CardBack } from "@/components/PlayingCard";

const POS = {
  1: "right-3 top-1/2 -translate-y-1/2",
  2: "top-3 left-1/2 -translate-x-1/2",
  3: "left-3 top-1/2 -translate-y-1/2",
};

export default function Seat({ player, active, bubble }) {
  return (
    <div data-testid={`seat-${player.seat}`} className={`absolute z-10 flex flex-col items-center gap-1.5 ${POS[player.seat]}`}>
      {bubble && (
        <div data-testid={`seat-bubble-${player.seat}`} className="pop-in absolute -top-11 z-30 w-max max-w-[180px] rounded-2xl border border-blue-400/40 bg-zinc-900/95 px-3 py-1.5 text-xs text-white shadow-xl">
          {bubble}
        </div>
      )}
      <div className={`flex items-center gap-2 rounded-full border bg-black/50 px-3 py-1 backdrop-blur-md transition-colors ${active ? "border-amber-400 shadow-[0_0_18px_rgba(245,158,11,0.45)]" : "border-white/10"}`}>
        <span className="hidden h-7 w-7 place-items-center sm:grid rounded-full border-2 border-blue-500 bg-[#1e293b] text-blue-400"><Bot size={14} /></span>
        <div className="leading-tight">
          <p className="text-xs font-bold text-zinc-100">
            {player.name} <span className="ml-0.5 rounded border border-blue-500/60 px-1 text-[9px] text-blue-400">BOT</span>
          </p>
          <p className="hidden text-[10px] text-zinc-400 sm:block">{player.seat === 2 ? "Parceiro" : "Adversário"} · {player.profile}</p>
        </div>
      </div>
      <div className="hidden -space-x-5 sm:flex">
        {Array.from({ length: player.cards_left }).map((_, i) => <CardBack key={i} size="sm" />)}
      </div>
    </div>
  );
}
