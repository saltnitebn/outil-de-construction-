"""États de blocs : lecture, validation (registre 1.21.1), rotation, connexions."""
import difflib
import functools
import json
import os
import re

_REG = None
MODS = {}   # "mod:bloc" -> {couleur, boite} pour l'aperçu
HORIZ = ["north", "east", "south", "west"]  # sens horaire vu du dessus


def registry():
    global _REG
    if _REG is None:
        p = os.path.join(os.path.dirname(__file__), "data", "blocks_1.21.1.json")
        with open(p) as f:
            _REG = json.load(f)
        charger_mods(os.path.join(os.path.dirname(__file__), "data", "blocs_mods.json"))
    return _REG


_ID = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")


def charger_mods(chemin):
    """Ajoute les blocs d'autres mods décrits dans un JSON (voir docs/BLOCS_MODS.md). Renvoie leurs noms."""
    try:
        with open(chemin, encoding="utf-8") as f:
            d = json.load(f)
    except OSError:
        raise ValueError(f"fichier de blocs introuvable : {chemin}") from None
    except ValueError as e:
        raise ValueError(f"{chemin} : JSON illisible ({e})") from None
    if not isinstance(d, dict):
        raise ValueError(f"{chemin} : il faut un objet {{\"mod:bloc\": {{...}}}}")
    reg, noms = registry(), []
    for nom, f in d.items():
        if nom.startswith("_"):   # commentaire
            continue
        f = f or {}
        if not _ID.match(nom) or nom.startswith("minecraft:"):
            raise ValueError(f"{chemin} : nom de bloc invalide {nom!r} (attendu « mod:bloc », en minuscules)")
        props = {k: [str(x).lower() for x in v] for k, v in (f.get("proprietes") or {}).items()}
        if not all(props.values()):
            raise ValueError(f"{chemin} : {nom} : une propriété n'a aucune valeur possible")
        dflt = {k: str((f.get("defaut") or {}).get(k, v[0])).lower() for k, v in props.items()}
        for k, v in dflt.items():
            if v not in props[k]:
                raise ValueError(f"{chemin} : {nom} : défaut {k}={v} absent des valeurs possibles")
        boite, coul = f.get("boite") or [0, 0, 0, 1, 1, 1], f.get("couleur")
        if len(boite) != 6 or not all(isinstance(c, (int, float)) and 0 <= c <= 1 for c in boite):
            raise ValueError(f"{chemin} : {nom} : « boite » attend 6 nombres entre 0 et 1")
        if coul is not None and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(coul)):
            raise ValueError(f"{chemin} : {nom} : « couleur » attend une valeur comme #8a5a2b")
        plein = f.get("plein", list(boite) == [0, 0, 0, 1, 1, 1])
        reg[nom] = [dflt, props, 1 if plein else 0]
        MODS[nom] = {"couleur": tuple(int(coul[i:i + 2], 16) for i in (1, 3, 5)) if coul else None, "boite": tuple(boite)}
        noms.append(nom)
    return noms


class Block:
    """Bloc immuable : nom sans 'minecraft:' + propriétés complètes."""
    __slots__ = ("name", "props", "_key")

    def __init__(self, name, props):
        self.name = name
        self.props = dict(props)
        self._key = (name, tuple(sorted(self.props.items())))

    def __eq__(self, o): return isinstance(o, Block) and self._key == o._key
    def __hash__(self): return hash(self._key)

    @property
    def id(self):
        return self.name if ":" in self.name else "minecraft:" + self.name

    def __str__(self):
        """Forme courte : seules les propriétés différentes du défaut."""
        dflt = registry()[self.name][0]
        diff = [f"{k}={v}" for k, v in sorted(self.props.items()) if dflt.get(k) != v]
        return self.id + (f"[{','.join(diff)}]" if diff else "")

    def full(self):
        ps = ",".join(f"{k}={v}" for k, v in sorted(self.props.items()))
        return self.id + (f"[{ps}]" if ps else "")

    def with_props(self, **kw):
        p = dict(self.props); p.update(kw)
        return Block(self.name, p)


_RE = re.compile(r"^(?:minecraft:)?((?:[a-z0-9_.-]+:)?[a-z0-9_./-]+)(?:\[(.*)\])?$")


def parse(text):
    """'spruce_stairs[facing=north,half=top]' -> Block validé (défauts complétés)."""
    m = _RE.match(text.strip())
    if not m:
        raise ValueError(f"bloc illisible: {text!r}")
    name, raw = m.group(1), m.group(2)
    reg = registry()
    if name not in reg and ":" in name:
        raise ValueError(f"bloc de mod inconnu: {name!r}. Décris-le dans un fichier JSON de blocs (docs/BLOCS_MODS.md)")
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


def tourner_boite(boite, facing):
    """Boîte d'un bloc de mod décrite face au nord, tournée vers facing."""
    x0, y0, z0, x1, y1, z1 = boite
    for _ in range(HORIZ.index(facing) if facing in HORIZ else 0):
        x0, z0, x1, z1 = 1 - z1, x0, 1 - z0, x1
    return (x0, y0, z0, x1, y1, z1)


# --- connexions automatiques des clôtures / vitres / murets -------------------
_NOT_SOLID = ("stairs", "slab", "carpet", "lantern", "door", "sign", "torch", "button",
              "candle", "pot", "banner", "rail", "plate", "leaves", "chest",
              "head", "skull", "flower", "sapling", "bed", "anvil", "campfire", "bell")


def _family(b):
    n = b.name
    if ":" in n:   # bloc de mod : ses liaisons ne sont pas devinées
        return None
    if n.endswith("_fence") or n.endswith("_fence_gate"):
        return "nether" if n.startswith("nether_brick") else "wood_fence"
    if n.endswith("_pane") or n == "iron_bars":
        return "pane"
    if n.endswith("_wall") and "wall_" not in n:
        return "wall"
    return None


def _solid(b):
    return b is not None and registry()[b.name][2] == 1 and _family(b) is None \
        and (":" in b.name or not any(s in b.name for s in _NOT_SOLID))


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
