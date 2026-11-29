import { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { Show } from "@clerk/react";
import { toast } from "sonner";
import { Gift } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useApi, pts, errMsg } from "@/lib/api";

const TX_LABEL = { entry: "Entrada", prize: "Prêmio", refund: "Devolução de entrada", bonus: "Bônus diário" };
const RES_LABEL = { win: "Vitória", loss: "Derrota", forfeit: "Abandono", cancelled: "Cancelada" };
const fmt = (d) => new Date(d).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

function PointsInner() {
  const api = useApi();
  const [me, setMe] = useState(null);
  const [hist, setHist] = useState(null);
  const load = useCallback(() => {
    api("get", "/me").then(setMe);
    api("get", "/history").then(setHist);
  }, [api]);
  useEffect(() => { load(); }, [load]);

  const claim = async () => {
    try { await api("post", "/points/daily"); toast.success(`+${pts(me.daily_bonus)} na conta!`); load(); } catch (e) { toast.error(errMsg(e)); }
  };

  if (!me) return <p className="p-10 text-zinc-500">Carregando...</p>;
  return (
    <main className="mx-auto max-w-5xl space-y-8 px-4 pb-24 pt-12 sm:px-8" data-testid="points-page">
      <div className="fade-up flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.25em] text-amber-400">Seus pontos</p>
          <p data-testid="points-balance" className="mt-2 font-mono text-5xl font-bold text-zinc-50">{pts(me.balance)}</p>
          <p className="mt-2 text-xs text-zinc-500">Pontos são gratuitos e não têm valor em dinheiro.</p>
        </div>
        <button onClick={claim} disabled={!me.bonus_available} data-testid="daily-bonus-btn"
          className="inline-flex items-center gap-2 rounded-full bg-amber-500 px-6 py-3 font-bold text-zinc-950 transition-colors hover:bg-amber-400 disabled:opacity-40">
          <Gift size={18} /> {me.bonus_available ? `Resgatar bônus diário (+${pts(me.daily_bonus)})` : "Bônus resgatado hoje"}
        </button>
      </div>
      <Tabs defaultValue="matches">
        <TabsList className="bg-[#111820]">
          <TabsTrigger value="matches" data-testid="history-matches-tab">Partidas</TabsTrigger>
          <TabsTrigger value="tx" data-testid="history-tx-tab">Movimentações</TabsTrigger>
        </TabsList>
        <TabsContent value="matches" className="divide-y divide-[#243242]">
          {hist?.matches.map((m) => (
            <div key={m.id} className="flex justify-between py-3 text-sm" data-testid={`history-match-${m.id}`}>
              <span>{fmt(m.created_at)} · {m.mode} · {m.paid ? pts(m.stake) : "Treino"}</span>
              <span className={m.result === "win" ? "text-emerald-400" : "text-zinc-400"}>{RES_LABEL[m.result] || "Em andamento"}</span>
            </div>
          ))}
          {hist?.matches.length === 0 && <p className="py-4 text-sm text-zinc-500">Nenhuma partida ainda.</p>}
        </TabsContent>
        <TabsContent value="tx" className="divide-y divide-[#243242]">
          {hist?.transactions.map((t) => (
            <div key={t.id} className="flex justify-between py-3 text-sm">
              <span>{fmt(t.created_at)} · {TX_LABEL[t.type] || t.type}</span>
              <span className={`font-mono ${t.amount >= 0 ? "text-emerald-400" : "text-red-400"}`}>{t.amount >= 0 ? "+" : "−"}{pts(Math.abs(t.amount))}</span>
            </div>
          ))}
          {hist?.transactions.length === 0 && <p className="py-4 text-sm text-zinc-500">Sem movimentações.</p>}
        </TabsContent>
      </Tabs>
    </main>
  );
}

export default function Points() {
  return (
    <>
      <Show when="signed-in"><PointsInner /></Show>
      <Show when="signed-out"><Navigate to="/sign-in" replace /></Show>
    </>
  );
}
