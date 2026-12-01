import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { cache, type ReactNode } from "react";

import { ApiErrorPanel } from "@/components/ApiErrorPanel";
import { DefenseBadge, DeadlineBadge, FamilyBadge, MarketBadges, ProcedureBadge } from "@/components/Badges";
import { ArrowLeftIcon, ArrowUpRightIcon, BuildingIcon, MapPinIcon } from "@/components/icons";
import { SiteHeader } from "@/components/SiteHeader";
import { ApiError, fetchNotice } from "@/lib/api";
import {
  formatAmount,
  formatCount,
  formatDate,
  formatDateTime,
  plural,
  truncate,
} from "@/lib/format";
import { cpvDivisionLabel, departmentLabel, familyLabel, formatCpvCode, marketTypes, procedureLabel } from "@/lib/labels";
import type { NoticeDetail, NoticeLot } from "@/lib/types";

const getNotice = cache(fetchNotice);

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  try {
    const notice = await getNotice(id);
    if (!notice) return { title: "Avis introuvable — Veille Marchés" };
    return {
      title: `${truncate(notice.title, 70)} — Veille Marchés`,
      description: truncate(notice.description ?? `${notice.title} — avis BOAMP.`, 160),
    };
  } catch {
    return { title: "Avis — Veille Marchés" };
  }
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4 py-2.5">
      <dt className="shrink-0 text-slate-400">{label}</dt>
      <dd className="min-w-0 text-right text-slate-200">{children}</dd>
    </div>
  );
}

function LotRow({ lot, index }: { lot: NoticeLot; index: number }) {
  return (
    <li className="px-4 py-3.5">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-slate-200">
            {lot.number ? (
              <span className="rounded border border-white/10 bg-white/[0.04] px-1.5 py-0.5 text-[11px] tabular-nums text-slate-400">
                Lot {lot.number}
              </span>
            ) : (
              <span className="rounded border border-white/10 bg-white/[0.04] px-1.5 py-0.5 text-[11px] tabular-nums text-slate-400">
                Lot {index + 1}
              </span>
            )}
            <span className="min-w-0 break-words">{lot.title ?? "Lot sans intitulé"}</span>
          </p>

          {lot.description && lot.description !== lot.title ? (
            <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-slate-400">
              {lot.description}
            </p>
          ) : null}

          <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-400">
            {lot.cpv_codes.length > 0 ? (
              <span className="tabular-nums">
                CPV {lot.cpv_codes.map(formatCpvCode).join(" · ")}
              </span>
            ) : null}
            {lot.location ? (
              <span className="inline-flex items-center gap-1">
                <MapPinIcon className="h-3 w-3 text-slate-400" />
                {lot.location}
              </span>
            ) : null}
            {lot.duration_months ? <span>{lot.duration_months} mois</span> : null}
          </div>
        </div>

        {lot.amount_eur !== null ? (
          <span className="shrink-0 text-sm tabular-nums text-slate-200">
            {formatAmount(lot.amount_eur)}
          </span>
        ) : null}
      </div>
    </li>
  );
}

