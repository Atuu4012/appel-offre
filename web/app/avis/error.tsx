"use client";

import Link from "next/link";

import { AlertIcon } from "@/components/icons";
import { SiteHeader } from "@/components/SiteHeader";

export default function AvisError({ reset }: { error: Error; reset: () => void }) {
  return (
    <div className="min-h-screen">
      <SiteHeader active="avis" />
      <main className="mx-auto max-w-3xl px-4 py-20 sm:px-6">
        <div className="flex flex-col items-center rounded-2xl border border-white/10 bg-white/[0.02] px-6 py-16 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-rose-400/25 bg-rose-400/10 text-rose-300">
            <AlertIcon className="h-5 w-5" />
          </div>
          <h1 className="mt-4 text-lg font-semibold text-slate-100">
            Impossible d&apos;afficher les avis
          </h1>
          <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-400">
            Le rendu de la page a échoué. Réessayez ; si le problème persiste, vérifiez que
            l&apos;API et la base sont démarrées.
          </p>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
            <button
              type="button"
              onClick={reset}
              className="rounded-lg bg-amber-400 px-4 py-2 text-sm font-semibold text-[#0b1020] transition hover:bg-amber-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070b14]"
            >
              Réessayer
            </button>
            <Link
              href="/avis"
              className="rounded-lg border border-white/15 px-4 py-2 text-sm text-slate-200 transition hover:border-white/30 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
            >
              Revenir à la liste
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
