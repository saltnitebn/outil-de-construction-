# outil-de-construction-
Générateur de constructions Minecraft piloté par IA : on décrit un bâtiment ou un village, Claude produit un plan bloc par bloc, l'outil le pose dans le monde. Modèles réutilisables, styles variés, intérieurs soignés.

**Toutes les constructions prêtes à poser : [schemas_de_construction/](schemas_de_construction/)** (plan, `.schem`, datapack, aperçus).

## Mode rapide : une phrase → une construction en ~1 s
```bash
python -m mcbuild vite "une cathédrale baroque"            # ~1 s, datapack + .schem dans build/
python -m mcbuild vite "village de 15 maisons nordique" --apercu   # + aperçus PNG
python -m mcbuild vite "petite tour gothique" --publier     # rangé dans schemas_de_construction/
python -m mcbuild vite "cathedrale style=gothique taille=immense graine=7"  # paramètres forcés
```
Aucune IA ni plan bloc par bloc : la phrase est lue par mots-clés (`mcbuild/demande.py`) puis un
**générateur paramétrique** (`mcbuild/gen.py`) construit le bâtiment complet, intérieur compris.
- Types : `maison`, `guilde` (taverne, auberge), `tour` (donjon, phare), `cathedrale` (église, chapelle, basilique), `village` (+ nombre de maisons).
- Styles (`mcbuild/styles.py`) : `medieval`, `baroque`, `gothique`, `japonais`, `nordique`, `desert` (+ synonymes : viking, rococo, moyen âge…).
- Tailles : `petit`, `moyen`, `grand`, `immense`. Même phrase = même résultat ; `graine=N` pour une variante.
- Pose : `/function construction:<nom>` place le bâtiment avec son sol (fondations, chemins) à vos pieds.

Le mode lent (plans YAML ci-dessous) reste là pour les pièces uniques et les retouches détaillées.

## Utilisation
```bash
pip install -r requirements.txt
python -m mcbuild liste                       # modèles disponibles
python -m mcbuild verifier                    # valide tous les plans
python -m mcbuild construire echoppe_marche --face est   # -> build/
python -m mcbuild publier echoppe_marche   # -> schemas_de_construction/echoppe_marche/
```
Sorties dans `build/` :
- `datapack/` : copier dans `saves/<monde>/datapacks/`, `/reload`, puis `/function construction:echoppe_marche` (pose à vos pieds, coin nord-ouest) ou `/place template construction:echoppe_marche ~ ~ ~ clockwise_90`. **Vanilla, aucun mod.**
- `<nom>.schem` : WorldEdit/FAWE (`//schem load <nom>` puis `//paste`), ou Litematica pour un calque.
- `<nom>_vue.png`, `_vue2.png`, `_coupe.png` : aperçus isométriques (coupe = intérieur jusqu'à y=2).

Version cible : Java 1.21.1 (`DATA_VERSION`/`PACK_FORMAT` dans `mcbuild/export.py`, registre de blocs dans `mcbuild/data/`).

## Architecture
- `modeles/` : plans YAML (format : [docs/FORMAT.md](docs/FORMAT.md)), un fichier = un modèle réutilisable.
- `mcbuild/plan.py` : lit un plan → volume de blocs (fill, walls, set, couches ASCII, `use` d'autres modèles avec rotation).
- `mcbuild/blocks.py` : validation des ids et propriétés (registre 1.21.1), rotation, connexions des clôtures.
- `mcbuild/export.py` : `.schem` (Sponge v2), structure `.nbt`, datapack.
- `mcbuild/render.py` : aperçu PNG pour vérifier sans lancer le jeu.

## Pourquoi pas un outil existant
- **Arnis** génère des villes réelles depuis OpenStreetMap : pas de plans sur mesure ni d'intérieurs.
- **WorldPainter / Terra** : terrain et biomes procéduraux, pas de bâtiments bloc par bloc.
- **WorldEdit, Litematica, structures vanilla** : on les réutilise comme *formats de sortie* (`.schem`, `.nbt`) au lieu de réinventer la pose de blocs.
