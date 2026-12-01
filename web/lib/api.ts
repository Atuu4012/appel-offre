import { firstParam, type SearchParams } from "@/lib/params";
import type {
  FiltersResponse,
  NoticeDetail,
  NoticeListResponse,
  SortOrder,
} from "@/lib/types";

export const API_URL =
  process.env.API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const SORTS = new Set<SortOrder>(["recent", "deadline", "amount"]);

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
  } catch {
    throw new ApiError(0, "Impossible de joindre l'API Veille Marchés.");
  }

  if (!response.ok) {
    let detail = `L'API a répondu ${response.status}.`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") {
        detail = body.detail;
      } else if (Array.isArray(body.detail) && body.detail.length > 0) {
        const first = body.detail[0] as { msg?: unknown };
        if (typeof first?.msg === "string") detail = first.msg;
      }
    } catch {
      // Réponse non JSON : on garde le message générique.
    }
    throw new ApiError(response.status, detail);
  }

  return (await response.json()) as T;
}

function positiveInt(value: string | undefined): number | null {
  if (!value) return null;
  const parsed = Number.parseInt(value, 10);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : null;
}

export function toApiQuery(searchParams: SearchParams): URLSearchParams {
  const params = new URLSearchParams();

  const page = positiveInt(firstParam(searchParams.page));
  params.set("page", String(page && page > 0 ? page : 1));
  params.set("page_size", "20");

  const sort = firstParam(searchParams.sort);
  params.set("sort", sort && SORTS.has(sort as SortOrder) ? sort : "recent");

  const preset = firstParam(searchParams.preset);
  if (preset) params.set("preset", preset);

  const q = firstParam(searchParams.q)?.trim();
  if (q && q.length >= 2) params.set("q", q);

  for (const key of [
    "regions",
    "departments",
    "cpv_divisions",
    "cpv_codes",
    "procedure_types",
    "market_types",
    "families",
    "buyer_types",
    "deadline_after",
    "deadline_before",
    "published_after",
  ]) {
    const value = firstParam(searchParams[key]);
    if (value) params.set(key, value);
  }

  const buyerName = firstParam(searchParams.buyer_name)?.trim();
  if (buyerName) params.set("buyer_name", buyerName);

  const minAmount = positiveInt(firstParam(searchParams.min_amount));
  if (minAmount !== null) params.set("min_amount", String(minAmount));

  const maxAmount = positiveInt(firstParam(searchParams.max_amount));
  if (maxAmount !== null) params.set("max_amount", String(maxAmount));

  const includeUnknown = firstParam(searchParams.include_unknown);
  if (includeUnknown === "true" || includeUnknown === "false") {
    params.set("include_unknown", includeUnknown);
  }

  if (firstParam(searchParams.open_only) === "false") {
    params.set("open_only", "false");
  }

  return params;
}

export async function fetchNotices(searchParams: SearchParams): Promise<NoticeListResponse> {
  return request<NoticeListResponse>(`/api/v1/notices?${toApiQuery(searchParams).toString()}`);
}

export async function fetchFilters(): Promise<FiltersResponse> {
  return request<FiltersResponse>("/api/v1/filters");
}

export async function fetchNotice(id: string): Promise<NoticeDetail | null> {
  try {
    return await request<NoticeDetail>(`/api/v1/notices/${encodeURIComponent(id)}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}
