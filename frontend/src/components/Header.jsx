import { Link, NavLink } from "react-router-dom";
import { Show, SignInButton, UserButton } from "@clerk/react";
import { Spade, Wallet } from "lucide-react";

const navCls = ({ isActive }) =>
  `text-sm font-semibold transition-colors ${isActive ? "text-amber-400" : "text-zinc-400 hover:text-zinc-100"}`;

export default function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-[#243242] bg-[#090d10]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-8">
        <Link to="/" data-testid="header-logo-link" className="flex items-center gap-2">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-amber-500 text-zinc-950"><Spade size={20} /></span>
          <span className="font-display text-lg font-extrabold tracking-tight">Truco<span className="text-amber-400">Online</span></span>
        </Link>
        <nav className="flex items-center gap-5">
          <NavLink to="/" end className={navCls} data-testid="nav-lobby-link">Mesas</NavLink>
          <Show when="signed-in">
            <NavLink to="/carteira" className={navCls} data-testid="nav-wallet-link">
              <span className="inline-flex items-center gap-1"><Wallet size={15} /> Carteira</span>
            </NavLink>
            <UserButton />
          </Show>
          <Show when="signed-out">
            <SignInButton>
              <button data-testid="header-sign-in-btn" className="rounded-full bg-amber-500 px-4 py-1.5 text-sm font-bold text-zinc-950 transition-colors hover:bg-amber-400">
                Entrar com Google
              </button>
            </SignInButton>
          </Show>
        </nav>
      </div>
    </header>
  );
}
