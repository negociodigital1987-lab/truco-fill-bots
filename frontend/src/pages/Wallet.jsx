import { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { Show } from "@clerk/react";
import { toast } from "sonner";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import ComplianceForm from "@/components/ComplianceForm";
import { useApi, brl, errMsg } from "@/lib/api";

const TX_LABEL = { deposit: "Depósito", entry: "Entrada", prize: "Prêmio", refund: "Reembolso de entrada", deposit_refund: "Reembolso de depósito", deposit_refund_reverted: "Estorno revertido" };
const RES_LABEL = { win: "Vitória", loss: "Derrota", forfeit: "Abandono", cancelled: "Cancelada" };
const fmt = (d) => new Date(d).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

const Limits = ({ me, onSaved }) => {
  const api = useApi();
  const [f, setF] = useState({ max_entry: me.max_entry / 100, daily_loss_limit: me.daily_loss_limit / 100, self_exclude_days: 0 });
  const save = async () => {
    try {
      await api("post", "/me/limits", { max_entry: Math.round(f.max_entry * 100), daily_loss_limit: Math.round(f.daily_loss_limit * 100), self_exclude_days: Number(f.self_exclude_days) });
      toast.success("Limites atualizados");
      onSaved();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const inp = "mt-1 w-full rounded-lg border border-[#243242] bg-[#090d10] px-3 py-2 font-mono text-sm focus:border-amber-500 focus:outline-none";
  return (
    <div className="rounded-xl border border-[#243242] bg-[#111820] p-5" data-testid="limits-panel">
      <h3 className="font-display text-lg font-bold">Jogo responsável</h3>
      <p className="mb-4 text-xs text-zinc-500">Perdas hoje: <span data-testid="today-loss" className="font-mono text-zinc-300">{brl(me.today_loss)}</span>{me.self_excluded_until && ` · Pausa até ${me.self_excluded_until.slice(0, 10)}`}</p>
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="text-xs text-zinc-400">Entrada máx. por partida (R$)<input type="number" min="0.25" step="0.25" value={f.max_entry} onChange={(e) => setF({ ...f, max_entry: e.target.value })} className={inp} data-testid="limit-max-entry-input" /></label>
        <label className="text-xs text-zinc-400">Limite diário de perdas (R$)<input type="number" min="1" value={f.daily_loss_limit} onChange={(e) => setF({ ...f, daily_loss_limit: e.target.value })} className={inp} data-testid="limit-daily-loss-input" /></label>
        <label className="text-xs text-zinc-400">Pausa voluntária
          <select value={f.self_exclude_days} onChange={(e) => setF({ ...f, self_exclude_days: e.target.value })} className={inp} data-testid="limit-self-exclude-select">
            <option value={0}>Nenhuma</option><option value={1}>24 horas</option><option value={7}>7 dias</option><option value={30}>30 dias</option>
          </select>
        </label>
      </div>
      <button onClick={save} data-testid="limits-save-btn" className="mt-4 rounded-full border border-zinc-500 px-5 py-2 text-sm font-bold hover:bg-zinc-800">Salvar limites</button>
    </div>
  );
};

function WalletInner() {
  const api = useApi();
  const [me, setMe] = useState(null);
  const [hist, setHist] = useState(null);
  const [pkgs, setPkgs] = useState([]);
  const load = useCallback(() => {
    api("get", "/me").then(setMe);
    api("get", "/history").then(setHist);
  }, [api]);
  useEffect(() => { load(); api("get", "/payments/packages").then((r) => setPkgs(r.packages)); }, [load, api]);

  const deposit = async (id) => {
    try {
      const r = await api("post", "/payments/checkout", { package_id: id, origin_url: window.location.origin });
      window.location.href = r.checkout_url;
    } catch (e) { toast.error(errMsg(e)); }
  };
  const refund = async (sid) => {
    try { await api("post", `/payments/refund/${sid}`); toast.success("Reembolso solicitado"); load(); } catch (e) { toast.error(errMsg(e)); }
  };

  if (!me) return <p className="p-10 text-zinc-500">Carregando carteira...</p>;
  return (
    <main className="mx-auto max-w-5xl space-y-8 px-4 pb-24 pt-12 sm:px-8" data-testid="wallet-page">
      <div className="fade-up">
        <p className="text-xs font-bold uppercase tracking-[0.25em] text-amber-400">Carteira</p>
        <p data-testid="wallet-balance" className="mt-2 font-mono text-5xl font-bold text-zinc-50">{brl(me.balance)}</p>
        <p className="mt-2 text-xs text-zinc-500">Saldo creditado somente após confirmação do pagamento pela Stripe.</p>
      </div>
      {!me.compliance_ok ? <ComplianceForm onDone={load} /> : (
        <div>
          <h3 className="mb-3 font-display text-lg font-bold">Depositar</h3>
          <div className="grid grid-cols-3 gap-3 sm:grid-cols-6">
            {pkgs.map((p) => (
              <button key={p.id} onClick={() => deposit(p.id)} data-testid={`deposit-${p.id}-btn`}
                className="rounded-xl border border-[#243242] bg-[#111820] py-4 font-mono font-bold text-amber-400 transition-colors hover:border-amber-500 hover:bg-amber-500/10">{brl(p.amount)}</button>
            ))}
          </div>
          <p className="mt-2 text-xs text-zinc-500">Limite diário de depósito: R$ 1.000. Pagamento em ambiente de teste — use o cartão 4242 4242 4242 4242.</p>
        </div>
      )}
      <Limits me={me} onSaved={load} />
      <Tabs defaultValue="matches">
        <TabsList className="bg-[#111820]">
          <TabsTrigger value="matches" data-testid="history-matches-tab">Partidas</TabsTrigger>
          <TabsTrigger value="tx" data-testid="history-tx-tab">Movimentações</TabsTrigger>
          <TabsTrigger value="deposits" data-testid="history-deposits-tab">Depósitos</TabsTrigger>
        </TabsList>
        <TabsContent value="matches" className="divide-y divide-[#243242]">
          {hist?.matches.map((m) => (
            <div key={m.id} className="flex justify-between py-3 text-sm" data-testid={`history-match-${m.id}`}>
              <span>{fmt(m.created_at)} · {m.mode} · {m.paid ? brl(m.stake) : "Grátis"}</span>
              <span className={m.result === "win" ? "text-emerald-400" : "text-zinc-400"}>{RES_LABEL[m.result] || "Em andamento"}</span>
            </div>
          ))}
          {hist?.matches.length === 0 && <p className="py-4 text-sm text-zinc-500">Nenhuma partida ainda.</p>}
        </TabsContent>
        <TabsContent value="tx" className="divide-y divide-[#243242]">
          {hist?.transactions.map((t) => (
            <div key={t.id} className="flex justify-between py-3 text-sm">
              <span>{fmt(t.created_at)} · {TX_LABEL[t.type] || t.type}</span>
              <span className={`font-mono ${t.amount >= 0 ? "text-emerald-400" : "text-red-400"}`}>{t.amount >= 0 ? "+" : "−"}{brl(Math.abs(t.amount))}</span>
            </div>
          ))}
          {hist?.transactions.length === 0 && <p className="py-4 text-sm text-zinc-500">Sem movimentações.</p>}
        </TabsContent>
        <TabsContent value="deposits" className="divide-y divide-[#243242]">
          {hist?.deposits.map((d) => (
            <div key={d.session_id} className="flex items-center justify-between py-3 text-sm">
              <span>{fmt(d.created_at)} · {brl(d.amount)} · {d.payment_status}</span>
              {d.payment_status === "paid" && <button onClick={() => refund(d.session_id)} data-testid={`deposit-refund-${d.session_id}`} className="text-xs font-bold text-zinc-400 underline hover:text-red-400">Solicitar reembolso</button>}
            </div>
          ))}
          {hist?.deposits.length === 0 && <p className="py-4 text-sm text-zinc-500">Sem depósitos.</p>}
        </TabsContent>
      </Tabs>
    </main>
  );
}

export default function Wallet() {
  return (
    <>
      <Show when="signed-in"><WalletInner /></Show>
      <Show when="signed-out"><Navigate to="/sign-in" replace /></Show>
    </>
  );
}
