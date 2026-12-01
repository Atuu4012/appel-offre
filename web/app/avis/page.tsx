import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorPanel } from "@/components/ApiErrorPanel";
import { EmptyState } from "@/components/EmptyState";
import { Facets } from "@/components/Facets";
import { FiltersBar } from "@/components/FiltersBar";
import { FilterIcon } from "@/components/icons";
import { NoticeRow } from "@/components/NoticeRow";
import { Pagination } from "@/components/Pagination";
import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, fetchFilters, fetchNotices } from "@/lib/api";
import { formatCount, plural } from "@/lib/format";
import { buildAvisHref, currentFilters, type SearchParams } from "@/lib/params";
import type { FiltersResponse, NoticeListResponse } from "@/lib/types";

export const metadata: Metadata = {
  title: "Avis publics — Veille Marchés",
  description:
    "Parcourez les appels d'offres publics français publiés au BOAMP : secteur, région, montant, procédure et échéance.",
};

export default async function AvisPage({
  searchParams,
}: {
  searchParams: Promise<SearchParams>;
}) {
  const current = await searchParams;
  const filters = currentFilters(current);
  const retryHref = buildAvisHref(current, {}, { resetPage: false });

  let filterData: FiltersResponse;
  let data: NoticeListResponse;
  try {
    [filterData, data] = await Promise.all([fetchFilters(), fetchNotices(current)]);
  } catch (error) {
    const message =
      error instanceof ApiError
        ? error.message
        : "Une erreur inattendue empêche de charger les avis.";
    const invalidFilters =
      error instanceof ApiError && (error.status === 404 || error.status === 422);
    return (
      <div className="min-h-screen">
        <SiteHeader active="avis" />
        <main id="contenu" className="mx-auto max-w-[1400px] px-4 py-10 sm:px-6">
          <ApiErrorPanel
            message={message}
            retryHref={invalidFilters ? "/avis" : retryHref}
            variant={invalidFilters ? "filters" : "api"}
          />
        </main>
      </div>
    );
  }

  const outOfRange = data.total > 0 && data.page > data.pages;
  const lastPageHref = buildAvisHref(
    current,
    { page: String(Math.max(data.pages, 1)) },
    { resetPage: false },
  );

  return (
    <div className="min-h-screen">
      <SiteHeader active="avis" />

      <main id="contenu" className="mx-auto max-w-[1400px] px-4 pb-16 pt-7 sm:px-6">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
              Avis publics
            </h1>
            <p className="mt-1 max-w-2xl text-sm text-slate-400">
              Marchés publiés au BOAMP. Filtres compilés en SQL, facettes calculées sur la
              sélection courante.
            </p>
          </div>
          <p className="text-xs text-slate-400">
            {formatCount(data.total)} {plural(data.total, "avis")}
            {filters.openOnly ? " encore ouverts" : ""}
          </p>
        </div>

        <FiltersBar
          presets={filterData.presets}
          regions={filterData.regions}
          sorts={filterData.sorts}
          current={current}
        />

        <div className="mt-4 lg:hidden">
          <details className="group rounded-xl border border-white/10 bg-white/[0.02]">
            <summary className="flex cursor-pointer list-none items-center gap-2 px-4 py-3 text-sm text-slate-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 [&::-webkit-details-marker]:hidden">
              <FilterIcon className="h-4 w-4 text-slate-400" />
              Filtres avancés
              <span className="ml-auto text-xs text-slate-400 group-open:hidden">Ouvrir</span>
              <span className="ml-auto hidden text-xs text-slate-400 group-open:inline">
                Fermer
              </span>
            </summary>
            <div className="border-t border-white/[0.07] px-3 pb-2">
              <Facets facets={data.facets} current={current} />
            </div>
          </details>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-6 lg:grid-cols-[240px_minmax(0,1fr)] lg:gap-8">
          <aside className="hidden lg:block">
            <div className="sticky top-14 max-h-[calc(100vh-3.5rem)] overflow-y-auto pb-10 pr-5">
              <Facets facets={data.facets} current={current} />
            </div>
          </aside>

          <section aria-label="Résultats">
            <div className="flex items-center justify-between gap-3 pb-3">
              <p className="text-xs text-slate-400">
                {outOfRange
                  ? "Page hors limites"
                  : `${formatCount(data.total)} ${plural(data.total, "résultat")}`}
                {filters.openOnly ? " · échéance non dépassée" : " · tous les avis"}
              </p>
              <p className="text-xs tabular-nums text-slate-400">
                {data.total > 0 ? `Page ${data.page} sur ${Math.max(data.pages, 1)}` : "—"}
              </p>
            </div>

            {outOfRange ? (
              <div className="flex flex-col items-center rounded-2xl border border-white/10 bg-white/[0.015] px-6 py-16 text-center">
                <h2 className="text-base font-medium text-slate-200">
                  Cette page n&apos;existe plus
                </h2>
                <p className="mt-2 max-w-sm text-sm text-slate-400">
                  Les filtres ont réduit le nombre de résultats. Revenez à la dernière page
                  disponible.
                </p>
                <Link
                  href={lastPageHref}
                  className="mt-5 rounded-lg bg-amber-400 px-4 py-2 text-sm font-semibold text-[#0b1020] transition hover:bg-amber-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070b14]"
                >
                  Aller à la page {Math.max(data.pages, 1)}
                </Link>
              </div>
            ) : data.items.length === 0 ? (
              <div className="rounded-2xl border border-white/10 bg-white/[0.015]">
                <EmptyState current={current} />
              </div>
            ) : (
              <div className="divide-y divide-white/[0.06] overflow-hidden rounded-2xl border border-white/10 bg-white/[0.015]">
                {data.items.map((notice) => (
                  <NoticeRow key={notice.id} notice={notice} />
                ))}
              </div>
            )}

            <Pagination page={data.page} pages={data.pages} current={current} />

            <p className="mt-8 text-center text-[11px] leading-relaxed text-slate-400">
              Données BOAMP · Licence Ouverte 2.0 (Etalab) · source BOAMP/DILA
            </p>
          </section>
        </div>
      </main>
    </div>
  );
}
