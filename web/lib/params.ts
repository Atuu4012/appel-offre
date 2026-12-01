export type SearchParams = Record<string, string | string[] | undefined>;

export type ParamUpdates = Record<string, string | null | undefined>;

export function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export function buildAvisHref(
  current: SearchParams,
  updates: ParamUpdates = {},
  { resetPage = true }: { resetPage?: boolean } = {},
): string {
  const params = new URLSearchParams();

  for (const [key, value] of Object.entries(current)) {
    if (value === undefined || value === "") continue;
    if (resetPage && key === "page") continue;
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item !== "") params.append(key, item);
    }
  }

  for (const [key, value] of Object.entries(updates)) {
    params.delete(key);
    if (value !== null && value !== undefined && value !== "") {
      params.append(key, value);
    }
  }

  const query = params.toString();
  return query ? `/avis?${query}` : "/avis";
}

export function toggleHref(current: SearchParams, key: string, value: string): string {
  const active = firstParam(current[key]) === value;
  return buildAvisHref(current, { [key]: active ? null : value });
}

export function isActive(current: SearchParams, key: string, value: string): boolean {
  return firstParam(current[key]) === value;
}

export function currentFilters(current: SearchParams) {
  const page = Number.parseInt(firstParam(current.page) ?? "1", 10);
  const minAmount = Number.parseInt(firstParam(current.min_amount) ?? "", 10);
  const maxAmount = Number.parseInt(firstParam(current.max_amount) ?? "", 10);

  return {
    preset: firstParam(current.preset) ?? "",
    q: firstParam(current.q) ?? "",
    region: firstParam(current.regions) ?? "",
    department: firstParam(current.departments) ?? "",
    cpvDivision: firstParam(current.cpv_divisions) ?? "",
    procedureType: firstParam(current.procedure_types) ?? "",
    marketType: firstParam(current.market_types) ?? "",
    family: firstParam(current.families) ?? "",
    sort: firstParam(current.sort) ?? "recent",
    openOnly: firstParam(current.open_only) !== "false",
    minAmount: Number.isFinite(minAmount) ? minAmount : null,
    maxAmount: Number.isFinite(maxAmount) ? maxAmount : null,
    page: Number.isFinite(page) && page > 0 ? page : 1,
  };
}
