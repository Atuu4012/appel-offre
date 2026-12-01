import Link from "next/link";

import { ChevronLeftIcon, ChevronRightIcon } from "@/components/icons";
import { buildAvisHref, type SearchParams } from "@/lib/params";

function pageItems(page: number, pages: number): Array<number | null> {
  const visible = new Set([1, pages, page - 1, page, page + 1]);
  const numbers = [...visible].filter((value) => value >= 1 && value <= pages).sort((a, b) => a - b);

  const items: Array<number | null> = [];
  let previous = 0;
  for (const number of numbers) {
    if (previous && number - previous > 1) items.push(null);
    items.push(number);
    previous = number;
  }
  return items;
}

export function Pagination({
  page,
  pages,
  current,
}: {
  page: number;
  pages: number;
  current: SearchParams;
}) {
  if (pages <= 1) return null;

  const previousHref = buildAvisHref(current, { page: String(page - 1) }, { resetPage: false });
  const nextHref = buildAvisHref(current, { page: String(page + 1) }, { resetPage: false });

  return (
    <nav
      aria-label="Pagination des avis"
      className="flex flex-wrap items-center justify-center gap-1 border-t border-white/[0.07] py-6"
    >
      {page > 1 ? (
        <Link
          href={previousHref}
          rel="prev"
          className="inline-flex h-8 items-center gap-1 rounded-lg px-2.5 text-xs text-slate-400 transition hover:bg-white/[0.05] hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
        >
          <ChevronLeftIcon className="h-3.5 w-3.5" />
          Précédent
        </Link>
      ) : (
        <span className="inline-flex h-8 items-center gap-1 rounded-lg px-2.5 text-xs text-slate-700">
          <ChevronLeftIcon className="h-3.5 w-3.5" />
          Précédent
        </span>
      )}

      <div className="flex items-center gap-0.5">
        {pageItems(page, pages).map((number, index) =>
          number === null ? (
            <span key={`gap-${index}`} className="px-1.5 text-xs text-slate-400" aria-hidden>
              …
            </span>
          ) : (
            <Link
              key={number}
              href={buildAvisHref(current, { page: String(number) }, { resetPage: false })}
              aria-current={number === page ? "page" : undefined}
              className={`inline-flex h-8 min-w-8 items-center justify-center rounded-lg px-2 text-xs tabular-nums transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 ${
                number === page
                  ? "bg-amber-400/15 font-semibold text-amber-200"
                  : "text-slate-400 hover:bg-white/[0.05] hover:text-slate-100"
              }`}
            >
              {number}
            </Link>
          ),
        )}
      </div>

      {page < pages ? (
        <Link
          href={nextHref}
          rel="next"
          className="inline-flex h-8 items-center gap-1 rounded-lg px-2.5 text-xs text-slate-400 transition hover:bg-white/[0.05] hover:text-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
        >
          Suivant
          <ChevronRightIcon className="h-3.5 w-3.5" />
        </Link>
      ) : (
        <span className="inline-flex h-8 items-center gap-1 rounded-lg px-2.5 text-xs text-slate-700">
          Suivant
          <ChevronRightIcon className="h-3.5 w-3.5" />
        </span>
      )}
    </nav>
  );
}
