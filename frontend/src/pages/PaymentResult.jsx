import { useEffect, useState } from "react";
import axios from "axios";
import { Link, useSearchParams } from "react-router-dom";
import { API } from "@/lib/api";

export default function PaymentResult({ success }) {
  const [params] = useSearchParams();
  const sid = params.get("session_id");
  const [status, setStatus] = useState(success ? "checking" : "cancelled");

  useEffect(() => {
    if (!success || !sid) return;
    let n = 0;
    let stop = false;
    const poll = async () => {
      try {
        const r = (await axios.get(`${API}/payments/status/${sid}`)).data;
        if (r.payment_status === "paid") return setStatus("paid");
        if (["expired", "failed"].includes(r.payment_status)) return setStatus("failed");
      } catch {}
      if (stop) return;
      if (++n >= 15) return setStatus("timeout");
      setTimeout(poll, 2000);
    };
    poll();
    return () => { stop = true; };
  }, [success, sid]);

  const msg = {
    checking: "Confirmando pagamento com a Stripe...",
    paid: "Pagamento confirmado! Saldo creditado na carteira.",
    failed: "Pagamento não concluído. Nada foi cobrado.",
    timeout: "Ainda aguardando confirmação. O saldo aparecerá assim que a Stripe confirmar.",
    cancelled: "Depósito cancelado. Nenhum valor foi cobrado.",
  }[status];

  return (
    <main className="mx-auto max-w-lg px-4 py-24 text-center">
      <p data-testid="payment-status-text" className={`font-display text-2xl font-bold ${status === "paid" ? "text-emerald-400" : "text-zinc-200"}`}>{msg}</p>
      <Link to="/carteira" data-testid="payment-wallet-link" className="mt-8 inline-block rounded-full bg-amber-500 px-6 py-2.5 font-bold text-zinc-950 hover:bg-amber-400">Ir para a carteira</Link>
    </main>
  );
}
