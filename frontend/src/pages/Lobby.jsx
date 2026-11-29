import { useEffect, useState } from "react";
import axios from "axios";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "@clerk/react";
import { BookOpen, Bot, Users, ArrowRight } from "lucide-react";
import TableCard from "@/components/TableCard";
import JoinDialog from "@/components/JoinDialog";
import RulesDialog from "@/components/RulesDialog";
import { API, brl, useApi } from "@/lib/api";

const ModeToggle = ({ mode, setMode }) => (
  <div className="inline-flex rounded-full border border-[#243242] bg-[#111820] p-1">
    {["paulista", "mineiro"].map((m) => (
      <button key={m} onClick={() => setMode(m)} data-testid={`mode-${m}-btn`}
        className={`rounded-full px-5 py-2 text-sm font-bold capitalize transition-colors ${mode === m ? "bg-amber-500 text-zinc-950" : "text-zinc-400 hover:text-zinc-100"}`}>
        Truco {m}
      </button>
    ))}
  </div>
);

const StakeRow = ({ s, onJoin }) => (
  <section data-testid={`stake-section-${s.stake}`} className="border-t border-[#243242] py-8">
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 className="font-display text-2xl font-extrabold tracking-tight">
          <span className={s.paid ? "font-mono text-amber-400" : "text-emerald-400"}>{s.label}</span>
          {s.paid && <span className="ml-3 text-sm font-medium text-zinc-500">prêmio {brl(s.prize)}</span>}
        </h2>
        <p className="mt-1 flex gap-4 text-xs text-zinc-400">
          <span data-testid={`stake-online-${s.stake}`} className="inline-flex items-center gap-1 font-bold text-emerald-400">
            <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />{s.total_real + s.total_fillers} online
          </span>
          <span className="inline-flex items-center gap-1"><Users size={12} /> {s.total_real} pessoas</span>
          <span className="inline-flex items-center gap-1 text-blue-400"><Bot size={12} /> {s.total_fillers} bots (limite {s.filler_limit})</span>
        </p>
      </div>
      {s.paid && <span className="rounded border border-red-500/40 bg-red-500/10 px-2 py-0.5 text-xs font-bold text-red-400">18+ · dinheiro real</span>}
    </div>
    <div className="flex gap-4 overflow-x-auto pb-2">
      {s.tables_list.map((t, i) => <TableCard key={t.table_id} table={t} index={i} onJoin={(table) => onJoin(s, table)} />)}
    </div>
  </section>
);

export default function Lobby() {
  const { isSignedIn } = useAuth();
  const api = useApi();
  const navigate = useNavigate();
  const [mode, setMode] = useState("paulista");
  const [data, setData] = useState(null);
  const [filter, setFilter] = useState("all");
  const [rules, setRules] = useState(false);
  const [target, setTarget] = useState(null);
  const [active, setActive] = useState(null);

  useEffect(() => {
    const load = () => axios.get(`${API}/lobby`).then((r) => setData(r.data)).catch(() => {});
    load();
    const id = setInterval(load, 20000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (isSignedIn) api("get", "/matches/active").then((r) => setActive(r.match)).catch(() => {});
  }, [isSignedIn, api]);

  const onJoin = (stake, table) => (isSignedIn ? setTarget({ stake, table }) : navigate("/sign-in"));
  const stakes = (data?.stakes || []).filter((s) => filter === "all" || (filter === "free" ? !s.paid : s.paid));

  return (
    <main className="mx-auto max-w-7xl px-4 pb-24 pt-12 sm:px-8">
      <div className="fade-up max-w-3xl">
        <p className="mb-3 text-xs font-bold uppercase tracking-[0.25em] text-amber-400">Mesas abertas agora</p>
        <h1 className="font-display text-4xl font-black tracking-tight sm:text-5xl lg:text-6xl">
          Sentou, jogou. <span className="text-emerald-400">Mesa nunca vazia.</span>
        </h1>
        <p className="mt-5 text-base text-zinc-400 md:text-lg">
          Jogadores automatizados completam as cadeiras para você não esperar. Todo bot é identificado com o selo <span className="rounded border border-blue-500/60 px-1 text-xs font-bold text-blue-400">BOT</span>.
        </p>
      </div>

      {active && (
        <Link to={`/mesa/${active.id}`} data-testid="lobby-resume-match-link"
          className="mt-8 flex items-center justify-between rounded-xl border border-amber-500/50 bg-amber-500/10 p-4 text-sm font-semibold text-amber-300 transition-colors hover:bg-amber-500/20">
          Você tem uma partida em andamento ({active.view.scores[0]} x {active.view.scores[1]}). Voltar à mesa <ArrowRight size={16} />
        </Link>
      )}

      <div className="mt-10 flex flex-wrap items-center gap-4">
        <ModeToggle mode={mode} setMode={setMode} />
        <button onClick={() => setRules(true)} data-testid="lobby-rules-btn" className="inline-flex items-center gap-2 text-sm font-semibold text-zinc-300 hover:text-amber-400">
          <BookOpen size={16} /> Regras do {mode}
        </button>
        <div className="ml-auto flex gap-2 text-sm">
          {[["all", "Todas"], ["free", "Grátis"], ["paid", "Pagas"]].map(([k, l]) => (
            <button key={k} onClick={() => setFilter(k)} data-testid={`lobby-filter-${k}-btn`}
              className={`rounded-full border px-3 py-1 transition-colors ${filter === k ? "border-zinc-200 text-zinc-100" : "border-[#243242] text-zinc-500 hover:text-zinc-200"}`}>{l}</button>
          ))}
        </div>
      </div>
      {data && (
        <p className="mt-3 flex items-center gap-3 text-xs text-zinc-500" data-testid="lobby-day-factor">
          <span data-testid="lobby-total-online" className="inline-flex items-center gap-1.5 font-bold text-emerald-400">
            <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
            {data.stakes.reduce((a, s) => a + s.total_real + s.total_fillers, 0)} online agora
          </span>
          Movimento do horário: {Math.round(data.day_factor * 100)}%
        </p>
      )}

      <div className="mt-6">
        {!data && <p className="py-10 text-zinc-500" data-testid="lobby-loading">Carregando mesas...</p>}
        {stakes.map((s) => <StakeRow key={s.stake} s={s} onJoin={onJoin} />)}
      </div>

      <RulesDialog mode={mode} open={rules} onOpenChange={setRules} />
      <JoinDialog target={target} mode={mode} onClose={() => setTarget(null)} />
    </main>
  );
}
