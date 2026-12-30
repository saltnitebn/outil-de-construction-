"""Maisons, guilde et lieux de culte des villes : volumes variés, intérieurs meublés, façade au sud."""
import random

from . import entites
from .formes import Bat, V4, bord, dilate, disque, octo, rect, ronge
from .styles import STYLES, slab, stairs

COL = ["red", "blue", "green", "white", "brown", "cyan", "yellow", "orange"]
FLEURS = ["poppy", "dandelion", "azure_bluet", "allium", "red_tulip", "cornflower"]


def _style(style):
    return dict(STYLES[style]) if isinstance(style, str) else dict(style)


def _montee(g, x, z, a, b, l_int):
    """Escalier tournant si la pièce est assez grande, sinon échelle contre le mur nord."""
    if l_int >= 7:
        g.colimacon(x - 1, z + 1, a, b, "spruce", "stripped_spruce_log", repart=True)
    else:
        for y in range(a + 1, b + 1):
            g.put("ladder", x, y, z, facing="south")
        g.vide({(x, z)}, b + 1, b + 2)


def _lit(g, c, x, y, z):
    if all(g.get(x, y, q) is not None and g.get(x, y, q).name == "air" for q in (z, z + 1)):
        g.lit(c, x, y, z + 1)


def _meubles(g, x0, z0, x1, z1, y, rng, etage, dernier):
    """Pièce [x0..x1]×[z0..z1] (intérieur), sol à y-1."""
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    banc = stairs(g.st["banc"])
    libre = lambda x, z: g.get(x, y, z) is not None and g.get(x, y, z).name == "air"
    if etage == 0:
        tx = x0 + 1
        g.put("dark_oak_slab", tx, y, cz, type="top"); g.put("dark_oak_slab", tx, y, cz + 1, type="top")
        g.put("candle", tx, y + 1, cz, candles="2", lit="true")
        g.put(banc, tx, y, cz - 1, facing="north"); g.put(banc, tx, y, cz + 2, facing="south") if cz + 2 < z1 else None
        for i, k in enumerate(rng.sample(["barrel", "crafting_table", "loom", "composter", "smoker", "bookshelf"], 3)):
            if libre(x0 + 1 + i, z0) and x0 + 1 + i < x1 - 2:
                g.put(k, x0 + 1 + i, y, z0, **({"facing": "south"} if k in ("smoker", "loom", "barrel") else {}))
        if libre(x1, z1):
            g.put("potted_" + rng.choice(FLEURS), x1, y, z1)
    if dernier:
        c = rng.choice(COL)
        zb = z0 if etage else max(z0 + 1, z1 - 2)
        _lit(g, c, x0, y, zb); _lit(g, rng.choice(COL), x0 + 2, y, zb) if etage else None
        if etage:
            if libre(x0 + 1, zb):
                g.put("chest", x0 + 1, y, zb, facing="south")
            g.fill(c + "_carpet", x0 + 1, y, cz, min(x0 + 3, x1 - 1), y, cz + 1) if libre(x0 + 3, cz) else None
            if libre(x0, z1):
                g.fill("bookshelf", x0, y, z1, x0, y + 1, z1)
    g.hang(cx, y + 2, cz + 1, 0)


def maison(style, w=9, l=9, et=2, rng=None, boutique=False):
    """Maison d'emprise w×l : colombages et toit pentu, ou cubes blanchis à terrasse selon le style."""
    rng = rng or random.Random(0)
    st = _style(style)
    return (_cubes if st.get("maisons") == "plat" else _colombages)(st, w, l, et, rng, boutique)


def emprise(style, w, l, graine):
    """Taille au sol de maison(..., Random(graine)), sans la construire (mêmes premiers tirages)."""
    rng = random.Random(graine)
    if _style(style).get("maisons") == "plat":
        wa = rng.choice([4, 5]) if w >= 7 else 0
    else:
        wa = 4 if w >= 9 and rng.random() < .45 else 0
    return w + wa + 4, l + 4


