import Link from "next/link";

import {
  DefenseBadge,
  DeadlineBadge,
  FamilyBadge,
  MarketBadges,
  ProcedureBadge,
} from "@/components/Badges";
import { BuildingIcon, CalendarIcon, LayersIcon, MapPinIcon } from "@/components/icons";
import { formatAmountCompact, formatDate, plural } from "@/lib/format";
import type { NoticeListItem } from "@/lib/types";

export function NoticeRow({ notice }: { notice: NoticeListItem }) {
  return (
    <article className="group relative px-4 py-5 transition-colors hover:bg-white/[0.025] sm:px-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:gap-5">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-1.5">
            <FamilyBadge value={notice.family} />
            <MarketBadges value={notice.market_type} />
            <ProcedureBadge value={notice.procedure_type} />
            {notice.is_defense ? <DefenseBadge /> : null}
            <span className="ml-auto hidden text-[11px] tabular-nums text-slate-400 sm:inline">
              {notice.source_id}
            </span>
          </div>

          <h3 className="mt-2 text-pretty text-[15px] font-medium leading-snug text-slate-100">
            <Link
              href={`/avis/${notice.id}`}
              className="after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:after:ring-2 focus-visible:after:ring-amber-400/60 group-hover:text-amber-200"
            >
              {notice.title}
            </Link>
          </h3>

          <p className="mt-1 flex items-center gap-1.5 text-sm text-slate-400">
            <BuildingIcon className="h-3.5 w-3.5 shrink-0 text-slate-400" />
            <span className="truncate">{notice.buyer_name ?? "Acheteur non renseigné"}</span>
          </p>

          <div className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-400">
            {notice.publication_date ? (
              <span className="inline-flex items-center gap-1">
                <CalendarIcon className="h-3.5 w-3.5 text-slate-400" />
                Publié le {formatDate(notice.publication_date)}
              </span>
            ) : null}
            {notice.departments.length > 0 ? (
              <span className="inline-flex items-center gap-1">
                <MapPinIcon className="h-3.5 w-3.5 text-slate-400" />
                {notice.departments.slice(0, 3).join(" · ")}
              </span>
            ) : null}
            {notice.cpv_divisions.length > 0 ? (
              <span className="tabular-nums">CPV {notice.cpv_divisions.join(" · ")}</span>
            ) : null}
            {notice.lots_count > 0 ? (
              <span className="inline-flex items-center gap-1">
                <LayersIcon className="h-3.5 w-3.5 text-slate-400" />
                {notice.lots_count} {plural(notice.lots_count, "lot")}
              </span>
            ) : null}
          </div>
        </div>

        <div className="flex items-center justify-between gap-3 border-t border-white/[0.05] pt-3 sm:w-40 sm:shrink-0 sm:flex-col sm:items-end sm:border-0 sm:pt-0 sm:text-right">
          <span
            className={
              notice.amount_eur === null
                ? "text-xs text-slate-400"
                : "text-sm font-semibold tabular-nums text-slate-200"
            }
          >
            {formatAmountCompact(notice.amount_eur)}
          </span>
          <DeadlineBadge value={notice.deadline_at} />
        </div>
      </div>
    </article>
  );
}