function NoticeBody({ notice }: { notice: NoticeDetail }) {
  const lots = notice.lots ?? [];

  return (
    <main id="contenu" className="mx-auto max-w-5xl px-4 pb-20 pt-6 sm:px-6">
      <Link
        href="/avis"
        className="inline-flex items-center gap-1.5 rounded-lg text-xs text-slate-400 transition hover:text-slate-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
      >
        <ArrowLeftIcon className="h-3.5 w-3.5" />
        Tous les avis
      </Link>

      <div className="mt-5 flex flex-wrap items-center gap-1.5">
        <FamilyBadge value={notice.family} />
        <MarketBadges value={notice.market_type} />
        <ProcedureBadge value={notice.procedure_type} />
        {notice.is_defense ? <DefenseBadge reason={notice.defense_reason} /> : null}
        <span className="ml-auto text-[11px] tabular-nums text-slate-400">
          Avis {notice.source_id}
        </span>
      </div>

      <h1 className="mt-3 text-balance text-2xl font-semibold leading-tight tracking-tight text-white sm:text-[2rem]">
        {notice.title}
      </h1>

      <p className="mt-3 flex items-center gap-2 text-sm text-slate-400">
        <BuildingIcon className="h-4 w-4 shrink-0 text-slate-400" />
        <span className="break-words">{notice.buyer_name ?? "Acheteur non renseigné"}</span>
      </p>

      <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1fr)_300px] lg:gap-10">
        <div className="min-w-0 space-y-9">
          <section>
            <h2 className="text-sm font-semibold text-slate-200">Objet du marché</h2>
            <p className="mt-3 max-w-[70ch] whitespace-pre-line text-pretty text-sm leading-relaxed text-slate-400">
              {notice.description ?? "Description non communiquée pour cet avis."}
            </p>
          </section>

          <section>
            <div className="flex items-baseline justify-between gap-3">
              <h2 className="text-sm font-semibold text-slate-200">
                {lots.length > 0
                  ? `${formatCount(lots.length)} ${plural(lots.length, "lot")}`
                  : "Lots"}
              </h2>
              {lots.length > 0 ? (
                <span className="text-[11px] text-slate-400">Détail issu du BOAMP</span>
              ) : null}
            </div>

            {lots.length > 0 ? (
              <ol className="mt-3 divide-y divide-white/[0.06] overflow-hidden rounded-xl border border-white/10 bg-white/[0.015]">
                {lots.map((lot, index) => (
                  <LotRow
                    key={`${lot.number ?? "sans-numero"}-${index}`}
                    lot={lot}
                    index={index}
                  />
                ))}
              </ol>
            ) : (
              <p className="mt-3 rounded-xl border border-dashed border-white/10 px-4 py-6 text-sm text-slate-400">
                Aucun lot détaillé : le marché est traité en prestation unique.
              </p>
            )}
          </section>

          {notice.cpv_codes.length > 0 ? (
            <section>
              <h2 className="text-sm font-semibold text-slate-200">Codes CPV</h2>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {notice.cpv_codes.map((code) => (
                  <span
                    key={code}
                    title={cpvDivisionLabel(code.slice(0, 2))}
                    className="rounded-md border border-white/10 bg-white/[0.03] px-2 py-1 text-[11px] tabular-nums text-slate-400"
                  >
                    {formatCpvCode(code)}
                  </span>
                ))}
              </div>
            </section>
          ) : null}
        </div>

        <aside className="space-y-4">
          <div className="rounded-2xl border border-white/10 bg-white/[0.02] p-5">
            <h2 className="text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-400">
              Informations clés
            </h2>
            <dl className="mt-3 divide-y divide-white/[0.06] text-sm">
              <Fact label="Montant">
                {notice.amount_eur === null ? (
                  <span className="text-slate-400">Non communiqué</span>
                ) : (
                  <span className="font-semibold tabular-nums">
                    {formatAmount(notice.amount_eur)}
                  </span>
                )}
              </Fact>
              <Fact label="Date limite">
                <span className="block tabular-nums">
                  {formatDateTime(notice.deadline_at)}
                </span>
                <span className="mt-1 inline-flex">
                  <DeadlineBadge value={notice.deadline_at} />
                </span>
              </Fact>
              <Fact label="Publication">
                {notice.publication_date ? formatDate(notice.publication_date) : "—"}
              </Fact>
              <Fact label="Procédure">
                {notice.procedure_type ? procedureLabel(notice.procedure_type) : "—"}
              </Fact>
              <Fact label="Nature">
                {marketTypes(notice.market_type).join(" · ") || "—"}
              </Fact>
              <Fact label="Famille">
                {notice.family ? familyLabel(notice.family) : "—"}
              </Fact>
              <Fact label="Départements">
                {notice.departments.length > 0
                  ? notice.departments
                      .map((code) => `${code} · ${departmentLabel(code)}`)
                      .join(" · ")
                  : "Non précisé"}
              </Fact>
            </dl>

            {notice.url ? (
              <a
                href={notice.url}
                target="_blank"
                rel="noreferrer"
                className="mt-4 flex items-center justify-center gap-1.5 rounded-lg border border-white/15 px-3 py-2 text-sm text-slate-200 transition hover:border-amber-400/40 hover:text-amber-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
              >
                Voir l&apos;avis sur BOAMP
                <ArrowUpRightIcon className="h-3.5 w-3.5" />
              </a>
            ) : null}
          </div>

          <p className="px-1 text-[11px] leading-relaxed text-slate-400">
            Données BOAMP · Licence Ouverte 2.0 (Etalab). Les montants et lots sont issus de la
            normalisation automatique des avis.
          </p>
        </aside>
      </div>
    </main>
  );
}

export default async function AvisDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  let notice: NoticeDetail | null;
  try {
    notice = await getNotice(id);
  } catch (error) {
    const message =
      error instanceof ApiError
        ? error.message
        : "Une erreur inattendue empêche de charger cet avis.";
    return (
      <div className="min-h-screen">
        <SiteHeader active="avis" />
        <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
          <ApiErrorPanel message={message} retryHref={`/avis/${encodeURIComponent(id)}`} />
        </div>
      </div>
    );
  }

  if (!notice) notFound();

  return (
    <div className="min-h-screen">
      <SiteHeader active="avis" />
      <NoticeBody notice={notice} />
    </div>
  );
}
