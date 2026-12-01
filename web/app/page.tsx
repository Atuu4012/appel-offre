import Link from "next/link";

import { ApiStatus } from "@/components/ApiStatus";
import { ChevronRightIcon } from "@/components/icons";

const API_DOCS = `${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/docs`;

const FEATURES = [
  {
    title: "Filtres prédéfinis",
    body: "Secteur CPV, région, montant, procédure, date limite, acheteur. Compilés en SQL paramétré, rapides et sans coût LLM.",
    tag: "SQL",
  },
  {
    title: "Langage naturel",
    body: "« Maintenance de serveurs pour des collectivités, hors défense » devient un QuerySpec validé, puis un pré-filtre SQL et une recherche sémantique.",
    tag: "LLM",
  },
  {
    title: "Alertes quotidiennes",
    body: "Sauvegardez une recherche, recevez chaque matin un digest des nouveaux marchés pertinents, avec une justification courte.",
    tag: "Digest",
  },
];

const ROADMAP = [
  { label: "Socle API, base et contrat de filtres", status: "Fait", tone: "done" },
  { label: "Ingestion BOAMP brute et idempotente", status: "J2 · fait", tone: "done" },
  { label: "Normalisation CPV, montant, lots, défense", status: "J3 · fait", tone: "done" },
  { label: "Edge cases + validation d'une fenêtre de 90 j", status: "J4 · fait", tone: "done" },
  { label: "Backfill 90 j + compilateur SQL + presets", status: "J5 · fait", tone: "done" },
  { label: "API notices, facettes et fiche détaillée", status: "J6 · fait", tone: "done" },
  { label: "Front liste, fiche et filtres", status: "J7 · fait", tone: "done" },
  { label: "Recherche hybride et qualification LLM", status: "J8–J12", tone: "next" },
  { label: "Alertes, évaluation, démo", status: "J13–J15", tone: "later" },
];

const STATS = [
  { value: "90 jours", label: "d'avis BOAMP ingérés" },
  { value: "7", label: "secteurs prédéfinis" },
  { value: "0", label: "LLM dans les filtres SQL" },
];

