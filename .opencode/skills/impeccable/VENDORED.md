# Impeccable — vendored skill

- **Source** : <https://github.com/pbakaus/impeccable>
- **Version** : 4.11.1 (moteur `0.1.31`)
- **Commit** : `2fc5e1459efbbf06d92c7306517c286bf12490cf` (2026-11-26)
- **Licence** : Apache 2.0 (voir `LICENSE` et `NOTICE.md`)

Copie manuelle de `.agent/skills/impeccable/` (aucun Node requis). Seule
modification : les chemins internes `.agent/skills/impeccable` ont été réécrits
en `.opencode/skills/impeccable` pour qu'OpenCode résolve les scripts et les
références depuis ce dossier.

Mise à jour :

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/pbakaus/impeccable.git /tmp/impeccable-src
cd /tmp/impeccable-src && git sparse-checkout set .agent
DEST=/mnt/c/Users/Arthur/Desktop/appel-offre/.opencode/skills/impeccable
rm -rf "$DEST" && cp -a .agent/skills/impeccable "$DEST"
cd /mnt/c/Users/Arthur/Desktop/appel-offre
grep -rl '\.agent/skills/impeccable' "$DEST" \
  | xargs sed -i 's|\.agent/skills/impeccable|.opencode/skills/impeccable|g'
curl -fsSL https://raw.githubusercontent.com/pbakaus/impeccable/main/LICENSE -o "$DEST/LICENSE"
curl -fsSL https://raw.githubusercontent.com/pbakaus/impeccable/main/NOTICE.md -o "$DEST/NOTICE.md"
```

Le binaire du moteur (détecteur, captures) n'est pas versionné : il est
téléchargé au premier appel de `scripts/impeccable` dans `~/.impeccable/bin/`.
