import Link from "next/link";

import { ArrowUpRightIcon } from "@/components/icons";

const API_DOCS = `${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/docs`;

export function SiteHeader({ active }: { active?: "avis" }) {
  return (
    <header className="sticky top-0 z-40 border-b border-white/[0.07] bg-[#070b14]">
      <a
        href="#contenu"
        className="sr-only rounded-md bg-amber-400 px-3 py-2 text-sm font-semibold text-[#0b1020] focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50"
      >
        Aller au contenu
      </a>
      <div className="mx-auto flex h-14 max-w-[1400px] items-center justify-between gap-4 px-4 sm:px-6">
        <Link
          href="/"
          className="group flex items-center gap-3 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-4 focus-visible:ring-offset-[#070b14]"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-400 text-sm font-bold text-[#0b1020] ring-1 ring-amber-300/40">
            VM
          </span>
          <span className="flex flex-col leading-none">
            <span className="text-sm font-semibold tracking-tight text-slate-100 group-hover:text-white">
              Veille Marchés
            </span>
            <span className="mt-1 text-[11px] text-slate-400">Avis publics BOAMP</span>
          </span>
        </Link>

        <nav className="flex items-center gap-1 text-sm" aria-label="Navigation principale">
          <Link
            href="/avis"
            aria-current={active === "avis" ? "page" : undefined}
            className={`rounded-lg px-3 py-1.5 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 ${
              active === "avis"
                ? "bg-amber-400/10 font-medium text-amber-200"
                : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-100"
            }`}
          >
            Avis
          </Link>
          <a
            href={API_DOCS}
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-1 rounded-lg px-3 py-1.5 text-slate-400 transition hover:bg-white/[0.04] hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
          >
            API
            <ArrowUpRightIcon className="h-3.5 w-3.5" />
          </a>
        </nav>
      </div>
    </header>
  );
}
