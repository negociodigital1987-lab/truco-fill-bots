import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import ComplianceForm from "@/components/ComplianceForm";
import { useApi, brl, errMsg } from "@/lib/api";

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
  const [agree, setAgree] = useState(false);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const stake = target?.stake;

  const loadMe = () => api("get", "/me").then(setMe).catch(() => {});
  useEffect(() => { if (target) { setError(null); setAgree(false); loadMe(); } }, [target]); // eslint-disable-line

  if (!target) return null;
  const paid = stake.paid;

  const join = async () => {
    setBusy(true);
    setError(null);
    try {
      const m = await api("post", "/matches", { mode, table_id: target.table.table_id });
      navigate(`/mesa/${m.id}`, { state: { match: m } });
    } catch (e) {
      setError({ text: errMsg(e), code: e?.response?.data?.detail?.code });
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent data-testid="join-dialog" className="max-h-[90vh] overflow-y-auto border-[#243242] bg-[#111820] text-zinc-200">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl">Mesa {stake.label} · {mode === "paulista" ? "Paulista" : "Mineiro"}</DialogTitle>
          <DialogDescription>Você + 1 parceiro BOT contra 2 adversários BOT. Partida até 12 pontos.</DialogDescription>
        </DialogHeader>
        <div className="divide-y divide-[#243242] rounded-xl border border-[#243242] bg-[#090d10] px-4">
          <Row label="Entrada" value={paid ? brl(stake.stake) : "Grátis"} testId="join-entry-value" />
          {paid && <Row label={`Taxa da casa (${stake.rake_pct}% do pote)`} value={brl(stake.stake * 2 - stake.prize)} testId="join-rake-value" />}
          {paid && <Row label="Prêmio se vencer" value={brl(stake.prize)} testId="join-prize-value" strong />}
          {paid && me && <Row label="Seu saldo" value={brl(me.balance)} testId="join-balance-value" />}
        </div>
        {paid && (
          <div className="space-y-3 text-xs text-zinc-400">
            <p>Condições: a entrada é debitada ao sentar. Cancelar antes da primeira carta devolve 100% da entrada. Abandonar depois conta como derrota. Limite: 1 partida paga por vez.</p>
            {me && !me.compliance_ok && <ComplianceForm onDone={loadMe} />}
            {me?.compliance_ok && (
              <label className="flex items-start gap-2 text-zinc-300">
                <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} className="mt-0.5 accent-amber-500" data-testid="join-confirm-checkbox" />
                Entendo os valores acima, que jogo contra jogadores automatizados e que posso perder a entrada.
              </label>
            )}
            <p className="text-red-400/80">Jogo responsável: apenas para maiores de 18 anos. Defina limites na carteira.</p>
          </div>
        )}
        {error && (
          <div data-testid="join-error" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">
            {error.text}
            {error.code === "balance" && <Link to="/carteira" className="ml-1 font-bold underline" data-testid="join-deposit-link">Depositar</Link>}
          </div>
        )}
        <button
          onClick={join}
          disabled={busy || (paid && (!me?.compliance_ok || !agree))}
          data-testid="join-confirm-btn"
          className="w-full rounded-full bg-amber-500 py-3 font-display font-black uppercase tracking-wider text-zinc-950 transition-colors hover:bg-amber-400 disabled:opacity-40"
        >
          {busy ? "Sentando..." : paid ? `Pagar ${brl(stake.stake)} e sentar` : "Sentar na mesa"}
        </button>
      </DialogContent>
    </Dialog>
  );
}
