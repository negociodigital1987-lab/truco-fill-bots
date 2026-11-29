import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { useApi, pts, errMsg } from "@/lib/api";

const Row = ({ label, value, testId, strong }) => (
  <div className="flex items-center justify-between py-1.5 text-sm">
    <span className="text-zinc-400">{label}</span>
    <span data-testid={testId} className={`font-mono font-bold ${strong ? "text-amber-400" : "text-zinc-100"}`}>{value}</span>
  </div>
);

export default function JoinDialog({ target, mode, onClose }) {
  const api = useApi();
  const navigate = useNavigate();
  const [me, setMe] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (target) { setError(null); api("get", "/me").then(setMe).catch(() => {}); }
  }, [target, api]);

  if (!target) return null;
  const { stake } = target;

  const join = async () => {
    setBusy(true);
    setError(null);
    try {
      const m = await api("post", "/matches", { mode, table_id: target.table.table_id });
      navigate(`/mesa/${m.id}`, { state: { match: m } });
    } catch (e) {
      setError(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent data-testid="join-dialog" className="border-[#243242] bg-[#111820] text-zinc-200">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl">Mesa {stake.label} · {mode === "paulista" ? "Paulista" : "Mineiro"}</DialogTitle>
          <DialogDescription>Você e seu parceiro contra 2 adversários. Partida até 12 pontos.</DialogDescription>
        </DialogHeader>
        <div className="divide-y divide-[#243242] rounded-xl border border-[#243242] bg-[#090d10] px-4">
          <Row label="Entrada" value={stake.paid ? pts(stake.stake) : "Grátis (treino)"} testId="join-entry-value" />
          {stake.paid && <Row label="Prêmio se vencer" value={pts(stake.prize)} testId="join-prize-value" strong />}
          {me && <Row label="Seus pontos" value={pts(me.balance)} testId="join-balance-value" />}
        </div>
        {stake.paid && <p className="text-xs text-zinc-500">Pontos não têm valor em dinheiro. Cancelar antes da primeira carta devolve a entrada; abandonar conta como derrota.</p>}
        {error && (
          <div data-testid="join-error" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">
            {error} <Link to="/pontos" className="font-bold underline" data-testid="join-points-link">Ver pontos</Link>
          </div>
        )}
        <button onClick={join} disabled={busy} data-testid="join-confirm-btn"
          className="w-full rounded-full bg-amber-500 py-3 font-display font-black uppercase tracking-wider text-zinc-950 transition-colors hover:bg-amber-400 disabled:opacity-40">
          {busy ? "Sentando..." : "Sentar na mesa"}
        </button>
      </DialogContent>
    </Dialog>
  );
}
