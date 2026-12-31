"""Ce qui pousse entre les maisons : jardins clos, puits, haies, bosquets, prés, champs.

Tout se pose après les maisons et les chemins, sur les cases que rien n'occupe (Plan.occ, Plan.rues).
"""
import math

from . import chateau
from .formes import V4, bord, dilate, disque, rect, ronge

FLEURS = ["poppy", "dandelion", "cornflower", "oxeye_daisy", "azure_bluet", "allium", "pink_tulip"]


def sec(st):
    return st["chemin"] in ("sand", "packed_mud")


def _grec(st):
    return st["mur"] == "white_concrete" and st.get("maisons") == "plat"


def planter(g, x, z, rng, st, essence=None):
    """Un arbre du pays : palmier, cyprès, sapin, cerisier, chêne."""
    if sec(st):
        h = rng.randint(6, 9)     # palmier
        g.fill("jungle_log", x, 1, z, x, h, z)
        for a, b in V4:
            for k in (1, 2, 3):
                g.put("jungle_leaves", x + a * k, h + 1 - (k == 3), z + b * k, persistent="true")
            g.put("jungle_leaves", x + a + b, h, z + b + a, persistent="true")
        g.put("jungle_leaves", x, h + 1, z, persistent="true")
        return
    e = essence or espece(rng, st)
    if e == "cypres":
        h = rng.randint(7, 10)
        g.fill("spruce_log", x, 1, z, x, 2, z)
        for y in range(2, h + 1):
            g.pose("spruce_leaves", disque(x, z, 1 if y < h - 2 else 0), y, persistent="true")
    elif e == "sapin":
        chateau.sapin(g, x, 1, z, rng.randint(6, 10))
    else:
        g.arbre(x, 1, z, e + "_log", e + "_leaves", rng.randint(3, 6), rng.uniform(2, 3))


def espece(rng, st):
    if _grec(st) and rng.random() < .6:
        return "cypres"
    if st["mur"] == "spruce_planks" or rng.random() < .25:
        return "sapin"
    return rng.choice(["oak", "oak", "birch", "cherry" if "bamboo" in st["sol"] else "oak"])


