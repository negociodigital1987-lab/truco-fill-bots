import Avatar from "@/components/Avatar";

export default function TableCard({ table, onJoin, index }) {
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
          <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />{table.online} online
        </span>
      </div>
      <div className="flex gap-1.5">
        {table.players.map((p) => <Avatar key={p.name} name={p.name} />)}
        {Array.from({ length: Math.max(0, table.free_seats) }).map((_, i) => (
          <span key={i} className="grid h-7 w-7 place-items-center rounded-full border border-dashed border-zinc-600 text-[10px] text-zinc-600">+</span>
        ))}
      </div>
      <div className="min-h-[32px] text-xs text-zinc-400">
        {table.players.length ? table.players.map((p) => p.name).join(", ") : <span className="text-zinc-600">Mesa vazia</span>}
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
