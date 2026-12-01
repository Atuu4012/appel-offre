import Link from "next/link";

import { AlertIcon } from "@/components/icons";

export function ApiErrorPanel({
  message,
  retryHref,
  variant = "api",
}: {
  message: string;
  retryHref: string;
  variant?: "api" | "filters";
}) {
  const isFilters = variant === "filters";

  return (
    <div className="flex flex-col items-center rounded-2xl border border-rose-400/20 bg-rose-400/[0.04] px-6 py-16 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-rose-400/25 bg-rose-400/10 text-rose-300">
        <AlertIcon className="h-5 w-5" />
      </div>
      <h2 className="mt-4 text-base font-medium text-slate-100">
        {isFilters ? "Filtre invalide" : "API indisponible"}
      </h2>
      <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-400">{message}</p>
      <p className="mt-2 max-w-md text-xs leading-relaxed text-slate-400">
        {isFilters ? (
          "Vérifiez les paramètres de l'adresse ou réinitialisez les filtres."
        ) : (
          <>
            En local, lancez <code className="rounded bg-white/[0.06] px-1 py-0.5">make api</code>{" "}
            à la racine du projet, puis réessayez.
          </>
        )}
      </p>
      <Link
        href={retryHref}
        className="mt-5 rounded-lg border border-white/15 px-4 py-2 text-sm text-slate-200 transition hover:border-white/30 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
      >
        {isFilters ? "Réinitialiser les filtres" : "Réessayer"}
      </Link>
    </div>
  );
}
