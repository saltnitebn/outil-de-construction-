"""CLI : python -m mcbuild <commande>

  construire <modèle...> [--face sud|ouest|nord|est] [--sortie build]
      -> build/<nom>.schem, build/datapack/, build/<nom>_*.png
  publier <modèle...>  range plan + .schem + datapack.zip + aperçus + README
      dans schemas_de_construction/<nom>/ (pour les retrouver vite sur GitHub)
  vite "<demande>" [--face] [--sortie build] [--apercu] [--publier]
      « cathédrale baroque », « village de 15 maisons nordique »… : générateur
      paramétrique, résultat en ~1 s (sans écrire de plan bloc par bloc)
  app [--port 8765] [--sans-fenetre]
      application PC : éditeur 3D (construction animée, balade, pose/casse de blocs)
      « place de marché avec 6 échoppes largeur=40 profondeur=30 » : taille exacte ;
      ailleurs, largeur= et profondeur= sont un maximum à ne pas dépasser
  --blocs fichier.json (construire, publier, vite, app, verifier) : blocs d'autres mods
  verifier            valide tous les modèles de modeles/
  liste               liste les modèles
  references [--famille F] [--region R] [--tout]
      bâtisses réelles validées par Nathan (references/batisses.yaml)
"""
import argparse
import glob
import os
import shutil
import sys
import tempfile
import time

from . import blocks, bourg, demande, export, plan, references, render


def _models():
    return sorted(glob.glob(os.path.join(plan.MODEL_DIR, "**", "*.yaml"), recursive=True))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mcbuild")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("construire")
    c.add_argument("modeles", nargs="+")
    c.add_argument("--face", default="sud", choices=["sud", "ouest", "nord", "est"])
    c.add_argument("--sortie", default="build")
    pub = sub.add_parser("publier")
    pub.add_argument("modeles", nargs="+")
    vi = sub.add_parser("vite")
    vi.add_argument("texte", nargs="+")
    vi.add_argument("--face", default="sud", choices=["sud", "ouest", "nord", "est"])
    vi.add_argument("--sortie", default="build")
    vi.add_argument("--apercu", action="store_true", help="dessiner les aperçus PNG (+1-3 s)")
    vi.add_argument("--publier", action="store_true", help="ranger dans schemas_de_construction/")
    ap_app = sub.add_parser("app")
    ap_app.add_argument("--port", type=int, default=8765)
    ap_app.add_argument("--sans-fenetre", action="store_true")
    ver = sub.add_parser("verifier")
    sub.add_parser("liste")
    rf = sub.add_parser("references")
    rf.add_argument("--famille")
    rf.add_argument("--region")
    rf.add_argument("--tout", action="store_true", help="inclure les refusées")
    for p in (c, pub, vi, ap_app, ver):
        p.add_argument("--blocs", action="append", default=[], help="JSON de blocs d'autres mods (docs/BLOCS_MODS.md)")
    a = ap.parse_args(argv)
    try:
        for f in getattr(a, "blocs", []):
            print("blocs de mods : " + ", ".join(blocks.charger_mods(f)))
        return _lancer(a)
    except ValueError as e:   # demande pas comprise, terrain trop petit, plan faux : une phrase, pas une trace
        print(f"Erreur : {e}", file=sys.stderr)
        return 2


def _lancer(a):

    if a.cmd == "references":
        bs = references.charger(None if a.tout else "valide", a.famille, a.region)
        for b in bs:
            print(f"{b['statut']:<7} {b['famille']:<16} {b['nom']} ({b['lieu']})")
        print(f"{len(bs)} bâtisses")
        return 0

    if a.cmd == "app":
        from . import app
        return app.lancer(a.port, not a.sans_fenetre)
    if a.cmd == "liste":
        for p in _models():
            print(os.path.relpath(p, plan.MODEL_DIR))
        return 0
    if a.cmd == "verifier":
        bad = 0
        for p in _models():
            try:
                v = plan.load(p)
                print(f"ok   {v.meta['nom']:<24} {v.size} {sum(v.counts().values())} blocs")
            except Exception as e:  # noqa: BLE001
                bad += 1
                print(f"ERR  {os.path.basename(p)}: {e}")
        return 1 if bad else 0

    if a.cmd == "vite":
        return vite(" ".join(a.texte), a.sortie, a.face, a.apercu, a.publier)
    if a.cmd == "publier":
        for m in a.modeles:
            publish(m)
        return 0

    os.makedirs(a.sortie, exist_ok=True)
    vols = [build_one(m, a.sortie, a.face) for m in a.modeles]
    export.datapack(vols, os.path.join(a.sortie, "datapack"))
    print(f"sorties dans {a.sortie}/")
    return 0


