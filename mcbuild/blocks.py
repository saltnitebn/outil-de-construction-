"""États de blocs : lecture, validation (registre 1.21.1), rotation, connexions."""
import difflib
import functools
import json
import os
import re

_REG = None
HORIZ = ["north", "east", "south", "west"]  # sens horaire vu du dessus


def registry():
    global _REG
    if _REG is None:
        p = os.path.join(os.path.dirname(__file__), "data", "blocks_1.21.1.json")
        with open(p) as f:
            _REG = json.load(f)
    return _REG


class Block:
    """Bloc immuable : nom sans 'minecraft:' + propriétés complètes."""
    __slots__ = ("name", "props", "_key")

    def __init__(self, name, props):
        self.name = name
        self.props = dict(props)
        self._key = (name, tuple(sorted(self.props.items())))

    def __eq__(self, o): return isinstance(o, Block) and self._key == o._key
    def __hash__(self): return hash(self._key)

    def __str__(self):
        """Forme courte : seules les propriétés différentes du défaut."""
        dflt = registry()[self.name][0]
        diff = [f"{k}={v}" for k, v in sorted(self.props.items()) if dflt.get(k) != v]
        return "minecraft:" + self.name + (f"[{','.join(diff)}]" if diff else "")

    def full(self):
        ps = ",".join(f"{k}={v}" for k, v in sorted(self.props.items()))
        return "minecraft:" + self.name + (f"[{ps}]" if ps else "")

    def with_props(self, **kw):
        p = dict(self.props); p.update(kw)
        return Block(self.name, p)


_RE = re.compile(r"^(?:minecraft:)?([a-z0-9_]+)(?:\[(.*)\])?$")


def parse(text):
    """'spruce_stairs[facing=north,half=top]' -> Block validé (défauts complétés)."""
    m = _RE.match(text.strip())
    if not m:
        raise ValueError(f"bloc illisible: {text!r}")
    name, raw = m.group(1), m.group(2)
    reg = registry()
    if name not in reg:
        sug = difflib.get_close_matches(name, reg.keys(), 3)
        raise ValueError(f"bloc inconnu: {name!r} (vouliez-vous {', '.join(sug) or '?'})")
    dflt, allowed, _ = reg[name]
    props = dict(dflt)
    for kv in filter(None, (raw or "").split(",")):
        k, _, v = kv.strip().partition("=")
        if k not in allowed:
            raise ValueError(f"{name}: propriété inconnue {k!r} (possibles: {', '.join(allowed)})")
        if v not in allowed[k]:
            raise ValueError(f"{name}: {k}={v!r} invalide (possibles: {', '.join(allowed[k])})")
        props[k] = v
    return Block(name, props)


AIR = parse("air")


@functools.lru_cache(maxsize=None)
def rotate(b, quarters):
    """Tourne l'état d'un bloc de quarters × 90° dans le sens horaire (vu du dessus)."""
    q = quarters % 4
    if q == 0 or b is None:
        return b
    p = dict(b.props)
    for k in ("facing", "horizontal_facing"):
        if p.get(k) in HORIZ:
            p[k] = HORIZ[(HORIZ.index(p[k]) + q) % 4]
    if q % 2 and p.get("axis") in ("x", "z"):
        p["axis"] = "z" if p["axis"] == "x" else "x"
    if "rotation" in p:
        p["rotation"] = str((int(p["rotation"]) + 4 * q) % 16)
    if all(d in p for d in HORIZ):  # clôtures, vitres, murets...
        old = {d: b.props[d] for d in HORIZ}
        for i, d in enumerate(HORIZ):
            p[HORIZ[(i + q) % 4]] = old[d]
    return Block(b.name, p)


# --- connexions automatiques des clôtures / vitres / murets -------------------
_NOT_SOLID = ("stairs", "slab", "carpet", "lantern", "door", "sign", "torch", "button",
              "candle", "pot", "banner", "rail", "plate", "leaves", "chest",
              "head", "skull", "flower", "sapling", "bed", "anvil", "campfire", "bell")


def _family(b):
    n = b.name
    if n.endswith("_fence") or n.endswith("_fence_gate"):
        return "nether" if n.startswith("nether_brick") else "wood_fence"
    if n.endswith("_pane") or n == "iron_bars":
        return "pane"
    if n.endswith("_wall") and "wall_" not in n:
        return "wall"
    return None


def _solid(b):
    return b is not None and registry()[b.name][2] == 1 and _family(b) is None \
        and not any(s in b.name for s in _NOT_SOLID)


def connect(get, x, y, z, b):
    """Calcule north/east/south/west d'une clôture/vitre/muret selon ses voisins."""
    fam = _family(b)
    if fam is None or b.name.endswith("_fence_gate"):
        return b
    p = dict(b.props)
    for d, (dx, dz) in zip(HORIZ, [(0, -1), (1, 0), (0, 1), (-1, 0)]):
        n = get(x + dx, y, z + dz)
        nf = _family(n) if n is not None else None
        ok = _solid(n) or (nf is not None and nf == fam)
        if fam == "wall":
            p[d] = "low" if ok else "none"
        else:
            p[d] = "true" if ok else "false"
    return Block(b.name, p)
