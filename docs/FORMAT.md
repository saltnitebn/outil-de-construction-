# Format de plan (YAML)

Repère : **x = est, y = haut, z = sud**. `(0,0,0)` = coin nord-ouest du sol.
Convention : la **façade d'un modèle regarde le sud** (z max). On tourne à la construction.

```yaml
nom: echoppe_marche          # = nom du fichier, sert pour `use`
description: ...
style: medieval
tags: [marche, petit]
taille: [7, 6, 5]            # largeur x, hauteur y, profondeur z
palette:                     # 1 caractère -> bloc (id 1.21.1, validé)
  P: spruce_planks
  K: spruce_stairs[facing=north,half=top]
etapes:                      # appliquées dans l'ordre, la dernière écrase
  - fill P 0 0 0 6 0 3       # pavé plein
  - walls P 0 1 0 6 3 4      # 4 murs verticaux d'un pavé (ni sol ni toit)
  - set l 3 2 3 5 2 3        # blocs isolés (x y z, répétables)
  - y1: |                    # couche y=1, lignes = z (nord -> sud), colonnes = x
      LPPPPPL
      F.....F
  - y2-4: |                  # même grille répétée de y=2 à y=4
      ...
  - use coffre_tonneaux 2 1 1 ouest   # insère un modèle (coin min), façade tournée vers sud|ouest|nord|est
  - panneau 3 2 4 Boulangerie | Pain frais | 2 pièces   # texte d'un panneau déjà posé (4 lignes au plus)
  - coffre 1 1 1 bread 12 apple 5     # contenu d'un coffre, tonneau ou shulker déjà posé : objet nombre ...
```

Blocs d'autres mods : ajoute `blocs: mes_blocs.json` en tête du plan (voir [BLOCS_MODS.md](BLOCS_MODS.md)).

Caractères réservés dans les grilles : `.` = air (vide la case), ` ` ou `_` = ne pas toucher.
Une ligne plus courte que la largeur laisse le reste intact.

Automatique : propriétés non précisées = valeurs par défaut du jeu ; clôtures, vitres
et murets se relient tout seuls aux voisins ; rotation des `facing`, `axis`, `rotation`.

Les modèles vivent dans `modeles/<catégorie>/<nom>.yaml` et se réutilisent via `use`.
