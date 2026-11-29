import { useState } from "react";
import { toast } from "sonner";
import { useApi, errMsg } from "@/lib/api";

const UFS = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" ");

export default function ComplianceForm({ onDone }) {
  const api = useApi();
  const [f, setF] = useState({ birth_date: "", country: "BR", state: "SP", accept_terms: false });
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const input = "w-full rounded-lg border border-[#243242] bg-[#090d10] px-3 py-2 text-sm text-zinc-100 focus:border-amber-500 focus:outline-none";

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api("post", "/me/compliance", f);
      toast.success("Verificação concluída. Mesas pagas liberadas.");
      onDone?.();
    } catch (err) {
      toast.error(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} data-testid="compliance-form" className="space-y-3 rounded-xl border border-red-500/30 bg-red-500/5 p-4">
      <div className="flex items-center gap-2">
        <span className="rounded border border-red-500/40 bg-red-500/10 px-2 py-0.5 text-xs font-bold text-red-400">18+</span>
        <p className="text-sm font-semibold text-zinc-200">Confirme idade e jurisdição</p>
      </div>
      <div className="grid grid-cols-3 gap-2">
        <label className="col-span-3 text-xs text-zinc-400 sm:col-span-1">Nascimento
          <input type="date" required value={f.birth_date} onChange={set("birth_date")} className={input} data-testid="compliance-birth-input" />
        </label>
        <label className="text-xs text-zinc-400">País
          <select value={f.country} onChange={set("country")} className={input} data-testid="compliance-country-select">
            <option value="BR">Brasil</option><option value="PT">Portugal</option><option value="OTHER">Outro</option>
          </select>
        </label>
        <label className="text-xs text-zinc-400">UF
          <select value={f.state} onChange={set("state")} className={input} data-testid="compliance-state-select">
            {UFS.map((u) => <option key={u}>{u}</option>)}
          </select>
        </label>
      </div>
      <label className="flex items-start gap-2 text-xs text-zinc-300">
        <input type="checkbox" checked={f.accept_terms} onChange={set("accept_terms")} className="mt-0.5 accent-amber-500" data-testid="compliance-terms-checkbox" />
        Declaro ter 18 anos ou mais, residir no Brasil e entender que partidas pagas envolvem risco de perda. Jogue com moderação.
      </label>
      <button disabled={busy} data-testid="compliance-submit-btn" className="w-full rounded-lg bg-zinc-100 py-2 text-sm font-bold text-zinc-950 transition-colors hover:bg-white disabled:opacity-50">
        {busy ? "Verificando..." : "Confirmar"}
      </button>
    </form>
  );
}
