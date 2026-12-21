"""CLI : python -m mcbuild <commande>

  construire <modèle...> [--face sud|ouest|nord|est] [--sortie build]
      -> build/<nom>.schem, build/datapack/, build/<nom>_*.png
  verifier            valide tous les modèles de modeles/
  liste               liste les modèles
"""
import argparse
import glob
import os
import sys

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

    os.makedirs(a.sortie, exist_ok=True)
    vols = []
    for m in a.modeles:
        v0 = plan.load(m)
        v = v0.rotated(plan._ROT[a.face]).connect_all()
        v.meta = v0.meta
        n = v.meta["nom"]
        export.schem(v, os.path.join(a.sortie, f"{n}.schem"))
        render.render(v, os.path.join(a.sortie, f"{n}_vue.png"))
        render.render(v.rotated(3), os.path.join(a.sortie, f"{n}_vue2.png"))
        render.render(v, os.path.join(a.sortie, f"{n}_coupe.png"), cut_y=2)
        vols.append(v)
        top = ", ".join(f"{k}×{c}" for k, c in list(v.counts().items())[:6])
        print(f"{n}: {v.size} -> {sum(v.counts().values())} blocs ({top}…)")
    export.datapack(vols, os.path.join(a.sortie, "datapack"))
    print(f"sorties dans {a.sortie}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
