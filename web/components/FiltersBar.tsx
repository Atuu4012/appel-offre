"use client";

import { useRouter } from "next/navigation";
import { useTransition, type FormEvent } from "react";

import { CheckIcon, SearchIcon, XIcon } from "@/components/icons";
import { amountBucketRange } from "@/lib/labels";
import { buildAvisHref, firstParam, type SearchParams } from "@/lib/params";
import type { PresetResponse, RegionOption, SortOption } from "@/lib/types";

const AMOUNT_OPTIONS = [
  { value: "", label: "Tous les montants" },
  { value: "0-50k", label: "Moins de 50 k€" },
  { value: "50-100k", label: "50 – 100 k€" },
  { value: "100-250k", label: "100 – 250 k€" },
  { value: "250-500k", label: "250 – 500 k€" },
  { value: "500k-1m", label: "500 k€ – 1 M€" },
  { value: "1m+", label: "1 M€ et plus" },
];

function amountSelection(current: SearchParams): string {
  const parsedMin = Number.parseInt(firstParam(current.min_amount) ?? "", 10);
  const parsedMax = Number.parseInt(firstParam(current.max_amount) ?? "", 10);
  const min = Number.isFinite(parsedMin) ? parsedMin : null;
  const max = Number.isFinite(parsedMax) ? parsedMax : null;
  if (min === null && max === null) return "";
  for (const option of AMOUNT_OPTIONS) {
    if (!option.value) continue;
    const range = amountBucketRange(option.value);
    if (range && range.min === min && range.max === max) {
      return option.value;
    }
  }
  return "";
}

