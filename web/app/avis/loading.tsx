import { SiteHeader } from "@/components/SiteHeader";

function RowSkeleton() {
  return (
    <div className="px-4 py-5 sm:px-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:gap-5">
        <div className="flex-1 space-y-3">
          <div className="flex gap-2">
            <div className="h-5 w-24 animate-pulse rounded-md bg-white/[0.05]" />
            <div className="h-5 w-20 animate-pulse rounded-md bg-white/[0.04]" />
          </div>
          <div className="h-4 w-4/5 animate-pulse rounded bg-white/[0.06]" />
          <div className="h-3 w-1/2 animate-pulse rounded bg-white/[0.04]" />
          <div className="h-3 w-2/3 animate-pulse rounded bg-white/[0.03]" />
        </div>
        <div className="flex items-center justify-between gap-3 sm:w-40 sm:flex-col sm:items-end">
          <div className="h-4 w-20 animate-pulse rounded bg-white/[0.05]" />
          <div className="h-5 w-28 animate-pulse rounded-md bg-white/[0.04]" />
        </div>
      </div>
    </div>
  );
}

export default function AvisLoading() {
  return (
    <div className="min-h-screen">
      <SiteHeader active="avis" />
      <main className="mx-auto max-w-[1400px] px-4 pb-16 pt-7 sm:px-6">
        <div className="h-8 w-48 animate-pulse rounded-lg bg-white/[0.06]" />
        <div className="mt-3 h-4 w-96 max-w-full animate-pulse rounded bg-white/[0.04]" />

        <div className="mt-7 flex gap-2">
          <div className="h-11 flex-1 animate-pulse rounded-xl bg-white/[0.04]" />
          <div className="h-11 w-28 animate-pulse rounded-xl bg-white/[0.06]" />
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="h-8 w-32 animate-pulse rounded-full bg-white/[0.04]" />
          ))}
        </div>

        <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-[240px_minmax(0,1fr)] lg:gap-8">
          <div className="hidden space-y-3 lg:block">
            <div className="h-5 w-24 animate-pulse rounded bg-white/[0.05]" />
            {Array.from({ length: 8 }).map((_, index) => (
              <div key={index} className="h-7 w-full animate-pulse rounded-md bg-white/[0.03]" />
            ))}
          </div>

          <div>
            <div className="mb-3 h-4 w-40 animate-pulse rounded bg-white/[0.04]" />
            <div className="divide-y divide-white/[0.06] overflow-hidden rounded-2xl border border-white/10 bg-white/[0.015]">
              {Array.from({ length: 6 }).map((_, index) => (
                <RowSkeleton key={index} />
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
