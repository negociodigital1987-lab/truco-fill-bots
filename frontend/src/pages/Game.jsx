import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useParams, Link } from "react-router-dom";
import { Show } from "@clerk/react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import PlayingCard from "@/components/PlayingCard";
import Seat from "@/components/Seat";
import ActionBar from "@/components/ActionBar";
import { useApi, brl, errMsg } from "@/lib/api";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const TRICK_POS = { 0: "translate-y-12 sm:translate-y-14", 1: "translate-x-11 sm:translate-x-20", 2: "-translate-y-12 sm:-translate-y-14", 3: "-translate-x-11 sm:-translate-x-20" };
const TEAM = (t) => (t === 0 ? "Nós" : t === 1 ? "Eles" : "Empate");

const bannerFor = (ev, name) => {
  if (ev.kind === "call") return `${name} pediu ${ev.call}!`;
  if (ev.kind === "accept") return `${name} aceitou!`;
  if (ev.kind === "refuse") return `${name} correu!`;
  if (ev.kind === "trick_end") return `Vaza: ${TEAM(ev.trick_winner)}`;
  if (ev.kind === "hand_end") return ev.hand_winner === -1 ? "Mão empatada" : `+${ev.points} para ${TEAM(ev.hand_winner)}`;
  return null;
};

const Score = ({ view, stake, paid }) => (
  <div data-testid="score-panel" className="flex items-center gap-4 rounded-xl border border-[#243242] bg-[#111820] px-4 py-2">
    <div className="text-center"><p className="text-[10px] uppercase text-zinc-500">Nós</p><p data-testid="score-us" className="font-mono text-2xl font-bold text-emerald-400">{view.scores[0]}</p></div>
    <span className="text-zinc-600">×</span>
    <div className="text-center"><p className="text-[10px] uppercase text-zinc-500">Eles</p><p data-testid="score-them" className="font-mono text-2xl font-bold text-red-400">{view.scores[1]}</p></div>
    <div className="ml-2 border-l border-[#243242] pl-4 text-xs text-zinc-400">
      <p>Mão {view.hand_no} · vale <span data-testid="hand-value" className="font-mono font-bold text-amber-400">{view.value}</span>{view.eleven && " (mão de onze)"}</p>
      <p>Vazas: <span data-testid="tricks-summary">{view.tricks.map(TEAM).join(" · ") || "—"}</span></p>
      <p>{paid ? `Mesa ${brl(stake)}` : "Mesa grátis"} · {view.mode === "paulista" ? "Paulista" : "Mineiro"}</p>
    </div>
  </div>
);

