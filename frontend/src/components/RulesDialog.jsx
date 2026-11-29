import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";

const RULES = {
  paulista: {
    title: "Truco Paulista",
    items: [
      "Baralho de 40 cartas (sem 8, 9 e 10). Ordem: 4, 5, 6, 7, Q, J, K, A, 2, 3.",
      "Uma carta é virada (vira). As manilhas são as cartas do valor seguinte à vira.",
      "Força das manilhas por naipe: ♣ Paus (zap) > ♥ Copas > ♠ Espadas > ♦ Ouros.",
      "A mão vale 1 ponto. Truco sobe para 3, depois 6, 9 e 12.",
      "Melhor de 3 vazas. Empate na 1ª: vence quem ganhar a 2ª. Empate depois: vence quem fez a 1ª.",
      "Mão de onze: quem tem 11 pontos joga valendo 3, sem pedido de truco. Partida até 12.",
    ],
  },
  mineiro: {
    title: "Truco Mineiro",
    items: [
      "Baralho de 40 cartas (sem 8, 9 e 10), sem vira.",
      "Manilhas fixas: 4♣ (zap) > 7♥ (copas) > A♠ (espadilha) > 7♦ (pica-fumo).",
      "Demais cartas: 3 > 2 > A > K > J > Q > 7 > 6 > 5 > 4.",
      "A mão vale 2 pontos. Truco sobe para 4, depois 8 (seis), 10 (nove) e 12 (doze).",
      "Melhor de 3 vazas, mesmas regras de empate. Mão de onze vale 4. Partida até 12.",
    ],
  },
};

export default function RulesDialog({ mode, open, onOpenChange }) {
  const r = RULES[mode];
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent data-testid="rules-dialog" className="border-[#243242] bg-[#111820] text-zinc-200">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl">{r.title}</DialogTitle>
          <DialogDescription>Regras aplicadas nesta mesa</DialogDescription>
        </DialogHeader>
        <ul className="space-y-2 text-sm text-zinc-300">
          {r.items.map((t) => (
            <li key={t} className="flex gap-2"><span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />{t}</li>
          ))}
        </ul>
        <p className="rounded-lg border border-blue-500/30 bg-blue-500/10 p-3 text-xs text-blue-300">
          Algumas cadeiras são ocupadas por jogadores automatizados (marcados como BOT). Eles só enxergam as próprias cartas e seguem as mesmas regras.
        </p>
      </DialogContent>
    </Dialog>
  );
}
