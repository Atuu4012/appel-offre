import { SiteHeader } from "@/components/SiteHeader";

export default function AvisDetailLoading() {
  return (
    <div className="min-h-screen">
      <SiteHeader active="avis" />
      <main className="mx-auto max-w-5xl px-4 pb-20 pt-6 sm:px-6">
        <div className="h-4 w-24 animate-pulse rounded bg-white/[0.04]" />
        <div className="mt-6 flex gap-2">
          <div className="h-5 w-24 animate-pulse rounded-md bg-white/[0.05]" />
          <div className="h-5 w-20 animate-pulse rounded-md bg-white/[0.04]" />
        </div>
        <div className="mt-4 h-8 w-4/5 animate-pulse rounded-lg bg-white/[0.06]" />
        <div className="mt-2 h-8 w-2/5 animate-pulse rounded-lg bg-white/[0.05]" />
        <div className="mt-4 h-4 w-1/3 animate-pulse rounded bg-white/[0.04]" />

        <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1fr)_300px] lg:gap-10">
          <div className="space-y-4">
            <div className="h-5 w-36 animate-pulse rounded bg-white/[0.05]" />
            {Array.from({ length: 6 }).map((_, index) => (
              <div
                key={index}
                className="h-3.5 animate-pulse rounded bg-white/[0.03]"
                style={{ width: `${92 - index * 7}%` }}
              />
            ))}
          </div>
          <div className="h-72 animate-pulse rounded-2xl border border-white/10 bg-white/[0.02]" />
        </div>
      </main>
    </div>
  );
}