export default function Game() {
  const { matchId } = useParams();
  const { state } = useLocation();
  const navigate = useNavigate();
  const api = useApi();
  const [match, setMatch] = useState(null);
  const [view, setView] = useState(null);
  const [busy, setBusy] = useState(false);
  const [bubbles, setBubbles] = useState({});
  const [banner, setBanner] = useState(null);
  const started = useRef(false);

  const say = (seat, text) => {
    setBubbles((b) => ({ ...b, [seat]: text }));
    setTimeout(() => setBubbles((b) => (b[seat] === text ? { ...b, [seat]: null } : b)), 2600);
  };

  const playback = useCallback(async (m) => {
    setBusy(true);
    for (const ev of m.events) {
      await sleep(ev.delay);
      setView(ev.view);
      const name = ev.view.players[ev.seat ?? 0]?.name;
      if (ev.text && ev.seat) say(ev.seat, ev.text);
      const b = bannerFor(ev, ev.seat === 0 ? "Você" : name);
      if (b) setBanner({ text: b, key: Math.random() });
      if (["trick_end", "hand_end", "match_end"].includes(ev.kind)) await sleep(1300);
    }
    setMatch(m);
    setView(m.view);
    setBusy(false);
  }, []);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (state?.match?.id === matchId) playback(state.match);
    else api("get", `/matches/${matchId}`).then(playback).catch(() => toast.error("Partida não encontrada"));
  }, [matchId, state, api, playback]);

  const act = async (action) => {
    setBusy(true);
    try {
      await playback(await api("post", `/matches/${matchId}/action`, action));
    } catch (e) {
      toast.error(errMsg(e));
      setBusy(false);
    }
  };

  const leave = async () => {
    try {
      const r = await api("post", `/matches/${matchId}/cancel`);
      toast.success(r.status === "cancelled" ? (r.refunded ? "Partida cancelada. Entrada reembolsada." : "Partida cancelada.") : "Você abandonou a partida.");
      navigate("/");
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  if (!view || !match) return <p className="p-10 text-zinc-500" data-testid="game-loading">Embaralhando...</p>;
  const finished = match.status !== "playing";
  const won = match.result === "win";

  return (
    <main className="mx-auto max-w-6xl px-3 pb-16 pt-6 sm:px-6" data-testid="game-page">
      <Show when="signed-out"><p className="text-zinc-400">Entre para jogar.</p></Show>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <Score view={view} stake={match.stake} paid={match.paid} />
        {!finished && (
          <button onClick={leave} data-testid="game-leave-btn" className="rounded-full border border-zinc-700 px-4 py-1.5 text-xs font-semibold text-zinc-400 transition-colors hover:border-red-500 hover:text-red-400">
            {view.cards_played === 0 ? (match.paid ? "Cancelar e reembolsar" : "Sair da mesa") : "Abandonar (derrota)"}
          </button>
        )}
      </div>

      <div className="felt relative mx-auto h-[480px] w-full overflow-hidden rounded-[50px] border-[8px] border-[#22160d] sm:h-[540px]" data-testid="game-table">
        {view.vira && (
          <div data-testid="vira-box" className="absolute bottom-16 left-4 z-20 flex items-center gap-3 sm:bottom-auto sm:left-5 sm:top-5 rounded-xl border border-white/10 bg-black/40 px-3 py-2 backdrop-blur-md">
            <PlayingCard card={view.vira} size="sm" testId="vira-card" />
            <div className="text-xs"><p className="text-zinc-400">Vira</p><p className="font-bold text-amber-400">Manilha: {view.manilha}</p></div>
          </div>
        )}
        {view.mode === "mineiro" && (
          <div className="absolute bottom-16 left-4 z-20 rounded-xl sm:bottom-auto sm:left-5 sm:top-5 border border-white/10 bg-black/40 px-3 py-2 text-xs text-zinc-300 backdrop-blur-md">Manilhas: 4♣ · 7♥ · A♠ · 7♦</div>
        )}
        {view.players.filter((p) => p.seat !== 0).map((p) => (
          <Seat key={p.seat} player={p} active={!finished && view.turn === p.seat && !view.pending} bubble={bubbles[p.seat]} />
        ))}
        <div className="absolute inset-0 flex items-center justify-center">
          {view.trick.map((t) => (
            <div key={`${t.seat}-${t.card.r}${t.card.s}`} className={`pop-in absolute ${TRICK_POS[t.seat]}`}>
              <PlayingCard card={t.card} size="md" testId={`trick-card-seat-${t.seat}`} />
            </div>
          ))}
        </div>
        {banner && (
          <div key={banner.key} data-testid="game-banner" className="banner-in pointer-events-none absolute inset-x-0 top-1/3 z-30 text-center font-display text-3xl font-black uppercase tracking-wider text-amber-400 drop-shadow-[0_2px_10px_rgba(245,158,11,0.5)] sm:text-4xl">
            {banner.text}
          </div>
        )}
        {view.pending && view.pending.by_team === 0 && (
          <p className="absolute bottom-4 left-1/2 z-20 -translate-x-1/2 text-xs text-amber-300">Aguardando resposta ao {view.pending.name}...</p>
        )}
      </div>

      <div className="relative z-20 -mt-14 flex justify-center gap-3" data-testid="my-hand">
        {view.my_cards.map((c, i) => (
          <PlayingCard key={`${c.r}${c.s}`} card={c} size="lg" testId={`card-user-${i}`}
            disabled={busy || !view.can_play} onClick={() => act({ type: "play", index: i })} />
        ))}
      </div>
      <div className="mt-6"><ActionBar view={view} busy={busy} onAction={act} /></div>
      <p className="mt-6 text-center text-[11px] text-zinc-500">Os demais jogadores desta mesa são automatizados (BOT) e só conhecem as próprias cartas.</p>

      <Dialog open={finished && !busy}>
        <DialogContent data-testid="result-dialog" className="border-[#243242] bg-[#111820] text-zinc-200 [&>button]:hidden">
          <DialogHeader>
            <DialogTitle className={`font-display text-4xl font-black ${won ? "text-emerald-400" : "text-red-400"}`} data-testid="result-title">
              {match.result === "forfeit" ? "Partida abandonada" : won ? "Vitória!" : "Derrota"}
            </DialogTitle>
            <DialogDescription>Placar final {view.scores[0]} × {view.scores[1]}</DialogDescription>
          </DialogHeader>
          {match.paid && (
            <p data-testid="result-money" className="font-mono text-lg font-bold">
              {won ? `+ ${brl(match.prize)} creditados na carteira` : `− ${brl(match.stake)} (entrada)`}
            </p>
          )}
          <div className="flex gap-3">
            <Link to="/" data-testid="result-lobby-link" className="flex-1 rounded-full bg-amber-500 py-2.5 text-center font-bold text-zinc-950 hover:bg-amber-400">Voltar às mesas</Link>
            <Link to="/carteira" data-testid="result-wallet-link" className="flex-1 rounded-full border border-zinc-600 py-2.5 text-center font-bold text-zinc-200 hover:bg-zinc-800">Histórico</Link>
          </div>
        </DialogContent>
      </Dialog>
    </main>
  );
}
