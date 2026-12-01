import Link from "next/link";
import type { ReactNode } from "react";

import { FilterIcon } from "@/components/icons";
import { amountBucketRange, cpvDivisionLabel, departmentLabel } from "@/lib/labels";
import { buildAvisHref, firstParam, isActive, toggleHref, type SearchParams } from "@/lib/params";
import type { FacetValue, NoticeFacets } from "@/lib/types";

const FACET_KEYS = [
  "families",
  "market_types",
  "procedure_types",
  "departments",
  "cpv_divisions",
] as const;

function FacetLink({
  href,
  active,
  label,
  hint,
  count,
}: {
  href: string;
  active: boolean;
  label: string;
  hint?: string;
  count: number;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "true" : undefined}
      className={`flex items-center justify-between gap-2 rounded-md px-2 py-1.5 text-[13px] transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 ${
        active
          ? "bg-amber-400/10 text-amber-200"
          : "text-slate-300 hover:bg-white/[0.04] hover:text-slate-100"
      }`}
    >
      <span className="flex min-w-0 items-baseline gap-1.5">
        <span className="truncate">{label}</span>
        {hint ? <span className="shrink-0 text-[11px] text-slate-400">{hint}</span> : null}
      </span>
      <span className="shrink-0 text-[11px] tabular-nums text-slate-400">{count}</span>
    </Link>
  );
}

function FacetSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="border-b border-white/[0.07] py-4 last:border-b-0">
      <h2 className="mb-2 px-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-400">
        {title}
      </h2>
      <div className="-mx-1 space-y-0.5">{children}</div>
    </section>
  );
}

function AmountFacets({
  values,
  current,
}: {
  values: FacetValue[];
  current: SearchParams;
}) {
  const min = Number.parseInt(firstParam(current.min_amount) ?? "", 10);
  const max = Number.parseInt(firstParam(current.max_amount) ?? "", 10);
  const currentMin = Number.isFinite(min) ? min : null;
  const currentMax = Number.isFinite(max) ? max : null;

  return (
    <FacetSection title="Montant estimé">
      {values.map((facet) => {
        if (facet.value === "inconnu") {
          return (
            <div
              key={facet.value}
              className="flex items-center justify-between gap-2 rounded-md px-2 py-1.5 text-[13px] text-slate-400"
            >
              <span>{facet.label}</span>
              <span className="text-[11px] tabular-nums text-slate-400">{facet.count}</span>
            </div>
          );
        }

        const range = amountBucketRange(facet.value);
        if (!range) return null;
        const active = currentMin === range.min && currentMax === range.max;
        const href = buildAvisHref(current, {
          min_amount: active ? null : String(range.min),
          max_amount: active || range.max === null ? null : String(range.max),
          include_unknown: null,
        });

        return (
          <FacetLink
            key={facet.value}
            href={href}
            active={active}
            label={facet.label}
            count={facet.count}
          />
        );
      })}
    </FacetSection>
  );
}

export function Facets({
  facets,
  current,
}: {
  facets: NoticeFacets;
  current: SearchParams;
}) {
  const activeCount = FACET_KEYS.filter((key) => firstParam(current[key])).length;
  const resetHref = buildAvisHref(current, {
    families: null,
    market_types: null,
    procedure_types: null,
    departments: null,
    cpv_divisions: null,
    min_amount: null,
    max_amount: null,
    include_unknown: null,
  });

  return (
    <div>
      <div className="flex items-center justify-between py-3 lg:py-4">
        <h2 className="flex items-center gap-2 text-sm font-medium text-slate-200">
          <FilterIcon className="h-4 w-4 text-slate-400" />
          Affiner
        </h2>
        {activeCount > 0 ? (
          <Link
            href={resetHref}
            className="rounded px-1 text-[11px] text-slate-400 transition hover:text-amber-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
          >
            Effacer ({activeCount})
          </Link>
        ) : null}
      </div>

      <nav aria-label="Filtres par facettes">
        {facets.families.length > 0 ? (
          <FacetSection title="Type d'avis">
            {facets.families.map((facet) => (
              <FacetLink
                key={facet.value}
                href={toggleHref(current, "families", facet.value)}
                active={isActive(current, "families", facet.value)}
                label={facet.label}
                count={facet.count}
              />
            ))}
          </FacetSection>
        ) : null}

        {facets.market_types.length > 0 ? (
          <FacetSection title="Nature du marché">
            {facets.market_types.map((facet) => (
              <FacetLink
                key={facet.value}
                href={toggleHref(current, "market_types", facet.value)}
                active={isActive(current, "market_types", facet.value)}
                label={facet.label}
                count={facet.count}
              />
            ))}
          </FacetSection>
        ) : null}

        {facets.procedure_types.length > 0 ? (
          <FacetSection title="Procédure">
            {facets.procedure_types.map((facet) => (
              <FacetLink
                key={facet.value}
                href={toggleHref(current, "procedure_types", facet.value)}
                active={isActive(current, "procedure_types", facet.value)}
                label={facet.label}
                count={facet.count}
              />
            ))}
          </FacetSection>
        ) : null}

        {facets.departments.length > 0 ? (
          <FacetSection title="Département">
            {facets.departments.map((facet) => (
              <FacetLink
                key={facet.value}
                href={toggleHref(current, "departments", facet.value)}
                active={isActive(current, "departments", facet.value)}
                label={facet.value}
                hint={departmentLabel(facet.value)}
                count={facet.count}
              />
            ))}
          </FacetSection>
        ) : null}

        {facets.cpv_divisions.length > 0 ? (
          <FacetSection title="Secteur CPV">
            {facets.cpv_divisions.map((facet) => (
              <FacetLink
                key={facet.value}
                href={toggleHref(current, "cpv_divisions", facet.value)}
                active={isActive(current, "cpv_divisions", facet.value)}
                label={facet.value}
                hint={cpvDivisionLabel(facet.value)}
                count={facet.count}
              />
            ))}
          </FacetSection>
        ) : null}

        {facets.amount_ranges.length > 0 ? (
          <AmountFacets values={facets.amount_ranges} current={current} />
        ) : null}
      </nav>
    </div>
  );
}
