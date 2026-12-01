import Link from "next/link";

import { SiteHeader } from "@/components/SiteHeader";

export default function AvisNotFound() {
  return (
    <div className="min-h-screen">
      <SiteHeader active="avis" />
      <main id="contenu" className="mx-auto max-w-3xl px-4 py-24 text-center sm:px-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">
          Erreur 404
        </p>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight text-white">
          Avis introuvable
        </h1>
        <p className="mx-auto mt-3 max-w-md text-sm leading-relaxed text-slate-400">
          Cet identifiant ne correspond à aucun avis de la base. Le lien est peut-être obsolète,
          ou l&apos;avis n&apos;a pas encore été ingéré.
        </p>
        <Link
          href="/avis"
          className="mt-6 inline-flex rounded-lg bg-amber-400 px-4 py-2 text-sm font-semibold text-[#0b1020] transition hover:bg-amber-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070b14]"
        >
          Revenir à la liste des avis
        </Link>
      </main>
    </div>
  );
}
