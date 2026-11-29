import { Bot, User } from "lucide-react";

const SeatDot = ({ kind }) => (
  <span className={`grid h-7 w-7 place-items-center rounded-full border text-[10px] ${
    kind === "real" ? "border-amber-400 bg-amber-500/20 text-amber-300"
    : kind === "bot" ? "border-blue-500 bg-[#1e293b] text-blue-400"
    : "border-dashed border-zinc-600 text-zinc-600"}`}>
    {kind === "real" ? <User size={13} /> : kind === "bot" ? <Bot size={13} /> : "+"}
  </span>
);

export default function TableCard({ table, onJoin, index }) {
  const seats = [
    ...Array(table.real_players).fill("real"),
    ...Array(table.fillers).fill("bot"),
    ...Array(Math.max(0, table.free_seats)).fill("free"),
  ];
  const full = table.free_seats <= 0;
  return (
    <div
      data-testid={`table-card-${table.table_id}`}
      className="fade-up group flex min-w-[220px] flex-col gap-3 rounded-xl border border-[#243242] bg-[#111820] p-4 transition-colors hover:border-amber-500/50"
      style={{ animationDelay: `${index * 50}ms` }}
    >
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-zinc-500">#{table.table_id.split("-t")[1]}</span>
        <span data-testid={`table-online-${table.table_id}`} className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-400">
          <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />{table.seats - table.free_seats} online
        </span>
      </div>
      <div className="flex gap-1.5">{seats.map((k, i) => <SeatDot key={i} kind={k} />)}</div>
      <div className="min-h-[32px] text-xs text-zinc-400">
        {table.bots.length ? table.bots.map((b) => (
          <span key={b.name} className="mr-1.5 inline-flex items-center gap-1">
            {b.name}<span className="rounded border border-blue-500/60 px-1 text-[9px] font-bold text-blue-400">BOT</span>
          </span>
        )) : <span className="text-zinc-600">Mesa vazia</span>}
      </div>
      <button
        onClick={() => onJoin(table)}
        disabled={full}
        data-testid={`table-join-btn-${table.table_id}`}
        className="mt-auto rounded-full border border-amber-500/60 py-1.5 text-sm font-bold text-amber-400 transition-colors hover:bg-amber-500 hover:text-zinc-950 disabled:opacity-30"
      >
        {full ? "Cheia" : "Sentar"}
      </button>
    </div>
  );
}