def vite(texte, out, face="sud", apercu=False, publier=False):
    t0 = time.perf_counter()
    v, d = demande.generer(texte)
    print(f"compris : {d['type']} · style {d['style']} · taille {d['taille']}"
          + (f" · {d['n']} maisons" if d["type"] in ("village", "bourg", "ville") else "") + f" · graine {d['graine']}")
    for i, e in enumerate(plan.tourner_emplacements(d["details"].get("emplacements") or [], v.size, plan._ROT[face]), 1):
        print(f"emplacement {i} : coin x={e['x']} z={e['z']}, {e['largeur']}×{e['profondeur']}, "
              f"comptoir au {e['face']} (milieu x={e['comptoir'][0]} z={e['comptoir'][1]})")
    if publier:
        out = os.path.join(SCHEMAS_DIR, d["nom"])
    os.makedirs(out, exist_ok=True)
    v = finish(v, out, face, apercu or publier)
    if publier:
        _zip_and_readme(v, out, f"`python -m mcbuild vite \"{texte}\" --publier`")
    else:
        export.datapack([v], os.path.join(out, "datapack"))
    n = d["details"]["lits"]
    print(f"lits : {n}" + (f" (soit {n} habitants)" if n else ""))
    if d["details"].get("services"):
        print("près de la place : " + ", ".join(bourg.NOMS[s["type"]].lower() for s in d["details"]["services"]))
    print(f"prêt en {time.perf_counter() - t0:.1f} s -> {out}/  (/function construction:{v.meta['nom']})")
    return 0


def finish(v0, out, face="sud", apercu=True):
    v = v0.rotated(plan._ROT[face]).connect_all()
    v.meta = v0.meta
    n = v.meta["nom"]
    export.schem(v, os.path.join(out, f"{n}.schem"))
    if apercu:
        render.render(v, os.path.join(out, f"{n}_vue.png"))
        render.render(v.rotated(3), os.path.join(out, f"{n}_vue2.png"))
        render.render(v, os.path.join(out, f"{n}_coupe.png"), cut_y=2 if not v.meta.get("sol") else 3)
    top = ", ".join(f"{k}×{c}" for k, c in list(v.counts().items())[:6])
    print(f"{n}: {v.size} -> {sum(v.counts().values())} blocs ({top}…)")
    return v


def build_one(model, out, face="sud"):
    v0 = plan.load(model)
    return finish(v0, out, face)


SCHEMAS_DIR = os.path.join(plan.ROOT, "schemas_de_construction")


def publish(model):
    src = model if os.path.exists(model) else plan.find_model(model)
    name = os.path.splitext(os.path.basename(src))[0]
    out = os.path.join(SCHEMAS_DIR, name)
    os.makedirs(out, exist_ok=True)
    v = build_one(src, out)
    shutil.copy(src, os.path.join(out, "plan.yaml"))
    rel = os.path.relpath(src, plan.ROOT)
    _zip_and_readme(v, out, f"`plan.yaml` (copie de `{rel}`, à modifier là-bas puis "
                            f"`python -m mcbuild publier {name}`)")


def _zip_and_readme(v, out, source):
    name = v.meta["nom"]
    with tempfile.TemporaryDirectory() as tmp:
        export.datapack([v], tmp)
        shutil.make_archive(os.path.join(out, f"{name}_datapack"), "zip", tmp)
    w, h, l = v.size
    cut = "y≤3" if v.meta.get("sol") else "y≤2"
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write(f"""# {name}

{v.meta.get('description') or ''}

Taille : {w} × {h} × {l} (x × y × z), {sum(v.counts().values())} blocs. Façade au sud.

| Façade | Arrière | Intérieur (coupe {cut}) |
|---|---|---|
| ![](./{name}_vue2.png) | ![](./{name}_vue.png) | ![](./{name}_coupe.png) |

## Poser dans le monde
- **Vanilla** : dézipper `{name}_datapack.zip` dans `saves/<monde>/datapacks/`, `/reload`, puis `/function construction:{name}`.
- **WorldEdit/FAWE** : `{name}.schem` dans `config/worldedit/schematics/`, puis `//schem load {name}` et `//paste`.

Source : {source}.
""")
    print(f"publié dans {os.path.relpath(out, plan.ROOT)}/")


if __name__ == "__main__":
    sys.exit(main())