export function FiltersBar({
  presets,
  regions,
  sorts,
  current,
}: {
  presets: PresetResponse[];
  regions: RegionOption[];
  sorts: SortOption[];
  current: SearchParams;
}) {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();

  const preset = firstParam(current.preset) ?? "";
  const query = firstParam(current.q) ?? "";
  const region = firstParam(current.regions) ?? "";
  const sort = firstParam(current.sort) ?? "recent";
  const openOnly = firstParam(current.open_only) !== "false";
  const amount = amountSelection(current);
  const inputKey = [
    query,
    preset,
    region,
    sort,
    openOnly ? "open" : "all",
    amount,
    firstParam(current.departments) ?? "",
    firstParam(current.cpv_divisions) ?? "",
    firstParam(current.procedure_types) ?? "",
    firstParam(current.market_types) ?? "",
    firstParam(current.families) ?? "",
  ].join("|");

  const activeCount = [
    preset,
    query,
    region,
    firstParam(current.departments),
    firstParam(current.cpv_divisions),
    firstParam(current.procedure_types),
    firstParam(current.market_types),
    firstParam(current.families),
    amount,
    openOnly ? "" : "closed",
  ].filter(Boolean).length;

  function push(updates: Record<string, string | null>) {
    startTransition(() => router.push(buildAvisHref(current, updates)));
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const q = String(data.get("q") ?? "").trim();
    push({ q: q.length >= 2 ? q : null });
  }

  function onAmountChange(value: string) {
    const range = value ? amountBucketRange(value) : null;
    push({
      min_amount: range ? String(range.min) : null,
      max_amount: range?.max ? String(range.max) : null,
      include_unknown: null,
    });
  }

  return (
    <section
      aria-label="Filtres de recherche"
      aria-busy={isPending}
      className="border-b border-white/[0.07] pb-4 pt-5"
    >
      <form onSubmit={onSubmit} className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <SearchIcon className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            key={inputKey}
            type="search"
            name="q"
            defaultValue={query}
            minLength={2}
            maxLength={200}
            placeholder="Rechercher un marché, un acheteur, un mot-clé…"
            aria-label="Recherche plein texte"
            className="h-11 w-full rounded-xl border border-white/10 bg-[#0b1120] pl-10 pr-3 text-sm text-slate-100 placeholder:text-slate-400 focus:border-amber-400/50 focus:outline-none focus:ring-2 focus:ring-amber-400/20"
          />
        </div>
        <button
          type="submit"
          disabled={isPending}
          className="h-11 shrink-0 rounded-xl bg-amber-400 px-5 text-sm font-semibold text-[#0b1020] transition hover:bg-amber-300 active:bg-amber-500 disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070b14]"
        >
          Rechercher
        </button>
      </form>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => push({ preset: null })}
          aria-pressed={preset === ""}
          className={`h-8 rounded-full border px-3 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 ${
            preset === ""
              ? "border-amber-400/40 bg-amber-400/10 text-amber-200"
              : "border-white/10 text-slate-400 hover:border-white/20 hover:text-slate-200"
          }`}
        >
          Tous les secteurs
        </button>
        {presets.map((item) => {
          const active = preset === item.slug;
          return (
            <button
              key={item.slug}
              type="button"
              title={item.description}
              onClick={() => push({ preset: active ? null : item.slug })}
              aria-pressed={active}
              className={`h-8 rounded-full border px-3 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 ${
                active
                  ? "border-amber-400/40 bg-amber-400/10 text-amber-200"
                  : "border-white/10 text-slate-400 hover:border-white/20 hover:text-slate-200"
              }`}
            >
              {item.label}
            </button>
          );
        })}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <label className="sr-only" htmlFor="region-filter">
          Région
        </label>
        <select
          id="region-filter"
          value={region}
          onChange={(event) => push({ regions: event.target.value || null })}
          className="h-8 rounded-full border border-white/10 bg-[#0b1120] px-3 text-xs text-slate-300 focus:border-amber-400/50 focus:outline-none focus:ring-2 focus:ring-amber-400/20"
        >
          <option value="">Toutes les régions</option>
          {regions.map((item) => (
            <option key={item.code} value={item.code}>
              {item.name}
            </option>
          ))}
        </select>

        <label className="sr-only" htmlFor="amount-filter">
          Montant
        </label>
        <select
          id="amount-filter"
          value={amount}
          onChange={(event) => onAmountChange(event.target.value)}
          className="h-8 rounded-full border border-white/10 bg-[#0b1120] px-3 text-xs text-slate-300 focus:border-amber-400/50 focus:outline-none focus:ring-2 focus:ring-amber-400/20"
        >
          {AMOUNT_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <label className="sr-only" htmlFor="sort-filter">
          Tri
        </label>
        <select
          id="sort-filter"
          value={sort}
          onChange={(event) =>
            push({ sort: event.target.value === "recent" ? null : event.target.value })
          }
          className="h-8 rounded-full border border-white/10 bg-[#0b1120] px-3 text-xs text-slate-300 focus:border-amber-400/50 focus:outline-none focus:ring-2 focus:ring-amber-400/20"
        >
          {sorts.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <button
          type="button"
          onClick={() => push({ open_only: openOnly ? "false" : null })}
          aria-pressed={openOnly}
          className={`inline-flex h-8 items-center gap-2 rounded-full border px-3 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 ${
            openOnly
              ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-200"
              : "border-white/10 text-slate-400 hover:border-white/20 hover:text-slate-200"
          }`}
        >
          <span
            className={`flex h-3.5 w-3.5 items-center justify-center rounded-[4px] border ${
              openOnly ? "border-emerald-400/60 bg-emerald-400/20" : "border-white/20"
            }`}
          >
            {openOnly ? <CheckIcon className="h-2.5 w-2.5" /> : null}
          </span>
          Avis encore ouverts
        </button>

        {activeCount > 0 ? (
          <button
            type="button"
            onClick={() => startTransition(() => router.push("/avis"))}
            className="inline-flex h-8 items-center gap-1 rounded-full px-2.5 text-xs text-slate-400 transition hover:bg-white/[0.04] hover:text-slate-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
          >
            <XIcon className="h-3 w-3" />
            Réinitialiser ({activeCount})
          </button>
        ) : null}

        {isPending ? (
          <span role="status" className="text-xs text-amber-300/80">
            Mise à jour…
          </span>
        ) : null}
      </div>
    </section>
  );
}
