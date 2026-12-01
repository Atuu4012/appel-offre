import type { ReactNode } from "react";

import { ClockIcon } from "@/components/icons";
import { deadlineInfo } from "@/lib/format";
import { familyLabel, marketTypes, procedureLabel } from "@/lib/labels";

type Tone = "neutral" | "amber" | "rose" | "emerald" | "sky" | "violet" | "muted";

const TONES: Record<Tone, string> = {
  neutral: "border-white/10 bg-white/[0.04] text-slate-300",
  amber: "border-amber-400/30 bg-amber-400/10 text-amber-200",
  rose: "border-rose-400/25 bg-rose-400/10 text-rose-200",
  emerald: "border-emerald-400/25 bg-emerald-400/10 text-emerald-200",
  sky: "border-sky-400/25 bg-sky-400/10 text-sky-200",
  violet: "border-violet-400/25 bg-violet-400/10 text-violet-200",
  muted: "border-white/[0.07] bg-transparent text-slate-400",
};

export function Badge({
  children,
  tone = "neutral",
  title,
}: {
  children: ReactNode;
  tone?: Tone;
  title?: string;
}) {
  return (
    <span
      title={title}
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium leading-5 ${TONES[tone]}`}
    >
      {children}
    </span>
  );
}

export function FamilyBadge({ value }: { value: string | null }) {
  return <Badge tone="neutral">{familyLabel(value)}</Badge>;
}

export function MarketBadges({ value }: { value: string | null }) {
  const types = marketTypes(value);
  if (types.length === 0) return null;
  return (
    <>
      {types.map((type) => (
        <Badge key={type}>{type}</Badge>
      ))}
    </>
  );
}

export function ProcedureBadge({ value }: { value: string | null }) {
  if (!value) return null;
  return <Badge>{procedureLabel(value)}</Badge>;
}

export function DefenseBadge({ reason }: { reason?: string | null }) {
  return (
    <Badge tone="rose" title={reason ?? "Avis identifié comme relevant de la défense"}>
      Défense
    </Badge>
  );
}

export function DeadlineBadge({ value }: { value: string | null }) {
  const info = deadlineInfo(value);
  const tone: Tone =
    info.tone === "today" ? "rose" : info.tone === "soon" ? "amber" : info.tone === "closed" ? "muted" : "neutral";

  return (
    <Badge tone={tone} title={info.label}>
      <ClockIcon className="h-3 w-3" />
      {info.label}
    </Badge>
  );
}
