const DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/;

const dateFormatter = new Intl.DateTimeFormat("fr-FR", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

const dateTimeFormatter = new Intl.DateTimeFormat("fr-FR", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "Europe/Paris",
});

const amountFormatter = new Intl.NumberFormat("fr-FR", {
  style: "currency",
  currency: "EUR",
  maximumFractionDigits: 0,
});

const compactAmountFormatter = new Intl.NumberFormat("fr-FR", {
  style: "currency",
  currency: "EUR",
  notation: "compact",
  maximumFractionDigits: 1,
});

const countFormatter = new Intl.NumberFormat("fr-FR");

function parse(value: string): Date {
  return new Date(DATE_ONLY.test(value) ? `${value}T12:00:00Z` : value);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "Date inconnue";
  const date = parse(value);
  if (Number.isNaN(date.getTime())) return value;
  return dateFormatter.format(date);
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "Date limite inconnue";
  const date = parse(value);
  if (Number.isNaN(date.getTime())) return value;
  return dateTimeFormatter.format(date);
}

export function formatAmount(value: number | null | undefined): string {
  if (value === null || value === undefined) return "Montant non communiqué";
  return amountFormatter.format(value);
}

export function formatAmountCompact(value: number | null | undefined): string {
  if (value === null || value === undefined) return "Montant n.c.";
  return compactAmountFormatter.format(value);
}

export function formatCount(value: number): string {
  return countFormatter.format(value);
}

export function plural(count: number, singular: string, pluralForm?: string): string {
  return count > 1 ? (pluralForm ?? `${singular}s`) : singular;
}

function parisDayKey(date: Date): string {
  return new Intl.DateTimeFormat("en-CA", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone: "Europe/Paris",
  }).format(date);
}

export type DeadlineTone = "closed" | "today" | "soon" | "open";

export interface DeadlineInfo {
  label: string;
  tone: DeadlineTone;
  days: number | null;
}

export function deadlineInfo(value: string | null | undefined, now = new Date()): DeadlineInfo {
  if (!value) {
    return { label: "Date limite inconnue", tone: "closed", days: null };
  }
  const end = parse(value);
  if (Number.isNaN(end.getTime())) {
    return { label: "Date limite inconnue", tone: "closed", days: null };
  }

  const endKey = parisDayKey(end);
  const startKey = parisDayKey(now);
  const days = Math.round(
    (Date.parse(`${endKey}T00:00:00Z`) - Date.parse(`${startKey}T00:00:00Z`)) / 86_400_000,
  );

  if (days < 0) {
    return { label: "Clôturé", tone: "closed", days };
  }
  if (days === 0) {
    return { label: "Clôture aujourd'hui", tone: "today", days };
  }
  if (days <= 7) {
    return { label: `Clôture dans ${days} j`, tone: "soon", days };
  }
  return { label: `Clôture le ${formatDate(value)}`, tone: "open", days };
}

export function truncate(value: string, max = 160): string {
  if (value.length <= max) return value;
  return `${value.slice(0, max).trimEnd()}…`;
}
