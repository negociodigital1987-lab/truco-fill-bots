const COLORS = ["#f59e0b", "#10b981", "#3b82f6", "#ef4444", "#a855f7", "#ec4899", "#14b8a6", "#f97316"];

const hash = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);

export default function Avatar({ name, size = 28, ring }) {
  const clean = name.replace(/[^A-Za-zÀ-ÿ ]/g, " ").trim();
  const initials = clean.split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase() || "?";
  const bg = COLORS[hash(name) % COLORS.length];
  return (
    <span
      className={`grid shrink-0 place-items-center rounded-full font-display font-black text-zinc-950 ${ring ? "ring-2 ring-amber-400" : ""}`}
      style={{ width: size, height: size, background: bg, fontSize: size * 0.38 }}
    >
      {initials}
    </span>
  );
}
