"""Lecture des plans YAML et assemblage en volume de blocs.

Repère : x = est, y = haut, z = sud. Origine (0,0,0) = coin nord-ouest du sol.
Voir docs/FORMAT.md pour la syntaxe.
"""
import glob
import os
import re

import yaml

from . import blocks as B

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "modeles")
KEEP = set(" _")  # case laissée telle quelle dans le monde
_LAYER = re.compile(r"^y(\d+)(?:-(\d+))?$")


class Volume:
    def __init__(self, size):
        self.size = tuple(size)  # (largeur x, hauteur y, profondeur z)
        self.cells = {}          # (x,y,z) -> Block ; absent = ne pas toucher

    def set(self, x, y, z, b):
        w, h, l = self.size
        if not (0 <= x < w and 0 <= y < h and 0 <= z < l):
            raise ValueError(f"bloc hors du volume {self.size}: ({x},{y},{z}) {b}")
        self.cells[(x, y, z)] = b

    def get(self, x, y, z):
        return self.cells.get((x, y, z))

    def paste(self, other, ox, oy, oz):
        for (x, y, z), b in other.cells.items():
            self.set(x + ox, y + oy, z + oz, b)

    def rotated(self, quarters):
        """Rotation horaire (vu du dessus) de quarters × 90°."""
        v = self
        for _ in range(quarters % 4):
            w, h, l = v.size
            r = Volume((l, h, w))
            for (x, y, z), b in v.cells.items():
                r.cells[(l - 1 - z, y, x)] = B.rotate(b, 1)
            v = r
        return v

    def connect_all(self):
        for pos, b in list(self.cells.items()):
            self.cells[pos] = B.connect(self.get, *pos, b)
        return self

    def counts(self):
        c = {}
        for b in self.cells.values():
            if b.name != "air":
                c[b.name] = c.get(b.name, 0) + 1
        return dict(sorted(c.items(), key=lambda kv: -kv[1]))


_ROT = {"0": 0, "90": 1, "180": 2, "270": 3, "-90": 3,
        "sud": 0, "ouest": 1, "nord": 2, "est": 3}  # façade (avant) tournée vers...


def find_model(name):
    hits = glob.glob(os.path.join(MODEL_DIR, "**", f"{name}.yaml"), recursive=True)
    if not hits:
        raise ValueError(f"modèle introuvable: {name!r} (dans {MODEL_DIR})")
    return hits[0]


def load(path_or_name, _stack=()):
    path = path_or_name if os.path.exists(path_or_name) else find_model(path_or_name)
    if path in _stack:
        raise ValueError(f"inclusion circulaire: {path}")
    with open(path, encoding="utf-8") as f:
        plan = yaml.safe_load(f)
    return build(plan, _stack + (path,), origin=os.path.basename(path))


def build(plan, _stack=(), origin="plan"):
    vol = Volume(plan["taille"])
    pal = {".": B.AIR}
    for sym, txt in (plan.get("palette") or {}).items():
        if len(str(sym)) != 1 or sym in KEEP or sym == ".":
            raise ValueError(f"{origin}: symbole de palette invalide {sym!r} (1 caractère, ni ' ', '_', '.')")
        try:
            pal[str(sym)] = B.parse(str(txt))
        except ValueError as e:
            raise ValueError(f"{origin}: palette {sym}: {e}") from None

    def blk(sym, where):
        if sym not in pal:
            raise ValueError(f"{origin}: {where}: symbole {sym!r} absent de la palette")
        return pal[sym]

    for i, step in enumerate(plan.get("etapes") or [], 1):
        where = f"étape {i}"
        if isinstance(step, dict):  # couches  y1: | ...
            for key, grid in step.items():
                m = _LAYER.match(str(key))
                if not m:
                    raise ValueError(f"{origin}: {where}: clé {key!r} (attendu y3 ou y1-4)")
                y0 = int(m.group(1)); y1 = int(m.group(2) or y0)
                rows = str(grid).rstrip("\n").split("\n")
                for y in range(y0, y1 + 1):
                    for z, row in enumerate(rows):
                        for x, ch in enumerate(row):
                            if ch not in KEEP:
                                vol.set(x, y, z, blk(ch, f"{where} y{y} ligne {z + 1}"))
            continue
        op, *args = str(step).split()
        if op in ("fill", "walls"):
            s = blk(args[0], where)
            x0, y0, z0, x1, y1, z1 = map(int, args[1:7])
            for x in range(min(x0, x1), max(x0, x1) + 1):
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    for z in range(min(z0, z1), max(z0, z1) + 1):
                        if op == "fill" or x in (x0, x1) or z in (z0, z1):
                            vol.set(x, y, z, s)
        elif op == "set":  # set S x y z [x y z ...]
            s = blk(args[0], where)
            c = list(map(int, args[1:]))
            for j in range(0, len(c), 3):
                vol.set(c[j], c[j + 1], c[j + 2], s)
        elif op == "use":  # use modele x y z [rotation]
            sub = load(args[0], _stack)
            q = _ROT[args[4]] if len(args) > 4 else 0
            vol.paste(sub.rotated(q), *map(int, args[1:4]))
        else:
            raise ValueError(f"{origin}: {where}: opération inconnue {op!r}")
    vol.meta = {k: plan.get(k) for k in ("nom", "description", "style", "tags")}
    vol.meta["nom"] = vol.meta["nom"] or os.path.splitext(origin)[0]
    return vol