def _colombages(st, w, l, et, rng, boutique):
    aile = w >= 9 and rng.random() < .45
    wa = 4 if aile else 0
    raide = 2 if rng.random() < .35 else 1
    X, Z, Y = w + wa + 4, l + 4, et * 4 + (w // 2 + 3) * raide + 8
    g = Bat((X, Y, Z), st, clear=False)
    x0, z0 = 2, 2
    x1, z1 = x0 + w - 1, z0 + l - 1
    E0 = rect(x0, z0, x1, z1)
    A = rect(x1, z0, x1 + wa, z0 + max(5, l // 2)) if aile else set()
    encorb = et > 1 and rng.random() < .6
    bois = st["cadre"].endswith(("log", "wood"))
    cx = x0 + rng.choice([w // 2, 2, w - 3])
    for f in range(et):
        E = E0 | (A if f == 0 or et > 2 else set())
        if f and encorb:
            E = E | {(x, z + 1) for x, z in E0}
        yb = 4 * f
        g.vide(ronge(E), yb + 1, yb + 3)
        g.pose("sol" if f else "base", E, yb); g.pose("sol", ronge(E), yb)
        if f and bois:
            g.pose("cadre", {p for p in bord(E) if (p[0], p[1] + 1) not in E or (p[0], p[1] - 1) not in E}, yb, axis="x")
            g.pose("cadre", {p for p in bord(E) if (p[0] + 1, p[1]) not in E or (p[0] - 1, p[1]) not in E}, yb, axis="z")
        g.murs(E, yb + 1, yb + 3, "base" if f == 0 and et > 1 and rng.random() < .6 else "mur")
        g.pose("base", bord(E), yb + 1) if f == 0 else None
        for x, z in bord(E):
            coin = sum((x + a, z + b) not in E for a, b in V4) > 1
            u = (x - x0) if ((x, z + 1) not in E or (x, z - 1) not in E) else (z - z0)
            if coin or u % 4 == 0:
                g.fill("cadre", x, yb + 1, z, x, yb + 3, z)
            elif u % 4 == 2 and not (f == 0 and abs(x - cx) < 2 and z == z1):
                g.fill("vitre", x, yb + 2, z, x, yb + 3 if f and rng.random() < .3 else yb + 2, z)
        zf = max(z for _, z in E)
        for x in range(x0 + 1, x1):  # volets et jardinières de la façade
            v = g.get(x, yb + 2, zf)
            if v is not None and "glass" in v.name:
                for d in (-1, 1):
                    g.put(st.get("volet", "spruce_trapdoor"), x + d, yb + 2, zf + 1, facing="south", open="true")
    g.pose("plafond", ronge(E0), 4 * et)
    # communication avec l'aile, porte
    if aile:
        g.vide(rect(x1, z0 + 2, x1, z0 + 3), 1, 2)
        if et > 2:
            for f in range(1, et):
                g.vide(rect(x1, z0 + 2, x1, z0 + 2), 4 * f + 1, 4 * f + 2)
        g.put("barrel", x1 + wa - 1, 1, z0 + 1, facing="up"); g.put("hay_block", x1 + wa - 1, 1, z0 + 2)
    E = E0 | ({(x, z + 1) for x, z in E0} if et > 1 and encorb else set())
    if not (cx, z1) in E0:
        cx = x0 + w // 2
    for f in range(et):
        ri = z1 - z0 - 1
        if f + 1 < et:
            _montee(g, x1 - 1, z0 + 1, 4 * f, 4 * f + 4, min(ri, w - 2))
    for f in range(et):
        _meubles(g, x0 + 1, z0 + 1, x1 - 1, z1 - 1, 4 * f + 1, rng, f, f == et - 1)
    # toit : pignon sur rue ou toit parallèle à la rue
    H = 4 * et
    g.murs(E, H, H, "mur") if not bois else None
    if bois:
        g.pose("cadre", bord(E), H, axis="x")
    zz1 = max(z for _, z in E)
    sur_rue = (w <= l) if rng.random() < .7 else (w > l)
    R = rect(x0, z0 - 20, x1, zz1 + 20) if sur_rue else rect(x0 - 20, z0, x1 + 20, zz1)
    if A and (et == 1 or et > 2):
        ya = H + 1
    else:
        ya = 5
    if A:
        za1 = max(z for _, z in A)
        cl = dilate(A) - rect(0, 0, x1, Z)
        g.toit(dilate(rect(x1 - 12, z0, x1 + 30, za1)), ya, 1, clip=cl, murs=A | rect(x1 - 3, z0, x1, za1))
        g.pose("plafond", ronge(A), ya - 1)
    g.toit(dilate(R), H + 1, raide, clip=dilate(E), murs=E)
    # cheminée depuis l'âtre
    hx, hz = x0 + 1, z0 + 1 + (l > 7)
    ht = H + 3 + min(w, l) // 2 * raide
    if not sur_rue or w > 6:
        g.fill("base", x0, 1, hz, x0, min(ht, Y - 2), hz)
        g.put("campfire", x0, min(ht, Y - 2) + 1, hz, signal_fire="false")
        g.put("furnace", x0, 1, hz, facing="east", lit="true")
    g.vide({(cx, z1)}, 1, 2); g.vide({(cx, z1 - 1)}, 1, 2); g.put("mur", cx, 3, z1)
    g.door(cx, 1, z1)
    if boutique:  # auvent rayé et étal
        a, b = rng.sample(COL, 2)
        for x in range(x0, x1 + 1):
            g.put((a if x % 2 else b) + "_wool", x, 3, z1 + 1) if not encorb else None
            if abs(x - cx) > 1 and (x - x0) % 2 == 0:
                g.put(rng.choice(["barrel", "composter", "pumpkin", "melon", "hay_block"]), x, 1, z1 + 1)
    else:
        for x in (cx - 1, cx + 1):
            if rng.random() < .5:
                g.put("potted_" + rng.choice(FLEURS), x, 1, z1 + 1)
    g.put("lumiere", cx + (1 if cx < x1 else -1), 3, z1 + 1, hanging="true") if encorb else None
    return g.v


def _cubes(st, w, l, et, rng, boutique):
    """Cubes accolés de hauteurs inégales, terrasses à parapet (Cyclades, ksar marocain)."""
    maroc = st["mur"] not in ("white_concrete",)
    wa = rng.choice([4, 5]) if w >= 7 else 0
    X, Z, Y = w + wa + 4, l + 4, et * 4 + 12
    g = Bat((X, Y, Z), st, clear=False)
    x0, z0 = 2, 2
    x1, z1 = x0 + w - 1, z0 + l - 1
    E = rect(x0, z0, x1, z1)
    A = rect(x1, z0 + rng.choice([0, 1]), x1 + wa, z1 - rng.choice([0, 1, 2])) if wa else set()
    cx = x0 + rng.choice([w // 2, 2])
    ha = max(1, et - 1)
    for C, n in ((A, ha), (E, et)):
        if not C:
            continue
        for f in range(n):
            g.pose("sol", C, 4 * f); g.vide(ronge(C), 4 * f + 1, 4 * f + 3); g.murs(C, 4 * f + 1, 4 * f + 3)
        g.pose("base", bord(C), 0, 1 if maroc else 0)
        H = 4 * n
        g.pose("plafond", ronge(C), H); g.murs(C, H, H + 1)
        for i, (x, z) in enumerate(sorted(bord(C))):
            coin = sum((x + a, z + b) not in C for a, b in V4) > 1
            if maroc and (coin or (x + z) % 3 == 0):
                g.put("mur", x, H + 2, z)
                if coin:
                    g.put(slab("mud_brick"), x, H + 3, z)
        for x, z in bord(C):
            for a, b in V4:
                if (x + a, z + b) in E | A or (x + b, z + a) not in bord(C) or (x - b, z - a) not in bord(C):
                    continue
                u = x if b else z
                for f in range(n):
                    if u % 3 == 0 and not (f == 0 and b == 1 and abs(x - cx) < 2):
                        g.put("vitre", x, 4 * f + 2, z)
                        if b == 1 and not maroc:
                            for d in (-1, 1):
                                g.put(st["volet"], x + d, 4 * f + 2, z + 1, facing="south", open="true")
                        if maroc and b == 1:
                            g.put("accent", x, 4 * f + 3, z)
                if maroc and u % 2 == 0:  # poutres saillantes
                    g.put("stripped_dark_oak_log", x + a, H - 1, z + b, axis="z" if b else "x") if g.get(x + a, H - 1, z + b) is None else None
    if A:
        for f in range(ha):
            g.vide(rect(x1, z0 + 3, x1, z0 + 3), 4 * f + 1, 4 * f + 2)
        g.put("barrel", x1 + 2, 1, min(z for _, z in A) + 1, facing="up")
        if ha < et:  # terrasse de l'aile, de plain-pied avec l'étage
            g.vide({(x1, z0 + 3)}, 4 * ha + 1, 4 * ha + 2); g.door(x1, 4 * ha + 1, z0 + 3, "east")
            tx, tz = x1 + wa - 1, z0 + 3
            g.put("potted_" + rng.choice(FLEURS), tx, 4 * ha + 1, tz)
    for f in range(et):  # l'échelle monte jusqu'à la terrasse du toit
        for y in range(4 * f + 1, 4 * f + 5):
            g.put("ladder", x1 - 1, y, z0 + 1, facing="south")
    g.vide({(x1 - 1, z0 + 1)}, 4 * et + 1, 4 * et + 2)
    for f in range(et):
        _meubles(g, x0 + 1, z0 + 1, x1 - 1, z1 - 1, 4 * f + 1, rng, f, f == et - 1)
    H = 4 * et
    r = rng.random()
    if r < .3 and not maroc:  # coupole
        for i, q in enumerate((2.3, 2, 1)):
            g.pose("dome", disque(x0 + w // 2 - 1, z1 - 3, q), H + 1 + i)
    elif r < .7:  # tonnelle
        for x in (x0 + 1, x1 - 2):
            for z in (z1 - 1, z1 - 4):
                g.fill("oak_fence", x, H + 1, z, x, H + 2, z)
        for x in range(x0 + 1, x1 - 1):
            for z in range(z1 - 4, z1):
                g.put(COL[(x + z) % 2 * 3 if maroc else 3] + "_carpet" if maroc else "oak_leaves", x, H + 3, z, **({} if maroc else {"persistent": "true"}))
    g.vide({(cx, z1), (cx, z1 - 1)}, 1, 2); g.door(cx, 1, z1)
    if maroc:
        g.fill("accent", cx - 1, 1, z1, cx - 1, 3, z1); g.fill("accent", cx + 1, 1, z1, cx + 1, 3, z1); g.put("accent", cx, 3, z1)
    if boutique:
        for x in range(x0, x1 + 1):
            g.put(COL[(x % 2) * 7 if maroc else 3 - 2 * (x % 2)] + "_wool", x, 3, z1 + 1)
            if abs(x - cx) > 1 and (x - x0) % 2 == 0:
                g.put(rng.choice(["barrel", "composter", "melon", "decorated_pot"]), x, 1, z1 + 1)
    elif rng.random() < .6:
        g.put("potted_" + rng.choice(FLEURS), cx + 1, 1, z1 + 1)
    return g.v


QUETES = [("Rang F", "Cueillir des", "herbes au bois", "5 pièces"), ("Rang F", "Retrouver le", "chat du meunier", "3 pièces"),
          ("Rang E", "Chasser les", "loups du pont", "15 pièces"), ("Rang E", "Escorter un", "marchand", "20 pièces"),
          ("Rang D", "Nettoyer la", "vieille mine", "60 pièces"), ("Rang C", "Bandits sur", "la route nord", "120 pièces"),
          ("Rang B", "Fantôme du", "donjon", "300 pièces"), ("Rang A", "Dragon des", "cendres", "1000 pièces"),
          ("Rang F", "Livrer du pain", "au phare", "4 pièces"), ("Rang D", "Carte du", "marais perdu", "80 pièces")]


def guilde(style, rng=None, taille="moyen", cour=True):
    """Vraie guilde d'aventuriers : accueil et comptoir d'inscription, tableau des quêtes, taverne, cuisine,
    armurerie ; à l'étage bureau du maître, archives, dortoir ; cour d'entraînement derrière."""
    rng = rng or random.Random(0)
    st = _style(style)
    plat = st.get("maisons") == "plat"
    X, Z = 37, 38
    g = Bat((X, 30, Z), st)
    x0, x1, z0, z1 = 4, 32, 14, 32
    cx = 18
    C = rect(x0, z0, x1, z1)
    porche = rect(cx - 4, z1, cx + 4, z1 + 3)
    g.pose("grass_block", rect(0, 0, X - 1, Z - 1), 0); g.pose("chemin", dilate(C) | rect(cx - 2, z1, cx + 2, Z - 1), 0)
    g.pose("base", C, 0); g.pose("sol", ronge(C), 0)
    H1, H2 = 6, 11
    g.vide(ronge(C), 1, H2); g.murs(C, 1, H1, "base"); g.murs(C, H1 + 1, H2)
    g.pose("sol", ronge(C), H1); g.pose("plafond", ronge(C), H2)
    for x, z in bord(C):
        u = x - x0 if z in (z0, z1) else z - z0
        coin = x in (x0, x1) and z in (z0, z1)
        if coin or u % 4 == 0:
            g.fill("cadre", x, 1, z, x, H2, z)
        elif u % 4 == 2:
            g.fill("vitre", x, 2, z, x, 4, z); g.fill("vitre", x, H1 + 2, z, x, H1 + 3, z)
    g.pose("cadre", bord(C), H1, axis="x")
    if plat:
        g.murs(C, H2 + 1, H2 + 2)
        for x, z in bord(C):
            if (x + z) % 3 == 0:
                g.put("mur", x, H2 + 3, z)
    else:
        g.toit(dilate(rect(x0 - 20, z0, x1 + 20, z1)), H2 + 1, 1, clip=dilate(C), murs=C)
        g.toit(dilate(rect(cx - 5, z1 - 9, cx + 5, z1 + 20)), H2 + 1, 1, clip=rect(cx - 6, z1 - 9, cx + 6, z1 + 1), murs=rect(cx - 5, z1 - 9, cx + 5, z1))
        g.fill("vitre", cx - 1, H2 + 2, z1, cx + 1, H2 + 3, z1)
    # porche, double porte, enseigne et bannières
    for s in (-1, 1):
        g.fill("cadre", cx + 4 * s, 1, z1 + 3, cx + 4 * s, 4, z1 + 3)
        g.put("red_wall_banner", cx + 3 * s, H1 + 4, z1 + 1, facing="south"); g.put("blue_wall_banner", cx + 5 * s, H1 + 4, z1 + 1, facing="south")
        g.put("lumiere", cx + 3 * s, 4, z1 + 2, hanging="true")
    g.pose(slab(st["toit"]), rect(cx - 5, z1 + 1, cx + 5, z1 + 4), 5)
    g.fill("accent", cx - 2, 1, z1, cx + 2, 4, z1); g.vide(rect(cx - 1, z1, cx + 1, z1), 1, 3)
    g.door(cx - 1, 1, z1); g.put("porte", cx, 1, z1, facing="south", half="lower"); g.put("porte", cx, 2, z1, facing="south", half="upper")
    g.door(cx + 1, 1, z1)
    g.fill("accent", cx - 1, 3, z1, cx + 1, 3, z1)
    # comptoir d'inscription face à l'entrée
    zc = z0 + 6
    g.fill("tapis", cx, 1, zc + 1, cx, 1, z1 - 1)
    for x in range(cx - 4, cx + 5):
        g.put("spruce_stairs", x, 1, zc, facing="north", half="top")
        g.put("dark_oak_trapdoor", x, 2, zc, half="bottom") if x % 3 == 0 else None
    g.vide({(cx + 5, zc)}, 1, 2)
    g.put("lectern", cx - 2, 1, zc - 1, facing="south"); g.put("lectern", cx + 2, 1, zc - 1, facing="south")
    g.put("bell", cx + 1, 2, zc); g.put("candle", cx - 1, 2, zc, candles="3", lit="true")
    for x in range(cx - 4, cx + 5):  # casiers derrière le comptoir
        g.put(("chiseled_bookshelf", "barrel", "bookshelf")[x % 3], x, 1, zc - 3, **({"facing": "south"} if x % 3 != 2 else {}))
        g.put(("bookshelf", "chiseled_bookshelf", "barrel")[x % 3], x, 2, zc - 3, **({"facing": "south"} if x % 3 != 0 else {}))
    # tableau des quêtes : panneaux par rang
    bx = cx - 6
    g.fill("spruce_planks", bx, 1, zc + 1, bx, 4, zc + 5); g.fill("stripped_spruce_log", bx, 1, zc + 1, bx, 4, zc + 1); g.fill("stripped_spruce_log", bx, 1, zc + 5, bx, 4, zc + 5)
    quetes = rng.sample(QUETES, 6)
    for z in range(zc + 2, zc + 5):
        for y in (2, 3):
            g.put("oak_wall_sign", bx + 1, y, z, facing="east")
            g.v.entites[bx + 1, y, z] = entites.panneau(*quetes.pop())
    # taverne (est) : tables, bar, cuisine
    banc = stairs(st["banc"])
    for x in (24, 28):
        for z in (22, 26, 30):
            g.put("dark_oak_slab", x, 1, z, type="top"); g.put("dark_oak_slab", x + 1, 1, z, type="top")
            g.put("candle", x, 2, z, candles="2", lit="true")
            for d in (0, 1):
                g.put(banc, x + d, 1, z - 1, facing="north"); g.put(banc, x + d, 1, z + 1, facing="south") if z + 1 < z1 else None
    for z in range(z0 + 1, z0 + 5):
        g.put("barrel", x1 - 1, 1, z, facing="west"); g.put("barrel", x1 - 1, 2, z, facing="west")
    for x in range(24, x1 - 2):
        g.put("spruce_stairs", x, 1, z0 + 5, facing="north", half="top")
    for i, k in enumerate(("smoker", "furnace", "smoker")):
        g.put(k, 25 + i, 1, z0 + 1, facing="south", lit="true")
    g.put("brewing_stand", 24, 2, z0 + 5); g.put("water_cauldron", 28, 1, z0 + 1, level="3")
    # armurerie (ouest)
    for z in range(z0 + 2, z0 + 9, 3):
        g.put("chest", x0 + 1, 1, z, facing="east"); g.put("smithing_table", x0 + 1, 1, z + 1)
    g.put("anvil", x0 + 4, 1, z0 + 3); g.put("grindstone", x0 + 4, 1, z0 + 5, face="floor"); g.put("blast_furnace", x0 + 5, 1, z0 + 1, facing="south", lit="true")
    for z in range(z1 - 7, z1 - 1, 2):
        g.put("target", x0 + 1, 2, z); g.put("hay_block", x0 + 1, 1, z)
    g.colimacon(x0 + 3, z1 - 3, 0, H1, "spruce", "stripped_spruce_log")
    # étage : cloisons, dortoir, bureau du maître, archives, balustrade sur couloir
    y = H1 + 1
    zm = z0 + 9
    g.fill("mur", x0 + 1, y, zm, x1 - 1, y + 3, zm)
    for x in (13, 23):
        g.fill("mur", x, y, z0 + 1, x, y + 3, zm)
    for x in (8, 18, 27):
        g.vide({(x, zm)}, y, y + 1); g.door(x, y, zm)
    for i, x in enumerate(range(x0 + 1, 13, 2)):   # dortoir
        _lit(g, COL[i % 8], x, y, z0 + 1)
        g.put("chest", x, y, z0 + 4, facing="north") if i % 2 == 0 else None
    g.fill("dark_oak_slab", 16, y, z0 + 4, 20, y, z0 + 4, type="top")  # bureau du maître de guilde
    g.put(banc, 18, y, z0 + 3, facing="north"); g.put("lantern", 16, y + 1, z0 + 4); g.put("cartography_table", 21, y, z0 + 1)
    g.fill("bookshelf", 14, y, z0 + 1, 15, y + 2, z0 + 1); g.fill("tapis", 16, y, z0 + 6, 20, y, z0 + 7); g.put("gold_block", 14, y, z0 + 6)
    g.put("red_wall_banner", 18, y + 2, z0 + 1, facing="south")
    for x in range(25, x1 - 1, 2):                 # archives
        g.fill("bookshelf", x, y, z0 + 2, x, y + 2, z0 + 5)
    g.put("lectern", x1 - 1, y, zm - 1, facing="west"); g.put("enchanting_table", 24, y, zm - 2)
    for x in range(10, x1 - 1, 6):                 # salon de l'étage
        g.put(banc, x, y, zm + 3, facing="north"); g.put("dark_oak_slab", x, y, zm + 4, type="top"); g.put(banc, x, y, zm + 5, facing="south")
    for x in (10, 18, 27):
        g.hang(x, H1 - 1, z0 + 11, 1); g.hang(x, H2 - 1, z0 + 5, 1); g.hang(x, H2 - 1, z0 + 14, 1)
        g.hang(x, H1 - 1, z0 + 4, 1)
    if not cour:
        return g.v
    # cour d'entraînement
    g.vide({(12, z0)}, 1, 3); g.door(12, 1, z0); g.put("mur", 12, 3, z0)
    K = rect(4, 2, 32, z0 - 1)
    g.pose("coarse_dirt", ronge(K, 2), 0)
    g.pose("spruce_fence", {p for p in bord(K) if p[1] < z0 - 1}, 1)
    for x in (9, 14, 19):
        g.put("spruce_fence", x, 1, 5); g.put("hay_block", x, 2, 5); g.put("carved_pumpkin", x, 3, 5, facing="south")
    for x in (24, 27, 30):
        g.put("hay_block", x, 1, 3); g.put("target", x, 2, 3)
    return g.v


def temple_grec(style, rng=None, taille="grand"):
    """Temple dorique périptère : crépis à trois degrés, péristyle, frontons, cella avec statue."""
    st = _style(style)
    n = {"mini": -1, "petit": 0, "moyen": 1, "grand": 2, "immense": 3}.get(taille, 2)
    W, L, H = 17 + 4 * n, 29 + 8 * n, 9 + n
    g = Bat((W + 10, H + W // 2 + 12, L + 12), st)
    x0, z0 = 5, 5
    x1, z1 = x0 + W - 1, z0 + L - 1
    T = rect(x0, z0, x1, z1)
    g.pose("chemin", rect(0, 0, W + 9, L + 11), 0)
    q = "smooth_quartz"
    for i in range(3):
        E = dilate(T, 2 - i)
        g.pose(q, E, 1 + i)
        if i < 3:
            for x, z in dilate(E) - E:
                b = V4[[(x + a, z + c) in E for a, c in V4].index(True)] if any((x + a, z + c) in E for a, c in V4) else None
                if b:
                    g.put("quartz_stairs", x, 1 + i, z, facing={(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[b])
    y = 4
    P = bord(T)
    for x, z in P:
        if ((x - x0) % 3 == 0 and z in (z0, z1)) or ((z - z0) % 4 == 0 and x in (x0, x1)) or (x in (x0, x1) and z in (z0, z1)):
            g.fill("quartz_pillar", x, y, z, x, y + H - 2, z)
            g.put("chiseled_quartz_block", x, y + H - 2, z)
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    g.pose(q, T, y + H - 1); g.pose("light_blue_terracotta", bord(T), y + H)       # architrave et frise
    for x, z in bord(T):
        if (x + z) % 2 == 0:
            g.put("quartz_block", x, y + H, z)
    g.pose("quartz_slab", dilate(T), y + H + 1)
    g.toit(dilate(rect(x0, z0 - 40, x1, z1 + 40)), y + H + 1, .5, clip=dilate(T), pignon=q, murs=T, creux=False, fam="cut_copper")
    for z in (z0, z1):  # frontons
        for i in range(W // 4):
            g.fill("light_blue_terracotta" if i < W // 4 - 1 else "gold_block", x0 + 3 + 2 * i, y + H + 2 + i, z, x1 - 3 - 2 * i, y + H + 2 + i, z) if x0 + 3 + 2 * i <= x1 - 3 - 2 * i else None
    C = ronge(T, 3)
    g.murs(C, y, y + H - 2, q); g.vide(ronge(C), y, y + H - 2)
    zc1 = max(z for _, z in C); zc0 = min(z for _, z in C)
    g.vide(rect(cx - 1, zc1, cx + 1, zc1), y, y + 4); g.fill("gold_block", cx - 2, y + 5, zc1, cx + 2, y + 5, zc1)
    for x, z in ronge(C):
        g.put("sol2" if (x + z) % 2 else "smooth_quartz", x, y - 1, z)
    zs = zc0 + 3   # statue chryséléphantine
    g.pose("quartz_block", rect(cx - 1, zs - 1, cx + 1, zs + 1), y); g.fill("gold_block", cx, y + 1, zs, cx, y + 3, zs)
    g.put("quartz_stairs", cx - 1, y + 3, zs, facing="east"); g.put("quartz_stairs", cx + 1, y + 3, zs, facing="west"); g.put("quartz_block", cx, y + 4, zs)
    g.pose("water", rect(cx - 1, zs + 3, cx + 1, zs + 5), y - 1)
    for z in range(zs + 2, zc1 - 1, 4):
        for s in (-1, 1):
            g.fill("quartz_pillar", cx + 3 * s, y, z, cx + 3 * s, y + H - 2, z); g.put("lantern", cx + 2 * s, y, z)
    return g.v


def mosquee(style, rng=None, taille="grand"):
    """Mosquée du Maghreb : salle de prière à arcs, cour à ablutions, toits verts, minaret carré à lanternon."""
    st = _style(style)
    n = {"mini": -1, "petit": 0, "moyen": 1, "grand": 2, "immense": 3}.get(taille, 2)
    W, L = 25 + 6 * n, 33 + 6 * n
    H = 8
    hm = 26 + 5 * n
    X, Z = W + 12, L + 8
    g = Bat((X, hm + 22, Z), st)
    x0, z0 = 8, 3
    x1, z1 = x0 + W - 1, z0 + L - 1
    cx = (x0 + x1) // 2
    zs = z0 + int(L * .55)
    g.pose("chemin", rect(0, 0, X - 1, Z - 1), 0)
    E = rect(x0, z0, x1, z1); S = rect(x0, z0, x1, zs)
    for x, z in E:
        g.put("smooth_quartz" if (x + z) % 2 else "cyan_terracotta", x, 0, z)
    g.murs(E, 1, H); g.pose("base", bord(E), 1)
    for x, z in bord(E):
        g.put("mur", x, H + 1, z) if (x + z) % 2 else None
    # salle hypostyle : piliers et arcs outrepassés, toits de tuiles vertes
    g.fill("mur", x0, 1, zs, x1, H, zs)
    for x in range(x0 + 4, x1 - 1, 4):
        for z in range(z0 + 4, zs, 4):
            g.fill("smooth_quartz", x, 1, z, x, 4, z)
        g.fill("smooth_quartz", x, 6, z0 + 1, x, H, zs - 1)
        for z in range(z0 + 1, zs):
            u = (z - z0) % 4
            if u in (1, 3):
                g.put("quartz_stairs", x, 5, z, facing="north" if u == 1 else "south", half="top") if z0 + 4 <= z < zs - 1 or u == 3 else None
            elif u == 0:
                g.put("smooth_quartz", x, 5, z)
    g.pose("red_carpet", {p for p in ronge(S) if g.get(p[0], 1, p[1]).name == "air" and p[1] < zs - 1}, 1)
    g.pose("plafond", S, H + 1)
    for x in range(x0, x1, 8):
        g.toit(dilate(rect(x, z0 - 20, min(x + 8, x1), zs + 20)), H + 2, 1, clip=rect(x, z0, min(x + 8, x1), zs), pignon="mur", fam="dark_prismarine", plein="dark_prismarine")
    for x in range(x0 + 2, x1, 4):
        if abs(x - cx) > 1:
            g.baie("x", zs, x, 1, 5, "air", 3, "mud_brick")
        for z in range(z0 + 6, zs - 2, 8):
            g.hang(x, H, z, 3)
    g.baie("x", zs, cx, 1, 6, "air", 3, "mud_brick")
    # mihrab et minbar
    g.fill("cyan_glazed_terracotta", cx - 2, 1, z0, cx + 2, 6, z0); g.fill("gold_block", cx - 1, 1, z0, cx + 1, 5, z0); g.fill("dark_prismarine", cx, 1, z0, cx, 4, z0)
    for i in range(3):
        g.fill("dark_oak_planks", cx + 3, 1, z0 + 1 + i, cx + 3, 3 - i, z0 + 1 + i); g.put("dark_oak_stairs", cx + 3, 3 - i, z0 + 1 + i, facing="north")
    # cour à portiques et fontaine octogonale
    K = rect(x0 + 1, zs + 1, x1 - 1, z1 - 1)
    G = K - ronge(K, 3)
    g.pose("plafond", G, H - 2)
    g.pose(slab("dark_prismarine"), G, H - 1)
    for x, z in bord(ronge(K, 3)):
        g.put("mur", x, H - 2, z); g.put(slab("dark_prismarine"), x, H - 1, z)
        if (x - x0) % 4 == 0 and (z in (zs + 4, z1 - 4)) or (z - zs) % 4 == 0 and x in (x0 + 4, x1 - 4):
            g.fill("smooth_quartz", x, 1, z, x, H - 3, z)
    zf = (zs + z1) // 2
    g.pose("cyan_glazed_terracotta", bord(octo(cx, zf, 2)), 1); g.pose("water", ronge(octo(cx, zf, 2)), 1); g.fill("smooth_quartz", cx, 1, zf, cx, 2, zf); g.put("water", cx, 3, zf)
    # portail
    g.fill("cyan_terracotta", cx - 3, 1, z1, cx + 3, H + 2, z1); g.fill("dark_prismarine", cx - 4, H + 3, z1, cx + 4, H + 3, z1 + 1)
    g.fill("gold_block", cx - 2, 7, z1, cx + 2, 7, z1); g.baie("x", z1, cx, 1, 6, "air", 5, "mud_brick")
    # minaret (Koutoubia) : fût carré, arcs aveugles, merlons, lanternon à boules dorées ; escalier praticable
    r = 4
    mx, mz = x0 - 1, z1 - 5
    M = rect(mx - r, mz - r, mx + r, mz + r)
    g.vide(ronge(M), 1, hm); g.murs(M, 1, hm); g.pose("base", M, 0)
    for a, b in V4:
        axe, c, m = ("x", mz + r * b, mx) if b else ("z", mx + r * a, mz)
        for i, y in enumerate(range(6, hm - 9, 9)):
            for d in (-2, 2) if i % 2 else (0,):
                g.baie(axe, c, m + d, y, y + 5, "vitre2" if d == 0 else "cyan_terracotta", 3, "mud_brick")
    g.pose("cyan_glazed_terracotta", bord(M), hm - 1); g.pose("cyan_terracotta", bord(M), hm - 2)
    niv = [0, hm // 3, 2 * hm // 3, hm]
    for u in niv[1:]:
        g.pose("sol", ronge(M), u)
    for a, b in zip(niv, niv[1:]):
        g.colimacon(mx, mz, a, b, "mud_brick")
    for x, z in bord(M):
        g.put("mur", x, hm + 1, z)
        g.put("mur", x, hm + 2, z) if (x + z) % 2 == 0 else None
    Q = rect(mx - 2, mz - 2, mx + 2, mz + 2)
    g.murs(Q, hm + 5, hm + 9); g.pose("mur", {(mx + a, mz + b) for a in (-2, 2) for b in (-2, 2)}, hm + 1, hm + 4); g.pose("cyan_terracotta", bord(Q), hm + 8); g.pose("mur", Q, hm + 10)
    for i, q2 in enumerate((2.2, 2, 1)):
        g.pose("dark_prismarine", disque(mx, mz, q2), hm + 11 + i)
    for i in range(3):
        g.put("gold_block", mx, hm + 14 + i, mz)
    g.put("lightning_rod", mx, hm + 17, mz)
    for z in (mz,):  # porte du minaret sur la cour
        for x in range(mx + 2, mx + r + 2):
            g.vide({(x, z)}, 1, 2)
    return g.v


def temple_japonais(style, rng=None, taille="grand", or_=False):
    """Hondō sur pilotis, galerie, shōji, toits irimoya débordants, torii. or_ : pavillon doré à trois niveaux sur l'étang."""
    st = _style(style)
    n = {"mini": -1, "petit": 0, "moyen": 1, "grand": 2, "immense": 3}.get(taille, 1)
    W, L = (15, 13) if or_ else (17 + 4 * n, 13 + 2 * n)
    niveaux = 3 if or_ else 1 + (n >= 2)
    X, Z = W + 16, L + 28
    g = Bat((X, 9 + 7 * niveaux + W // 2 + 8, Z), st)
    x0, z0 = 8, 8
    T = rect(x0, z0, x0 + W - 1, z0 + L - 1)
    cx, zf = x0 + W // 2, z0 + L - 1
    g.pose("grass_block", rect(0, 0, X - 1, Z - 1), 0)
    if or_:
        g.pose("water", rect(1, 1, X - 2, zf + 7), 0)
        g.pose("stone_bricks", dilate(T, 2), 0)
    g.pose("gravel", rect(cx - 2, zf + 2, cx + 2, Z - 1), 0)
    G = dilate(T, 2)
    g.pose("dark_oak_planks", G, 1, 1); g.pose("sol", T, 1)      # plateforme et engawa
    for x in range(cx - 1, cx + 2):
        g.put("dark_oak_stairs", x, 1, zf + 3, facing="north")
    y, E = 2, T
    for f in range(niveaux):
        g.vide(ronge(E), y, y + 4)
        g.murs(E, y, y + 4, "gold_block" if or_ and f else "mur")
        xs = [x for x, _ in E]; zs = [z for _, z in E]
        a0, a1, b0, b1 = min(xs), max(xs), min(zs), max(zs)
        for x, z in bord(E):
            u = x - a0 if z in (b0, b1) else z - b0
            if u % 4 == 0 or (x in (a0, a1) and z in (b0, b1)):
                g.fill("cadre" if not (or_ and f) else "stripped_spruce_log", x, y, z, x, y + 4, z)
            elif u % 4 == 2:
                g.fill("vitre", x, y + 1, z, x, y + 2, z)
        g.pose("cadre", {p for p in bord(E) if p[1] in (b0, b1)}, y + 4, axis="x")
        g.pose("cadre", {p for p in bord(E) if p[0] in (a0, a1)}, y + 4, axis="z")
        if f == 0:
            g.vide(rect(cx - 1, b1, cx + 1, b1), y, y + 2)
            for a in (a0 - 1, a1 + 1):
                g.fill("colonne", a, y, b1 + 1, a, y + 3, b1 + 1)
        else:
            for x, z in bord(dilate(E, 2)):
                g.put("dark_oak_fence", x, y, z)
            g.vide(rect(cx, b1, cx, b1), y, y + 1); g.door(cx, y, b1)
        if f < niveaux - 1:                         # auvent tout autour, l'étage repose dessus
            E2 = ronge(E, 1 if or_ else 3)
            g.toit(dilate(E, 3), y + 5, .5, n=4, creux=False, pignon=None)
            g.pose("sol", ronge(E, 0), y + 5); g.pose("dark_oak_planks", dilate(E2, 2) - E2, y + 6); g.pose("sol", E2, y + 6)
            y, E = y + 7, E2
    # toit irimoya : quatre pans bas, puis deux pans à pignon
    g.toit(dilate(E, 3), y + 5, .5, n=4, creux=False, pignon=None)
    H = ronge(E, 1)
    hx = [x for x, _ in H]; hz = [z for _, z in H]
    if or_:
        top = g.toit(H, y + 7, 1, creux=False, pignon=None)
        g.put("gold_block", cx, top, (min(hz) + max(hz)) // 2); g.put("lightning_rod", cx, top + 1, (min(hz) + max(hz)) // 2)
    else:
        g.toit(rect(min(hx) - 30, min(hz), max(hx) + 30, max(hz)), y + 7, 1, clip=H, creux=False)
    # escaliers, autel et offrandes
    cz = z0 + L // 2
    for f in range(niveaux - 1):
        g.colimacon(x0 + (4 if or_ else 6), cz, 1 + 7 * f, 8 + 7 * f, "dark_oak", "stripped_dark_oak_log")
    zb = z0 + 2
    g.fill("dark_oak_planks", cx - 2, 2, zb - 1, cx + 2, 2, zb)
    g.fill("gold_block", cx, 3, zb, cx, 4, zb); g.put("gold_block", cx - 1, 3, zb); g.put("gold_block", cx + 1, 3, zb)
    for a in (-2, 2):
        g.put("lantern", cx + a, 3, zb); g.put("potted_cherry_sapling", cx + a, 3, zb - 1)
    g.put("barrel", cx, 2, zb + 2, facing="up")
    for x in range(cx - 3, cx + 5):
        for z in range(zb + 3, zf - 1):
            b = g.get(x, 2, z)
            if (x + z) % 2 == 0 and b is not None and b.name == "air":
                g.put("green_carpet", x, 2, z)
    for a in (-4, 4):
        g.hang(cx + a, 6, cz + 3)
    # torii et lanternes de l'allée
    zt = Z - 4
    for a in (-3, 3):
        g.fill("red_concrete", cx + a, 1, zt, cx + a, 6, zt); g.put("polished_blackstone", cx + a, 1, zt)
    g.fill("red_concrete", cx - 4, 5, zt, cx + 4, 5, zt); g.fill("red_concrete", cx - 5, 7, zt, cx + 5, 7, zt)
    g.fill("blackstone_slab", cx - 6, 8, zt, cx + 6, 8, zt)
    for z in (zf + 5, zf + 9):
        for a in (-4, 4):
            g.put("stone_brick_wall", cx + a, 1, z); g.put("chiseled_stone_bricks", cx + a, 2, z); g.put("lantern", cx + a, 3, z)
    if not or_:
        g.arbre(4, 1, Z - 7); g.arbre(X - 5, 1, Z - 7)
    g.v.info = {"entree": cx}
    return g.v