export default function Home() {
  return (
    <div className="relative min-h-screen overflow-hidden">
      <div className="pointer-events-none absolute -top-40 left-1/2 h-[32rem] w-[32rem] -translate-x-1/2 rounded-full bg-amber-500/10 blur-3xl" />

      <header className="relative mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <Link
          href="/"
          className="flex items-center gap-3 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-4 focus-visible:ring-offset-[#070b14]"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-400 font-bold text-[#0b1020] ring-1 ring-amber-300/40">
            VM
          </div>
          <div>
            <p className="text-sm font-semibold tracking-tight">Veille Marchés</p>
            <p className="text-xs text-slate-400">Appels d&apos;offres publics</p>
          </div>
        </Link>
        <div className="flex items-center gap-3">
          <span className="hidden rounded-full border border-amber-400/30 bg-amber-400/10 px-3 py-1 text-xs font-medium text-amber-200 sm:inline">
            Jour 7 · dev local
          </span>
          <Link
            href="/avis"
            className="hidden rounded-full border border-white/10 px-4 py-2 text-sm text-slate-300 transition hover:border-white/25 hover:text-white sm:inline-block"
          >
            Avis
          </Link>
          <a
            href={API_DOCS}
            className="rounded-full border border-white/10 px-4 py-2 text-sm text-slate-300 transition hover:border-white/25 hover:text-white"
          >
            API
          </a>
        </div>
      </header>

      <main className="relative mx-auto max-w-6xl px-6 pb-24 pt-10">
        <section className="max-w-3xl">
          <h1 className="text-balance text-4xl font-semibold leading-tight tracking-tight sm:text-6xl">
            La veille des marchés publics,
            <span className="text-slate-400"> sans le bruit.</span>
          </h1>
          <p className="mt-6 max-w-2xl text-pretty text-lg leading-relaxed text-slate-400">
            Explorez les avis BOAMP par secteur, région, montant et échéance. Les critères connus
            passent en SQL, le reste en recherche sémantique, et seuls les marchés pertinents sont
            qualifiés par un LLM, avec une justification.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              href="/avis"
              className="group inline-flex items-center gap-2 rounded-full bg-amber-400 px-5 py-2.5 text-sm font-semibold text-[#0b1020] transition hover:bg-amber-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#070b14]"
            >
              Explorer les avis
              <ChevronRightIcon className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </Link>
            <ApiStatus />
          </div>

          <dl className="mt-10 flex flex-wrap gap-x-8 gap-y-3 border-t border-white/[0.07] pt-5">
            {STATS.map((stat) => (
              <div key={stat.label} className="flex items-baseline gap-2">
                <dt className="text-sm font-semibold tabular-nums text-slate-200">
                  {stat.value}
                </dt>
                <dd className="text-xs text-slate-400">{stat.label}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="mt-14 overflow-hidden rounded-2xl border border-white/10 bg-white/[0.02]">
          <div className="grid divide-y divide-white/[0.07] md:grid-cols-3 md:divide-x md:divide-y-0">
            {FEATURES.map((feature) => (
              <article key={feature.title} className="p-6">
                <div className="mb-4 flex items-center justify-between gap-3">
                  <h2 className="font-medium text-white">{feature.title}</h2>
                  <span className="rounded-md border border-white/10 px-2 py-0.5 text-[10px] uppercase tracking-wider text-slate-400">
                    {feature.tag}
                  </span>
                </div>
                <p className="text-sm leading-relaxed text-slate-400">{feature.body}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="mt-6 grid gap-4 lg:grid-cols-[1.4fr_1fr]">
          <div className="rounded-2xl border border-white/10 bg-white/[0.02] p-6">
            <div className="mb-5 flex items-center justify-between">
              <h2 className="font-medium text-white">Feuille de route</h2>
              <span className="text-xs text-slate-400">3 semaines</span>
            </div>
            <ul className="space-y-4">
              {ROADMAP.map((item) => (
                <li key={item.label} className="flex items-center gap-3">
                  <span
                    className={`h-2 w-2 shrink-0 rounded-full ${
                      item.tone === "done"
                        ? "bg-emerald-400"
                        : item.tone === "next"
                          ? "bg-amber-400"
                          : "bg-slate-600"
                    }`}
                  />
                  <span className="flex-1 text-sm text-slate-300">{item.label}</span>
                  <span className="text-xs text-slate-400">{item.status}</span>
                </li>
              ))}
            </ul>
            <Link
              href="/avis"
              className="mt-5 inline-flex items-center gap-1 text-xs text-slate-400 transition hover:text-amber-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400/60"
            >
              Voir les avis ouverts
              <ChevronRightIcon className="h-3 w-3" />
            </Link>
          </div>

          <div className="rounded-2xl border border-white/10 bg-gradient-to-b from-white/[0.05] to-transparent p-6">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">
              Sous le capot
            </p>
            <ul className="mt-4 space-y-3 text-sm text-slate-300">
              <li className="flex justify-between gap-4">
                <span className="text-slate-400">API</span>
                <span>FastAPI · Python 3.12</span>
              </li>
              <li className="flex justify-between gap-4">
                <span className="text-slate-400">Données</span>
                <span>Postgres 16 · pgvector</span>
              </li>
              <li className="flex justify-between gap-4">
                <span className="text-slate-400">Agents</span>
                <span>Pydantic AI · LangGraph</span>
              </li>
              <li className="flex justify-between gap-4">
                <span className="text-slate-400">Retrieval</span>
                <span>LangChain · nemotron</span>
              </li>
              <li className="flex justify-between gap-4">
                <span className="text-slate-400">Traces</span>
                <span>LangSmith</span>
              </li>
            </ul>
          </div>
        </section>
      </main>

      <footer className="relative border-t border-white/5">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-6 py-6 text-xs text-slate-400 sm:flex-row sm:items-center sm:justify-between">
          <p>Données BOAMP · Licence Ouverte 2.0 (Etalab) · source BOAMP/DILA</p>
          <p>Développement local — aucune donnée personnelle collectée</p>
        </div>
      </footer>
    </div>
  );
}
