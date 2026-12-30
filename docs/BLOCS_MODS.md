# Blocs d'autres mods

mcbuild connaît tous les blocs de Minecraft 1.21.1. Pour les blocs d'un mod, il lui faut un fichier JSON
qui dit leur nom et leurs propriétés, comme dans le fichier `blockstates` du mod :

```json
{
  "colonie:trade_counter": {
    "proprietes": {"facing": ["north", "south", "east", "west"]},
    "defaut": {"facing": "north"},
    "couleur": "#8a5a2b",
    "boite": [0, 0, 0, 1, 0.9, 1]
  },
  "colonie:coin_pile": {}
}
```

Tout est facultatif sauf le nom :
- `proprietes` : valeurs possibles de chaque propriété ; `defaut` : sinon la première de la liste.
- `couleur` : teinte dans l'aperçu et l'atelier (sinon une couleur sobre, toujours la même).
- `boite` : forme dans l'aperçu, `[x0, y0, z0, x1, y1, z1]` entre 0 et 1, bloc tourné vers le nord.
- `plein` : `true` si les vitres et barrières voisines s'y accrochent (par défaut : oui quand la boîte est un cube).

## Où mettre le fichier
- **En ligne de commande** : `--blocs mes_blocs.json` (`construire`, `publier`, `vite`, `verifier`, `app`).
- **Dans un plan** : `blocs: mes_blocs.json` en tête du plan YAML, chemin relatif au plan.
- **Dans l'atelier** : `blocs_mods.json` dans `Documents/Atelier de construction/` (ou à la racine du dépôt), lu au lancement.
- `mcbuild/data/blocs_mods.json` est chargé d'office ; `colonie:trade_counter` y est déjà.

Ensuite le bloc s'écrit comme les autres dans une palette : `T: colonie:trade_counter[facing=north]`.
Il tourne avec le bâtiment (`facing`, `axis`, `rotation`) et sort sous son vrai nom dans le `.schem` et le datapack.
Le mod doit être installé dans le jeu où tu colles le `.schem`.
