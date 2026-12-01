# Front — Veille Marchés

Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4.

```bash
cp .env.example .env.local   # NEXT_PUBLIC_API_URL, défaut http://localhost:8000
npm install
npm run dev     # http://localhost:3000
npm run build
npm run lint
```

L'API est attendue sur `http://localhost:8000`.

## Routes

- `/` — présentation du produit et feuille de route.
- `/avis` — liste des avis BOAMP : recherche plein texte, presets sectoriels, région,
  montant, tri, avis encore ouverts, facettes (type d'avis, nature, procédure,
  département, division CPV, montant) et pagination. Tous les filtres vivent dans
  l'URL : une recherche est partageable et rechargeable.
- `/avis/[id]` — fiche d'un avis : objet, lots, codes CPV, montant, échéance,
  acheteur et lien BOAMP. L'identifiant peut être l'UUID ou le `source_id`.

Les pages sont des Server Components : elles appellent l'API en `no-store`, donc
les données restent fraîches. Les contrôles de filtre sont le seul composant client.
Les états chargement, erreur et liste vide sont couverts.

Voir `AGENT.md` pour l'architecture et la roadmap.
