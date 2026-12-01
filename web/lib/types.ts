export type SortOrder = "recent" | "deadline" | "amount";

export interface NoticeListItem {
  id: string;
  source_id: string;
  family: string | null;
  title: string;
  buyer_name: string | null;
  publication_date: string | null;
  deadline_at: string | null;
  amount_eur: number | null;
  cpv_codes: string[];
  cpv_divisions: string[];
  departments: string[];
  is_defense: boolean;
  procedure_type: string | null;
  market_type: string | null;
  url: string | null;
  lots_count: number;
}

export interface NoticeLot {
  number: string | null;
  title: string | null;
  description: string | null;
  cpv_codes: string[];
  nuts_codes: string[];
  amount_eur: number | null;
  duration_months: number | null;
  start_date: string | null;
  end_date: string | null;
  location: string | null;
}

export interface NoticeDetail extends NoticeListItem {
  description: string | null;
  notice_type: string | null;
  defense_reason: string | null;
  lots: NoticeLot[] | null;
}

export interface FacetValue {
  value: string;
  label: string;
  count: number;
}

export interface NoticeFacets {
  families: FacetValue[];
  market_types: FacetValue[];
  procedure_types: FacetValue[];
  departments: FacetValue[];
  cpv_divisions: FacetValue[];
  amount_ranges: FacetValue[];
}

export interface NoticeListResponse {
  items: NoticeListItem[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
  sort: SortOrder;
  facets: NoticeFacets;
}

export interface PresetResponse {
  slug: string;
  label: string;
  description: string;
  spec: {
    hard: Record<string, unknown>;
    interpretation?: string | null;
  };
}

export interface RegionOption {
  code: string;
  name: string;
}

export interface SortOption {
  value: SortOrder;
  label: string;
}

export interface FiltersResponse {
  presets: PresetResponse[];
  regions: RegionOption[];
  sorts: SortOption[];
}
