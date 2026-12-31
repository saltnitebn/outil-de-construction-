# outil-de-construction-
Générateur de constructions Minecraft piloté par IA : on décrit un bâtiment ou un village, Claude produit un plan bloc par bloc, l'outil le pose dans le monde. Modèles réutilisables, styles variés, intérieurs soignés.

**Toutes les constructions prêtes à poser : [schemas_de_construction/](schemas_de_construction/)** (plan, `.schem`, datapack, aperçus).

## Application PC : l'atelier 3D
**Installer sur Windows : [télécharger Atelier.exe](https://github.com/saltnitebn/outil-de-construction-/releases/latest/download/Atelier.exe)**,
puis double-clic (rien d'autre à installer, Python est inclus). Au premier lancement Windows peut afficher
« Windows a protégé votre ordinateur » : *Informations complémentaires* → *Exécuter quand même*.
À chaque nouvelle version, l'application affiche un bandeau « Mettre à jour » : un clic, elle se remplace et se relance.
Projets et exports : `Documents\Atelier de construction\`. L'exe est recompilé à chaque changement sur main
(`.github/workflows/windows.yml`).

Pour développer :
```bash
python -m mcbuild app        # ou double-clic sur Lancer_atelier.bat (Windows) / lancer_atelier.sh
```
Une fenêtre s'ouvre (Edge/Chrome en mode application, sinon le navigateur) :
- **Que veux-tu bâtir ?** Un bâtiment, un village, un bourg ou une ville (pays, empire, continent : bientôt). Pour un ensemble,
  cases à cocher avec nombre : maisons, cathédrale, château, guilde, tours, remparts (naturels, en cercle ou carrés), style ou pays,
  genre de chaque monument (style ou bâtisse validée ★),
  et « Inspiré de » une bâtisse validée (`references/gabarits.yaml`). Ou une phrase libre : « ville de 50 maisons avec
  une cathédrale, un château et des remparts en cercle », « château comme Neuschwanstein ».
- **Place de marché** (`mcbuild/place.py`) : « place de marché avec 6 échoppes largeur=40 profondeur=30 ». Taille exacte,
  emplacements vides de 5×4, au moins 7 blocs entre deux comptoirs ; leurs coordonnées sont affichées par `vite`.
- **Pyramides** (`mcbuild/pyramide.py`) : « grande pyramide égyptienne » (Khéops : couloirs, grande galerie, chambres de la reine
  et du roi) ou « pyramide maya » (El Castillo : quatre escaliers, temple, trône du jaguar à l'intérieur). Seule ou dans une ville.
- **Maisons médiévales** (`mcbuild/maisons.py`) : chaumière, longère, ferme avec grange, maison en pierre, maison en L, maison de ville étroite,
  maison-boutique, maison à tourelle. Dans une ville elles sont mélangées : les riches au centre, les pauvres près des remparts.
- **Mairie et guildes** (`mcbuild/bourg.py`) : « mairie » (13×13), guilde des aventuriers et guilde des marchands, en grand ou en « très petite » (13×13).
  Bourgs et villes les reçoivent d'office près de la place, porte sur la rue (« sans mairie », « sans guilde » pour s'en passer) ; jamais dans un village.
- **Châteaux bâtis pour eux-mêmes** (`mcbuild/forts.py`) : Neuschwanstein et Burg Eltz, seuls ou dans une ville.
- **Nombre de lits** affiché à la fin de chaque génération (un lit = un habitant).
- **Tenir dans un terrain** : `largeur=` et `profondeur=` donnent la taille maximale de n'importe quel bâtiment seul.
- **Blocs d'autres mods** : un fichier JSON suffit ([docs/BLOCS_MODS.md](docs/BLOCS_MODS.md)).
- **Panneaux et coffres** : textes et contenus sont enregistrés dans le `.schem` et le datapack.
- **Villes naturelles** (`mcbuild/ville.py`, `mcbuild/nature.py`) : rues sinueuses qui se ramifient, jardins clos, potagers, puits, bosquets et prés ; rues droites seulement avec des remparts
  carrés. Chaque lit et chaque salle du trône est atteignable à pied (vérifié par `mcbuild/marche.py` dans les tests).
- **La construction pousse sous tes yeux** : le sol s'étend depuis le centre puis les bâtiments montent
  couche par couche, blocs qui tombent en place (durée réglable, « Revoir la construction »).
- **Vue d'ensemble** : glisser pour tourner, clic droit glissé pour se déplacer, molette pour zoomer.
- **Se balader (B)** : à la première personne, ZQSD/WASD, saut, vol (F), collisions avec les murs.
- **Retoucher** : clic gauche casse, clic droit pose le bloc choisi (escaliers et portes orientés selon le regard),
  clic molette copie un bloc, `Ctrl Z` / `Ctrl Y`. Recherche de blocs en français (« lanterne », « escalier sapin »).
- **Voir l'intérieur** : curseur de coupe pour retirer les étages et retoucher les pièces meublées.
- **Enregistrer** le projet (`projets/<nom>.json`), le rouvrir plus tard, ouvrir aussi les modèles YAML.
- **Exporter pour Minecraft** : `.schem` + datapack zippé dans `build/<nom>/` ; **Publier** les range dans `schemas_de_construction/`.

Rien à installer en plus : serveur local en Python standard (`mcbuild/app.py`), rendu 3D three.js inclus
(`mcbuild/app/three.min.js`, licence MIT), aucun accès internet nécessaire.

**Vrais blocs Minecraft** : au lancement, l'atelier cherche le jeu installé (`.minecraft/versions/1.21.1/1.21.1.jar`,
sinon la version la plus récente) et lit ses blockstates, modèles 3D et textures : escaliers, barrières, portes,
vitres, plantes, herbe et feuilles teintées s'affichent comme dans le jeu. On peut aussi choisir un autre `.jar` ou
un resource pack (section « Apparence des blocs »). Rien n'est copié dans ce dépôt (textures © Mojang) ; sans jeu
trouvé, couleurs approchées. Coffres, lits, panneaux et bannières (dessinés à part par le jeu) restent en couleur.

## Mode rapide : une phrase → une construction en ~1 s
```bash
python -m mcbuild vite "une cathédrale baroque"            # ~1 s, datapack + .schem dans build/
python -m mcbuild vite "village de 15 maisons nordique" --apercu   # + aperçus PNG
python -m mcbuild vite "petite tour gothique" --publier     # rangé dans schemas_de_construction/
python -m mcbuild vite "cathedrale style=gothique taille=immense graine=7"  # paramètres forcés
```
Aucune IA ni plan bloc par bloc : la phrase est lue par mots-clés (`mcbuild/demande.py`) puis un
**générateur paramétrique** (`mcbuild/gen.py`) construit le bâtiment complet, intérieur compris.
- Types : `maison`, `guilde` (taverne, auberge), `tour` (donjon, phare), `pyramide` (égyptienne, maya), `cathedrale` (église, chapelle, basilique), `village` (+ nombre de maisons).
- Styles (`mcbuild/styles.py`) : `medieval`, `baroque`, `gothique`, `japonais`, `nordique`, `desert` (+ synonymes : viking, rococo, moyen âge…).
- Tailles : `très petit`, `petit`, `moyen`, `grand`, `immense`. Même phrase = même résultat ; `graine=N` pour une variante.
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
- `mcbuild/app.py` + `mcbuild/app/` : l'atelier 3D (serveur local + interface) ; `mcbuild/textures.py` lit les modèles et textures du jeu installé.

## Pourquoi pas un outil existant
- **Arnis** génère des villes réelles depuis OpenStreetMap : pas de plans sur mesure ni d'intérieurs.
- **WorldPainter / Terra** : terrain et biomes procéduraux, pas de bâtiments bloc par bloc.
- **WorldEdit, Litematica, structures vanilla** : on les réutilise comme *formats de sortie* (`.schem`, `.nbt`) au lieu de réinventer la pose de blocs.

## Bâtisses de référence

`references/batisses.yaml` : base de vrais bâtiments (châteaux, palais, villes, temples…) proposés par lots et triés par Nathan. On ne s'inspire que de ceux en `statut: valide`.

```
python -m mcbuild references                     # toutes les validées
python -m mcbuild references --famille chateau   # filtre (chateau, palais, village, religieux…)
python -m mcbuild references --tout              # avec les refusées
```