# --- jardins de parcelle -----------------------------------------------------------------------
def jardin(g, P, E, rang, rng, st):
    """Parcelle E clôturée derrière ou à côté d'une maison. rang : 0 pauvre (potager, basse-cour), 2 riche (parterres)."""
    x0, z0 = min(E); x1, z1 = max(E)
    dedans = sorted(ronge(E))
    L, l = x1 - x0 - 1, z1 - z0 - 1
    if sec(st):
        quoi = rng.choice(["potager", "cour"])
        clot = rng.choice(["mud_brick_wall", "oak_fence"]) if not _grec(st) else "sandstone_wall"
    else:
        quoi = rng.choice([["potager", "potager", "potager", "cour", "verger"], ["potager", "potager", "verger", "fleurs", "cour"],
                           ["fleurs", "fleurs", "verger", "puits"]][rang])
        clot = rng.choice([["oak_fence", "spruce_fence", "spruce_fence"], ["oak_fence", "cobblestone_wall", "spruce_fence", "oak_leaves"],
                           ["oak_leaves", "stone_brick_wall", "azalea_leaves"]][rang])
    for p in bord(E):
        g.put(clot, p[0], 1, p[1], **({"persistent": "true"} if clot.endswith("leaves") else {}))
    # un portillon là où l'on peut arriver
    cotes = [(x, z, a, b) for x, z in bord(E) for a, b in V4
             if (x - a, z - b) in ronge(E) and (x + a, z + b) not in P.occ and P.marge(x + a, z + b) > 3 and g.get(x + a, 1, z + b) is None]
    cotes.sort(key=lambda q: (0 if (q[0] + q[2], q[1] + q[3]) in P.rues else 1, math.hypot(q[0] - P.c, q[1] - P.c)))
    porte = cotes[0] if cotes else None
    if porte:
        x, z, a, b = porte
        g.put("spruce_fence_gate" if clot != "oak_fence" else "oak_fence_gate", x, 1, z, facing="south" if b else "east")
        g.put("dirt_path", x, 0, z)
    allee = set()
    if porte and quoi != "cour":                  # petite allée depuis le portillon
        x, z, a, b = porte
        n = (l if b else L) - 1
        allee = {(x - a * i, z - b * i) for i in range(1, max(2, n))} & set(dedans)
    if quoi == "potager":
        cult = rng.sample(["wheat", "carrots", "potatoes", "beetroots"], 2)
        ax = 0 if L >= l else 1
        eau = (x0 + x1) // 2 if ax == 0 else (z0 + z1) // 2
        for p in dedans:
            if p in allee:
                g.put("dirt_path", p[0], 0, p[1])
            elif p[ax] == eau:
                g.put("water", p[0], 0, p[1])
            else:
                k = cult[(p[1 - ax] // 2) % 2]
                g.put("farmland", p[0], 0, p[1], moisture="7")
                g.put(k, p[0], 1, p[1], age=str(rng.choice([2, 3, 3]) if k == "beetroots" else rng.choice([4, 6, 7, 7])))
        if len(dedans) > 14 and not allee & {dedans[0]}:
            g.put("coarse_dirt", *dedans[0][:1], 0, dedans[0][1]); g.put("composter", dedans[0][0], 1, dedans[0][1])
    elif quoi == "fleurs":
        f = rng.sample(FLEURS, 3)
        for p in dedans:
            if p in allee:
                g.put("gravel", p[0], 0, p[1])
            elif any((p[0] + a, p[1] + b) in allee for a, b in V4) or p in bord(set(dedans)):
                g.put(f[(p[0] + p[1]) % 3], p[0], 1, p[1])
            elif rng.random() < .35:
                g.put("short_grass", p[0], 1, p[1])
        if L >= 4 and l >= 4:
            x, z = (x0 + x1) // 2, (z0 + z1) // 2
            q = next(((x + a, z + b) for a in (0, 1, -1) for b in (0, 1, -1) if (x + a, z + b) in ronge(set(dedans)) - allee), None)
            if q:
                g.put("flowering_azalea", q[0], 1, q[1])
    elif quoi == "verger":
        es = rng.choice(["oak", "birch", "cherry"]) if not _grec(st) else "oak"
        poses = []
        for p in dedans:
            if p not in allee and x0 + 1 < p[0] < x1 - 1 and z0 + 1 < p[1] < z1 - 1 and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 4 for q in poses) and len(poses) < 4 \
                    and all(g.get(a, y, b) is None for a, b in rect(p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2) for y in (3, 4, 5, 6)):
                poses.append(p)
                g.arbre(p[0], 1, p[1], es + "_log", es + "_leaves", 2, 1.8)
        for p in dedans:
            if g.get(p[0], 1, p[1]) is None and p not in allee and rng.random() < .5:
                g.put(rng.choice(["short_grass", "short_grass", "dandelion", "azure_bluet"]), p[0], 1, p[1])
    else:                                          # basse-cour, ou petit puits
        for p in dedans:
            g.put(rng.choice(["coarse_dirt", "coarse_dirt", "dirt_path", "rooted_dirt"]) if not sec(st) else "packed_mud", p[0], 0, p[1])
        libres = [p for p in dedans if not porte or abs(p[0] - porte[0]) + abs(p[1] - porte[1]) > 2]
        if quoi == "puits" and L >= 5 and l >= 5:
            chateau.puits(g, (x0 + x1) // 2, (z0 + z1) // 2)
        elif len(libres) > 5:
            for p, k in zip(rng.sample(libres, min(len(libres), 5)), ("hay_block", "barrel", "composter", "water_cauldron", "hay_block")):
                g.put(k, p[0], 1, p[1], **({"level": "3"} if k == "water_cauldron" else {"facing": "up"} if k == "barrel" else {}))
    return quoi


def puits_publics(g, P, n, rng):
    """Un puits par petit quartier, au bord d'une ruelle ; renvoie leurs positions."""
    out = []
    cand = [(x + s * round((lg / 2 + 3) * math.cos(a + math.pi / 2)), z + s * round((lg / 2 + 3) * math.sin(a + math.pi / 2)))
            for pts, lg, niv in P.troncons for x, z, a in pts[4:-2:3] for s in (-1, 1)]
    rng.shuffle(cand)
    for x, z in cand:
        E = rect(x - 2, z - 2, x + 2, z + 2)
        if len(out) >= n:
            break
        if P.marge(x, z) < 9 or math.hypot(x - P.c, z - P.c) < 22 or any(math.hypot(x - a, z - b) < 30 for a, b in out) or E & (P.occ | P.rues | P.reserve):
            continue
        out.append((x, z)); P.occ |= E
    return out


def poser_puits(g, puits, st, pave):
    for x, z in puits:
        g.pose(pave, rect(x - 2, z - 2, x + 2, z + 2), 0)
        chateau.puits(g, x, z)
        g.put("oak_fence", x - 2, 1, z + 2); g.put("lantern", x - 2, 2, z + 2); g.put("water_cauldron", x + 2, 1, z + 2, level="2")


# --- prés, bosquets, champs ----------------------------------------------------------------------
def _bruit(rng, D, pas):
    """Bruit doux 0..1, interpolé : fait des taches, pas du poivre."""
    n = D // pas + 3
    G = [[rng.random() for _ in range(n)] for _ in range(n)]
    lisse = lambda t: t * t * (3 - 2 * t)

    def f(x, z):
        i, j = x // pas, z // pas
        u, v = lisse(x % pas / pas), lisse(z % pas / pas)
        return (G[i][j] * (1 - u) + G[i + 1][j] * u) * (1 - v) + (G[i][j + 1] * (1 - u) + G[i + 1][j + 1] * u) * v
    return f


def _champ(g, P, x, z, rng, pris):
    a, b = rng.randint(6, 13), rng.randint(5, 9)
    E = rect(x, z, x + a, z + b)
    if dilate(E, 1) & pris or any(not (0 < q[0] < P.D and 0 < q[1] < P.D) or P.marge(*q) > -5 or g.get(q[0], 1, q[1]) is not None for q in E):
        return False
    cult = rng.choice(["wheat", "wheat", "carrots", "potatoes"])
    for q in ronge(E):
        eau = (q[0] - x) % 7 == 3
        g.put("water" if eau else "farmland", q[0], 0, q[1], **({} if eau else {"moisture": "7"}))
        if not eau:
            g.put(cult, q[0], 1, q[1], age="7")
    g.pose("oak_fence", E - ronge(E), 1); g.put("oak_fence_gate", x + a // 2 + 1, 1, z + b, facing="south")
    pris |= dilate(E, 1)
    return True


def verdure(g, P, rng, st, chemins, champs=True):
    """Champs au dehors, bosquets dans les creux, puis herbes hautes et fleurs par taches : peu de pelouse nue."""
    s, D = sec(st), P.D
    pris = P.occ | P.rues | {q for x, z in chemins for q in disque(x, z, 3)}
    if champs:
        n = 0
        for _ in range(500):
            a = rng.random() * 6.283
            r = P.rayon(a) + rng.uniform(7, 20)
            n += _champ(g, P, round(P.c + r * math.cos(a)), round(P.c + r * math.sin(a)), rng, pris)
            if n > P.R // 6:
                break
    vide = lambda x, z: (x, z) not in pris and g.get(x, 1, z) is None
    # bosquets : 3 à 8 arbres d'une même espèce, sous-bois
    centres, tous = [], []
    for _ in range(D * D // 45):
        x, z = rng.randrange(6, D - 6), rng.randrange(6, D - 6)
        dedans = P.marge(x, z) > 5
        if abs(P.marge(x, z)) < 6 or any(math.hypot(x - a, z - b) < (13 if dedans else 17) for a, b in centres):
            continue
        r = rng.uniform(4, 6) if dedans else rng.uniform(5, 9)
        zone = [q for q in disque(x, z, r) if vide(*q)]
        if len(zone) < (.55 if dedans else .7) * 3.14 * r * r:
            continue
        centres.append((x, z))
        es = espece(rng, st)
        rng.shuffle(zone)
        k = rng.randint(3, 5) if dedans else rng.randint(4, 9)
        for p in zone:
            if k == 0:
                break
            tour = rect(p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2)
            if any(math.hypot(p[0] - a, p[1] - b) < 3.2 for a, b in tous) or not (3 < p[0] < D - 4 and 3 < p[1] < D - 4) \
                    or any(q in P.rues for q in disque(p[0], p[1], 1)) or any(g.get(q[0], y, q[1]) is not None and "leaves" not in g.get(q[0], y, q[1]).name for q in tour for y in (3, 5, 7)):
                continue
            planter(g, p[0], p[1], rng, st, es if rng.random() < .85 else None)
            tous.append(p); pris.add(p); k -= 1
        if not s:
            for p in zone:
                if vide(*p):
                    q = rng.random()
                    if q < .3:
                        g.put(rng.choice(["podzol", "coarse_dirt", "moss_block"]), p[0], 0, p[1])
                    if q < .45:
                        g.put(rng.choice(["fern", "fern", "short_grass", "brown_mushroom" if q < .3 else "short_grass"]), p[0], 1, p[1])
    # un arbre seul ou un buisson ici et là
    for _ in range(D * D // 120):
        x, z = rng.randrange(4, D - 4), rng.randrange(4, D - 4)
        if abs(P.marge(x, z)) < 5 or not vide(x, z):
            continue
        if rng.random() < .35 and all(vide(*q) and g.get(q[0], 4, q[1]) is None for q in disque(x, z, 3)):
            planter(g, x, z, rng, st); pris.add((x, z))
        elif not s:
            for q in disque(x, z, rng.choice([0, 1])):
                if vide(*q):
                    g.put(rng.choice(["oak_leaves", "oak_leaves", "azalea", "flowering_azalea"]), q[0], 1, q[1])
    # tapis d'herbe : denses, fleuris ou usés selon l'endroit
    h, f = _bruit(rng, D, 9), _bruit(rng, D, 13)
    for x in range(D):
        for z in range(D):
            if not vide(x, z) or P.marge(x, z) > -3 and abs(P.marge(x, z)) < 3:
                continue
            a, b, r = h(x, z), f(x, z), rng.random()
            sol = g.get(x, 0, z)
            if s:
                if r < .05:
                    g.put("dead_bush", x, 1, z)
                elif a > .62 and r < .5 and sol is not None and sol.name == "sand":
                    g.put(rng.choice(["sandstone", "coarse_dirt", "sand"]), x, 0, z)
                continue
            if sol is None or sol.name != "grass_block":
                continue
            bord_rue = any((x + q, z + t) in P.rues for q, t in V4)
            if bord_rue and r < .4 or a < .22 and r < .5:
                g.put(rng.choice(["coarse_dirt", "rooted_dirt", "dirt_path"]), x, 0, z)
            elif b > .66 and r < .55:
                g.put(FLEURS[int(b * 97) % len(FLEURS)] if r < .3 else "short_grass", x, 1, z)
            elif r < .25 + .6 * a:
                g.put("fern" if r < .05 else "short_grass", x, 1, z)
    return len(centres)
