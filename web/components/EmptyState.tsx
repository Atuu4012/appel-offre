import Link from "next/link";

import { SearchIcon } from "@/components/icons";
import { buildAvisHref, type SearchParams } from "@/lib/params";

export function EmptyState({ current }: { current: SearchParams }) {
  return (
    <div className="flex flex-col items-center px-6 py-20 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-white/10 bg-white/[0.03] text-slate-400">
        <SearchIcon className="h-5 w-5" />
      </div>
      <h2 className="mt-4 text-base font-medium text-slate-200">Aucun avis ne correspond</h2>
      <p className="mt-2 max-w-sm text-sm leading-relaxed text-slate-400">
        Élargissez le montant, changez de région ou retirez un filtre pour retrouver des marchés
        ouverts.
      </p>
      <Link
        href={buildAvisHref(current, {
          preset: null,
          q: null,
          regions: null,
          departments: null,
          cpv_divisions: null,
          procedure_types: null,
          market_types: null,
          families: null,
          min_amount: null,
          max_amount: null,
          include_unknown: null,
          open_only: null,
        })}
        className="mt-5 rounded-lg bg-amber-400 px-4 py-2 text-sm font-semibold text-[#0b1020] transition hover:bg-amber-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070b14]"
      >
        Réinitialiser les filtres
      </Link>
    </div>
  );
}
