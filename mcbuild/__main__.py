"""CLI : python -m mcbuild <commande>

  construire <modèle...> [--face sud|ouest|nord|est] [--sortie build]
      -> build/<nom>.schem, build/datapack/, build/<nom>_*.png
  publier <modèle...>  range plan + .schem + datapack.zip + aperçus + README
      dans schemas_de_construction/<nom>/ (pour les retrouver vite sur GitHub)
  verifier            valide tous les modèles de modeles/
  liste               liste les modèles
"""
import argparse
import glob
import os
import shutil
import sys
import tempfile

from . import export, plan, render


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
    sub.add_parser("verifier")
    sub.add_parser("liste")
    a = ap.parse_args(argv)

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

    if a.cmd == "publier":
        for m in a.modeles:
            publish(m)
        return 0

    os.makedirs(a.sortie, exist_ok=True)
    vols = [build_one(m, a.sortie, a.face) for m in a.modeles]
    export.datapack(vols, os.path.join(a.sortie, "datapack"))
    print(f"sorties dans {a.sortie}/")
    return 0


def build_one(model, out, face="sud"):
    v0 = plan.load(model)
    v = v0.rotated(plan._ROT[face]).connect_all()
    v.meta = v0.meta
    n = v.meta["nom"]
    export.schem(v, os.path.join(out, f"{n}.schem"))
    render.render(v, os.path.join(out, f"{n}_vue.png"))
    render.render(v.rotated(3), os.path.join(out, f"{n}_vue2.png"))
    render.render(v, os.path.join(out, f"{n}_coupe.png"), cut_y=2)
    top = ", ".join(f"{k}×{c}" for k, c in list(v.counts().items())[:6])
    print(f"{n}: {v.size} -> {sum(v.counts().values())} blocs ({top}…)")
    return v


SCHEMAS_DIR = os.path.join(plan.ROOT, "schemas_de_construction")


def publish(model):
    src = model if os.path.exists(model) else plan.find_model(model)
    name = os.path.splitext(os.path.basename(src))[0]
    out = os.path.join(SCHEMAS_DIR, name)
    os.makedirs(out, exist_ok=True)
    v = build_one(src, out)
    shutil.copy(src, os.path.join(out, "plan.yaml"))
    with tempfile.TemporaryDirectory() as tmp:
        export.datapack([v], tmp)
        shutil.make_archive(os.path.join(out, f"{name}_datapack"), "zip", tmp)
    w, h, l = v.size
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write(f"""# {name}

{v.meta.get('description') or ''}

Taille : {w} × {h} × {l} (x × y × z), {sum(v.counts().values())} blocs. Façade au sud.

| Façade | Arrière | Intérieur (coupe y≤2) |
|---|---|---|
| ![](./{name}_vue2.png) | ![](./{name}_vue.png) | ![](./{name}_coupe.png) |

## Poser dans le monde
- **Vanilla** : dézipper `{name}_datapack.zip` dans `saves/<monde>/datapacks/`, `/reload`, puis `/function construction:{name}`.
- **WorldEdit/FAWE** : `{name}.schem` dans `config/worldedit/schematics/`, puis `//schem load {name}` et `//paste`.

Source : `plan.yaml` (copie de `{os.path.relpath(src, plan.ROOT)}`, à modifier là-bas puis `python -m mcbuild publier {name}`).
""")
    print(f"publié dans {os.path.relpath(out, plan.ROOT)}/")


if __name__ == "__main__":
    sys.exit(main())
