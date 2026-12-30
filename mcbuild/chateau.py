"""Châteaux où l'on entre partout : trois partis très différents selon la référence.

forteresse : enceinte carrée, tours habitables, chemin de ronde, logis au fond de la cour (Ségovie…)
palais     : corps symétrique, quatre grosses tours, combles hauts à lucarnes, jardin (Chambord, Chenonceau)
perche     : grappe de bâtiments de hauteurs inégales sur un éperon rocheux, rampe d'accès (Eltz, Neuschwanstein…)
Chaque château a sa salle du trône, ses chambres, sa bibliothèque ; tout se rejoint à pied (tests).
"""
import math
import random

from .formes import Bat, V4, bord, dilate, disque, rect, ronge
from .styles import slab, stairs

PERCHES = ("eltz", "neuschwanstein", "hohenzollern", "bran", "peles", "pena")
PALAIS = ("chambord", "chenonceau")
COL = ["red", "blue", "purple", "green", "yellow", "cyan"]


def salle_du_trone(g, x0, z0, x1, z1, y, h):
    """Trône au nord, entrée au sud ; sol à y-1, plafond à y+h."""
    cx = (x0 + x1) // 2
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            g.put("sol" if (x + z) % 2 else "sol2", x, y - 1, z)
    g.fill("accent", cx - 3, y, z0, cx + 3, y, z0 + 2)
    g.fill(stairs(g.st["banc"]), cx - 1, y, z0 + 3, cx + 1, y, z0 + 3, facing="north")
    g.fill("gold_block", cx - 1, y + 1, z0, cx + 1, y + 4, z0)
    g.fill("red_wool", cx, y + 1, z0, cx, y + 3, z0); g.put("gold_block", cx, y + 5, z0)
    g.put("crimson_stairs", cx, y + 1, z0 + 1, facing="north")
    for s in (-1, 1):
        g.fill("gold_block", cx + s, y + 1, z0 + 1, cx + s, y + 1, z0 + 1)
        g.put("candle", cx + 3 * s, y + 1, z0 + 1, candles="4", lit="true")
        g.put("red_wall_banner", cx + 3 * s, y + 3, z0, facing="south")
    g.fill("tapis", cx, y, z0 + 4, cx, y, z1)
    g.fill("tapis", cx, y + 1, z0 + 2, cx, y + 1, z0 + 2)
    if x1 - x0 >= 10:
        for z in range(z0 + 5, z1 - 1, 5):
            for x in (x0 + 3, x1 - 3):
                g.fill("colonne", x, y, z, x, y + h - 1, z)
        for s, x in ((1, x0 + 1), (-1, x1 - 1)):  # tables du banquet le long des murs
            for z in range(z0 + 5, z1 - 3):
                g.put("dark_oak_slab", x, y, z, type="top")
                if z % 3 == 0:
                    g.put("candle", x, y + 1, z, candles="2", lit="true")
                g.put(stairs(g.st["banc"]), x + s, y, z, facing="east" if s > 0 else "west")
    for z in range(z0 + 6, z1, 6):
        g.hang(cx, y + h - 1, z, max(1, h - 5))


def chambres(g, E, y, rng, i=0):
    """Meuble un étage (sol à y-1) dont l'intérieur est E : lits, coffres, bibliothèque, tapis."""
    lib = lambda x, z: (x, z) in E and g.get(x, y, z) is not None and g.get(x, y, z).name == "air" \
        and g.get(x, y - 1, z) is not None and g.get(x, y - 1, z).name not in ("air",) and "stairs" not in g.get(x, y - 1, z).name
    nord = sorted((x, z) for x, z in E if (x, z - 1) not in E)
    for k, (x, z) in enumerate(nord):
        if k % 5 == 2 and all(lib(x + a, z + b) for a in (-1, 0, 1) for b in (0, 1, 2)):
            c = COL[(k // 5 + i) % 6]
            g.lit(c, x, y, z + 1); g.put("chest", x + 1, y, z, facing="south")
            g.put("lantern", x - 1, y, z); g.fill(c + "_carpet", x - 1, y, z + 2, x + 1, y, z + 2)
    sud = sorted((x, z) for x, z in E if (x, z + 1) not in E)
    for k, (x, z) in enumerate(sud):
        if k % 6 in (1, 2) and lib(x, z) and lib(x, z - 1):
            b = g.get(x, y + 1, z + 1)
            if b is not None and "glass" not in b.name:
                g.fill("bookshelf", x, y, z, x, y + 1, z)
        elif k % 6 == 4 and lib(x, z - 1) and lib(x, z - 2):
            g.put("dark_oak_slab", x, y, z - 1, type="top"); g.put(stairs(g.st["banc"]), x, y, z - 2, facing="north")


def tour(g, cx, cz, r, h, coiffe, ronde=True, etages=5, y0=0):
    """Enveloppe d'une tour : murs, fenêtres, couronnement (l'escalier vient de tour_etages)."""
    E = disque(cx, cz, r) if ronde else rect(cx - r, cz - r, cx + r, cz + r)
    g.vide(ronge(E), y0 + 1, y0 + h)
    g.murs(E, y0 + 1, y0 + h); g.pose("base", bord(E), y0, y0 + 2); g.pose("sol", ronge(E), y0)
    if not ronde:
        for a in (-r, r):
            for b in (-r, r):
                g.fill("cadre", cx + a, y0 + 1, cz + b, cx + a, y0 + h, cz + b)
    g.pose("sol", ronge(E), y0 + h)
    for a, b in V4:
        for y in range(y0 + 4, y0 + h - 1, etages):
            g.fill("vitre", cx + a * r, y - 1, cz + b * r, cx + a * r, y, cz + b * r)
    top = y0 + h
    if coiffe == "creneaux":
        R = dilate(E)
        g.pose("base", R - E, top); g.pose("sol", bord(E), top)
        for x, z in bord(R):
            g.put("base", x, top + 1, z)
            if (x + z) % 2:
                g.put("base", x, top + 2, z)
    else:
        g.murs(E, top + 1, top + 3)
        for a, b in V4:
            for q in (-1, 1):
                g.put("vitre", cx + a * r + b * q, top + 2, cz + b * r + a * q)
        if ronde:
            hh = int((r + 1.6) * (2.6 if coiffe == "fleche" else 1.4))
            g.fleche(cx, cz, r + 1.4, top + 4, hh); g.put("lightning_rod", cx, top + 4 + hh, cz)
        else:
            t = g.toit(dilate(E), top + 4, 2 if coiffe == "fleche" else 1, creux=False)
            g.put("lightning_rod", cx, t, cz)
    return top


def fenetres(g, E, y0, y1, pas=4, k="vitre", sauf=lambda x, z: False):
    B0 = bord(E)
    for x, z in B0:
        for a, b in V4:
            if (x + a, z + b) not in E and (x + b, z + a) in B0 and (x - b, z - a) in B0:
                u = x if b else z
                o = g.get(x + a, y0, z + b)
                if u % pas in (1, 2) and not sauf(x, z) and (o is None or o.name == "air"):
                    g.fill(k, x, y0, z, x, y1, z)


def lucarnes(g, x0, x1, z, y, sens, pas=6):
    for x in range(x0, x1 + 1, pas):
        g.fill("mur", x - 1, y, z, x + 1, y + 2, z); g.fill("vitre", x, y, z, x, y + 1, z)
        g.fill("toit_plein", x - 1, y + 3, z, x + 1, y + 3, z); g.put("toit_plein", x, y + 4, z)
        g.fill("toit_plein", x - 1, y, z - sens, x + 1, y + 3, z - sens * 2)


def parti(ref):
    i = (ref or {}).get("id")
    return "palais" if i in PALAIS else "perche" if i in PERCHES else "forteresse"


def dims(p, t):
    """Largeur et profondeur d'un parti, sans le construire."""
    if p == "palais":
        return (41 + 6 * t | 1) + 16, 67 + 2 * t
    return (59 + 4 * t, 61 + 4 * t) if p == "perche" else (45 + 6 * t, 51 + 6 * t)


def gen(st, taille, rng, ref):
    st = dict(st)
    pierre = {"smooth_sandstone": "sandstone", "calcite": "polished_diorite", "smooth_quartz": "quartz", "stone_bricks": "stone_brick",
              "white_terracotta": "stone_brick", "terracotta": "mud_brick", "white_concrete": "quartz"}
    st.setdefault("pierre", pierre.get(st["mur"], "stone_brick"))
    t = {"nain": -2, "mini": -1, "petit": 0, "moyen": 1, "grand": 2, "immense": 3}.get(taille, 2)
    p = (ref or {}).get("parti") or parti(ref)
    return {"palais": palais, "perche": perche, "forteresse": forteresse}[p](st, t, rng, ref or {})


def forteresse(st, t, rng, ref):
    ronde, coiffe = ref.get("tours", "rondes") == "rondes", ref.get("coiffe", "creneaux")
    C, Hw, r = 31 + 6 * t, 9, 4
    m = r + 3
    X = C + 2 * m
    g = Bat((X, 62, X + 6), st)
    a, b = m, m + C - 1
    cx = X // 2
    cour = rect(a, a, b, b)
    g.pose("base", dilate(cour), 0)
    for x, z in ronge(cour, 3):
        g.put("chemin" if (x * 7 + z * 3) % 5 else "base", x, 0, z)
    mur = cour - ronge(cour, 3)  # courtine épaisse de 3 : on marche dessus
    g.pose("mur", mur, 1, Hw); g.pose("base", mur, 1, 2); g.pose("sol", mur, Hw)
    for x, z in bord(cour):
        g.put("base", x, Hw + 1, z)
        if (x + z) % 3:
            g.put("base", x, Hw + 2, z)
    # logis au fond de la cour : salle du trône sur deux niveaux, puis chambres
    lw = min(C - 12, 21 + 2 * t) | 1
    L = rect(cx - lw // 2, a + 2, cx + lw // 2, a + 17 + t)
    lx0, lx1, lz0, lz1 = cx - lw // 2, cx + lw // 2, a + 2, a + 17 + t
    Hs, et = 9, 2
    Hl = Hs + et * 5
    g.murs(L, 1, Hl); g.vide(ronge(L), 1, Hl); g.pose("base", bord(L), 1, 2)
    for y in range(Hs, Hl + 1, 5):
        g.pose("sol", ronge(L), y); g.pose("accent", bord(L), y)
    fenetres(g, L, 3, 7, 4, "vitre2", lambda x, z: abs(x - cx) < 3)
    for i in range(et):
        fenetres(g, L, Hs + 5 * i + 2, Hs + 5 * i + 3, 4)
    g.toit(dilate(rect(lx0 - 20, lz0, lx1 + 20, lz1)), Hl + 1, 1, clip=dilate(L), murs=L)
    salle_du_trone(g, lx0 + 1, lz0 + 1, lx1 - 1, lz1 - 1, 1, Hs - 1)
    g.fill("accent", cx - 2, 1, lz1, cx + 2, 5, lz1); g.fill("air", cx - 1, 1, lz1, cx + 1, 3, lz1)
    for d in (-1, 1):
        g.door(cx + d, 1, lz1)
    # donjon accolé, relié à chaque étage du logis
    dx = lx1 + 3
    niv = [0, 9, 14, 19]
    hd = Hl + 13 + 2 * t
    dz = lz1 - 4
    tour_etages(g, dx, dz, 4, hd, coiffe, ronde, niv, [(-1, 0, y) for y in (0, 9, 14)] + [(0, 1, 0)])
    for i in range(et):
        chambres(g, ronge(L), Hs + 5 * i + 1, rng, i)
        for x in range(lx0 + 5, lx1 - 3, 7):
            g.hang(x, Hs + 5 * i + 4, (lz0 + lz1) // 2)
    # tours d'angle, ouvertes sur la cour et sur le chemin de ronde
    for px, pz in ((a + 1, a + 1), (b - 1, a + 1), (a + 1, b - 1), (b - 1, b - 1)):
        sx, sz = (1 if px < cx else -1), (1 if pz < X // 2 else -1)
        tour_etages(g, px, pz, r, Hw + 9, coiffe, ronde, [0, Hw, Hw + 5], [(sx, 0, Hw), (0, sz, Hw)])
        # porte basse en biais vers la cour
        for q in range(2, 6):
            for w in (0, 1):
                g.fill("air", px + sx * q, 1, pz + sz * (q - w), px + sx * q, 2, pz + sz * (q - w))
    # châtelet d'entrée
    for s in (-1, 1):
        tour_etages(g, cx + 6 * s, b, 3, Hw + 5, coiffe, ronde, [0, Hw], [(s, 0, Hw), (-s, 0, Hw)])
    g.fill("mur", cx - 3, 1, b - 2, cx + 3, Hw + 3, b); g.vide(rect(cx - 2, b - 3, cx + 2, b + 1), 1, 5)
    g.fill("air", cx - 3, Hw + 1, b - 2, cx + 3, Hw + 2, b); g.fill("sol", cx - 3, Hw, b - 2, cx + 3, Hw, b - 1); g.fill("base", cx - 3, Hw + 1, b, cx + 3, Hw + 1, b)
    g.fill("iron_bars", cx - 2, 5, b, cx + 2, 5, b); g.fill("accent", cx - 3, 6, b, cx + 3, 6, b)
    for s in (-1, 1):
        g.put("red_wall_banner", cx + 2 * s, 8, b + 1, facing="south"); g.put("lantern", cx + 3 * s, 1, b + 3)
    g.pose("chemin", rect(cx - 2, b - 3, cx + 2, X + 5), 0)
    g.pose("chemin", rect(cx - 1, lz1 + 1, cx + 1, b), 0)
    # cour : puits, forge, écurie
    wz = (lz1 + b) // 2
    puits(g, cx - 7, wz)
    for z in range(lz1 + 4, b - 6, 3):
        g.fill("oak_fence", a + 7, 1, z, a + 7, 3, z); g.put("hay_block", a + 4, 1, z); g.fill("oak_fence", a + 4, 1, z + 1, a + 6, 1, z + 1)
    g.fill(slab(st["toit"]), a + 3, 4, lz1 + 3, a + 8, 4, b - 6)
    fx = b - 4
    g.fill("blast_furnace", fx, 1, wz, fx, 1, wz, facing="west", lit="true"); g.put("anvil", fx - 2, 1, wz); g.put("grindstone", fx, 1, wz + 1, face="floor", facing="west")
    g.put("smithing_table", fx, 1, wz - 1); g.fill(slab(st["toit"]), fx - 3, 4, wz - 2, fx + 1, 4, wz + 2)
    for z in (wz - 2, wz + 2):
        g.fill("oak_fence", fx - 3, 1, z, fx - 3, 3, z)
    return g.v


def tour_etages(g, cx, cz, r, h, coiffe, ronde, niv, portes, y0=0):
    """Tour dont l'escalier s'arrête exactement aux niveaux niv (pour les portes), puis au sommet."""
    tour(g, cx, cz, r, h, coiffe, ronde, y0=y0)
    E = disque(cx, cz, r) if ronde else rect(cx - r, cz - r, cx + r, cz + r)
    top = y0 + h
    g.vide(ronge(E), y0 + 1, top - 1)
    niv = [y for y in niv if y < top - 3] + [top]
    for y in niv[1:]:
        g.pose("sol", ronge(E), y)
    for a, b in zip(niv, niv[1:]):
        g.colimacon(cx, cz, a, b, g.st["pierre"])
    for dx, dz, y in portes:
        for q in range(2, r + 3):
            for w in (-1, 0, 1) if q < r else (0,):
                b = g.get(cx + dx * q + dz * w, y, cz + dz * q + dx * w)
                if b is None or b.name == "air" or "glass" in b.name:
                    g.put("sol", cx + dx * q + dz * w, y, cz + dz * q + dx * w)
            g.fill("air", cx + dx * q, y + 1, cz + dz * q, cx + dx * q, y + 2, cz + dz * q)


def puits(g, x, z, y=0):
    g.pose("base", rect(x - 1, z - 1, x + 1, z + 1), y + 1); g.put("water", x, y + 1, z)
    for s in (-1, 1):
        g.fill("oak_fence", x + s, y + 2, z, x + s, y + 3, z)
    g.pose(slab(g.st["toit"]), rect(x - 1, z - 1, x + 1, z + 1), y + 4)


def palais(st, t, rng, ref):
    W, Lp, r = 41 + 6 * t, 23 + 2 * t, 5
    W |= 1
    X, Z = W + 2 * r + 6, Lp + 2 * r + 34
    g = Bat((X, 66, Z), st)
    cx, z0 = X // 2, r + 3
    x0, x1, z1 = cx - W // 2, cx + W // 2, z0 + Lp - 1
    E = rect(x0, z0, x1, z1)
    g.pose("grass_block", rect(0, 0, X - 1, Z - 1), 0); g.pose("chemin", dilate(E, r + 2), 0); g.pose("base", E, 0)
    niv, H = [0, 7, 13], 18
    g.murs(E, 1, H); g.vide(ronge(E), 1, H); g.pose("base", bord(E), 1)
    for y in (7, 13, H):
        g.pose("sol", ronge(E), y); g.pose("accent", bord(E), y)
        for x, z in dilate(E) - E:
            f = "east" if x < x0 else "west" if x > x1 else "south" if z < z0 else "north"
            g.put("corniche", x, y, z, half="top", facing=f)
    for x in range(x0, x1 + 1, 6):
        for z, s in ((z0, -1), (z1, 1)):
            g.fill("colonne", x, 1, z, x, H, z)
    for y0, y1 in ((2, 5), (9, 11), (15, 16)):
        fenetres(g, E, y0, y1, 6, "vitre", lambda x, z: False)
    # salle du trône au centre, galeries de part et d'autre
    a, b = cx - 8, cx + 8
    for x in (a, b):
        g.fill("mur", x, 1, z0 + 1, x, 6, z1 - 1); g.vide(rect(x, z1 - 6, x, z1 - 4), 1, 4); g.vide(rect(x, z0 + 4, x, z0 + 6), 1, 4)
        g.fill("mur", x, 8, z0 + 1, x, 12, z1 - 1); g.vide(rect(x, z1 - 6, x, z1 - 4), 8, 10)
    salle_du_trone(g, a + 1, z0 + 1, b - 1, z1 - 1, 1, 6)
    for s in (-1, 1):  # deux galeries : bibliothèque et salle du banquet
        xa, xb = (x0 + 1, a - 1) if s < 0 else (b + 1, x1 - 1)
        g.pose("sol", rect(xa, z0 + 1, xb, z1 - 1), 0)
        zc = (z0 + z1) // 2
        if s < 0:
            for x in range(xa + 3, xb - 1, 3):
                g.fill("bookshelf", x, 1, zc - 5, x, 3, zc - 2); g.fill("bookshelf", x, 1, zc + 1, x, 3, zc + 3)
            g.put("lectern", xb - 2, 1, zc, facing="south")
        else:
            for x in range(xa + 3, xb - 2):
                g.put("dark_oak_slab", x, 1, zc, type="top"); g.put(stairs(st["banc"]), x, 1, zc - 1, facing="north"); g.put(stairs(st["banc"]), x, 1, zc + 1, facing="south")
                if x % 4 == 0:
                    g.put("candle", x, 2, zc, candles="3", lit="true")
        g.hang((xa + xb) // 2, 6, zc, 1)
    # escaliers : grand escalier tournant au nord de chaque aile
    for x in (x0 + 6, x1 - 6):
        for ya, yb in ((0, 7), (7, 13)):
            g.colimacon(x, z0 + 4, ya, yb, st["pierre"])
    chambres(g, ronge(E) - rect(a, z0, a, z1) - rect(b, z0, b, z1), 8, rng); chambres(g, ronge(E), 14, rng, 2)
    for y in (12, 17):
        for x in range(x0 + 5, x1 - 3, 8):
            g.hang(x, y, (z0 + z1) // 2)
    # quatre grosses tours, ouvertes sur les trois niveaux
    for px, sx in ((x0, 1), (x1, -1)):
        for pz, sz in ((z0, 1), (z1, -1)):
            tour_etages(g, px, pz, r, H + 3, "fleche", True, niv, [(sx, 0, 0), (sx, 0, 7), (sx, 0, 13)])
            for y in (0, 7, 13):  # passage jusqu'à l'intérieur (la tour mord sur l'angle)
                g.vide(rect(min(px + sx * 3, px + sx * 7), pz + sz, max(px + sx * 3, px + sx * 7), pz + sz), y + 1, y + 2)
                for q in range(3, 8):
                    if g.get(px + sx * q, y, pz + sz).name == "air":
                        g.put("sol", px + sx * q, y, pz + sz)
    # combles hauts, lucarnes, souches de cheminées, lanterne
    T = E - set().union(*[disque(px, pz, r) for px in (x0, x1) for pz in (z0, z1)])
    n = min(9, Lp // 2 - 1)
    g.toit(dilate(E), H + 1, 2, clip=dilate(E) - set().union(*[disque(px, pz, r + .5) for px in (x0, x1) for pz in (z0, z1)]), n=n, pignon=None)
    R = ronge(dilate(E), n)
    ty = H + 1 + 2 * n
    g.pose("toit_plein", R, ty - 1); g.pose("iron_bars", bord(R), ty)
    lucarnes(g, x0 + 9, x1 - 8, z1, H + 1, 1); lucarnes(g, x0 + 9, x1 - 8, z0, H + 1, -1)
    for x in range(x0 + 12, x1 - 9, 6):
        for z in (z0 + 5, z1 - 5):
            g.fill("mur", x, H + 8, z, x, H + 23, z); g.put("accent", x, H + 24, z); g.put("campfire", x, H + 25, z, signal_fire="false")
    lz = (z0 + z1) // 2
    g.murs(disque(cx, lz, 3), ty, ty + 6); g.pose("accent", disque(cx, lz, 3), ty + 7)
    for p, q in V4:
        g.fill("vitre", cx + 3 * p, ty + 1, lz + 3 * q, cx + 3 * p, ty + 5, lz + 3 * q)
    g.fleche(cx, lz, 3.3, ty + 8, 7); g.put("gold_block", cx, ty + 15, lz); g.put("lightning_rod", cx, ty + 16, lz)
    # portail, perron, jardin à la française
    g.fill("accent", cx - 3, 1, z1, cx + 3, 6, z1); g.vide(rect(cx - 1, z1, cx + 1, z1), 1, 3)
    for d in (-1, 1):
        g.door(cx + d, 1, z1); g.fill("colonne", cx + 3 * d, 1, z1 + 1, cx + 3 * d, 6, z1 + 1)
    g.fill("sol", cx - 4, 7, z1 + 1, cx + 4, 7, z1 + 2); g.fill("iron_bars", cx - 4, 8, z1 + 2, cx + 4, 8, z1 + 2)
    g.pose("chemin", rect(cx - 2, z1, cx + 2, Z - 1), 0)
    jz0, jz1 = z1 + r + 5, Z - 3
    for s in (-1, 1):
        xa, xb = sorted((cx + s * 5, cx + s * (W // 2)))
        P = rect(xa, jz0, xb, jz1)
        g.pose("chemin", dilate(P), 0); g.pose("grass_block", P, 0); g.pose("oak_leaves", bord(P), 1, persistent="true")
        mx, mz = (xa + xb) // 2, (jz0 + jz1) // 2
        g.vide(rect(mx - 1, jz0, mx + 1, jz0) | rect(mx - 1, jz1, mx + 1, jz1), 1, 1)
        for x, z in ronge(P, 2):
            if (abs(x - mx) + abs(z - mz)) % 4 == 0:
                g.put(["poppy", "azure_bluet", "allium", "oxeye_daisy"][(abs(x - mx) + abs(z - mz)) // 4 % 4], x, 1, z)
        D = disque(mx, mz, 2)
        g.pose("base", bord(disque(mx, mz, 3)), 1); g.pose("water", D, 1); g.fill("colonne", mx, 1, mz, mx, 2, mz); g.put("water", mx, 3, mz)
    return g.v


def perche(st, t, rng, ref):
    """Grappe sur un éperon : la cour est à y = S, la rampe tourne autour du rocher."""
    ronde, coiffe = ref.get("tours", "rondes") == "rondes", ref.get("coiffe", "fleche")
    k = ref.get("haut", 1.3)
    S = 10 + 2 * t
    X, Z = 59 + 4 * t, 61 + 4 * t
    g = Bat((X, int(S + 50 * k + 16), Z), st)
    cx, cz = X // 2, Z // 2 - 5
    ph = [rng.random() * 6.28 for _ in range(3)]
    rx, rz = 21 + t, 19 + t
    haut = {}
    for x in range(X):
        for z in range(Z):
            a = math.atan2(z - cz, x - cx)
            d = math.hypot((x - cx) / rx, (z - cz) / rz) / (1 + .05 * math.sin(3 * a + ph[0]) + .04 * math.sin(5 * a + ph[1]))
            h = S if d <= 1 else max(0, round(S * (1 - (d - 1) / .32))) if d < 1.32 else 0
            haut[x, z] = h
            for y in range(max(0, h - 4) if h else 0, h + 1):
                g.put("grass_block" if y == h and (h == 0 or h == S) else ("stone", "andesite", "stone", "mossy_cobblestone", "cobblestone")[(x * 3 + y * 5 + z * 7) % 5], x, y, z)
            if h:
                g.put("grass_block", x, 0, z)
                g.pose("stone", {(x, z)}, 1, max(1, h - 4))
    P = {p for p, h in haut.items() if h == S}
    # logis principal, haut et étroit, à l'ouest ; aile basse au nord-est
    et = 2 + (k > 1.35) + (t > 2)
    Hs = 8
    w = 15
    A0 = (cx - 15, cz - 14, cx - 15 + w - 1, cz + 9)
    A = rect(*A0)
    Ha = S + Hs + 5 * et
    g.pose("base", dilate(A), 1, S)
    B0 = (cx, cz - 14, cx + 14, cz - 4)
    B = rect(*B0)
    Hb = S + 5 * (et if k > 1.6 else 2)
    g.pose("base", dilate(B), 1, S)
    cour = P - A - B
    for x, z in cour:
        g.put("chemin" if (x * 5 + z * 3) % 4 else "base", x, S, z)
    bloc(g, B, S, Hb, coiffe, rng, axe="x")
    # logis A : trône en bas, chambres au-dessus
    g.murs(A, S + 1, Ha); g.vide(ronge(A), S + 1, Ha); g.pose("base", bord(A), S + 1, S + 2)
    for y in range(S + Hs, Ha + 1, 5):
        g.pose("sol", ronge(A), y)
        g.pose("cadre" if st["cadre"].endswith("log") else "accent", bord(A), y)
    fenetres(g, A, S + 3, S + 6, 4, "vitre2", lambda x, z: False)
    for y in range(S + Hs, Ha - 1, 5):
        fenetres(g, A, y + 2, y + 3, 4)
    x0, z0, x1, z1 = A0
    g.toit(dilate(rect(x0, z0 - 20, x1, z1 + 20)), Ha + 1, 2, clip=dilate(A), murs=A)
    salle_du_trone(g, x0 + 1, z0 + 1, x1 - 1, z1 - 1, S + 1, Hs - 1)
    for i, y in enumerate(range(S + Hs, Ha - 1, 5)):
        chambres(g, ronge(A), y + 1, rng, i); g.hang((x0 + x1) // 2, y + 4, z1 - 5)
    mx = (x0 + x1) // 2
    g.fill("accent", mx - 2, S + 1, z1, mx + 2, S + 5, z1); g.vide(rect(mx - 1, z1, mx + 1, z1), S + 1, S + 3)
    for d in (-1, 1):
        g.door(mx + d, S + 1, z1)
    # échauguettes aux angles du logis
    for px, pz in ((x0, z0), (x0, z1), (x1, z1)):
        q = disque(px, pz, 2)
        for i in range(4):
            g.pose("mur", disque(px, pz, .5 + .5 * i) - ronge(A), Ha - 9 + i)
        g.murs(q, Ha - 5, Ha + 5); g.vide(ronge(q), Ha - 5, Ha + 5)
        for a, b in V4:
            g.put("vitre", px + 2 * a, Ha + 2, pz + 2 * b)
        if coiffe == "creneaux":
            for i, p in enumerate(sorted(bord(dilate(q)))):
                g.put("base", p[0], Ha + 5, p[1]); g.put("base", p[0], Ha + 6, p[1]) if i % 2 else None
            g.pose("sol", q, Ha + 5)
        else:
            hh = 6 if coiffe == "pyramide" else 9
            g.fleche(px, pz, 3.3, Ha + 6, hh); g.put("lightning_rod", px, Ha + 6 + hh, pz)
    # grande tour d'escalier dans l'angle des deux logis : dessert tous les étages, et la cour
    niv = [S] + list(range(S + Hs, Ha - 1, 5))
    tx, tz = x1 + 4, cz
    tour_etages(g, tx, tz, 4, int(Ha - S + 8 + 8 * k), coiffe, ronde, niv, [(-1, 0, y) for y in niv] + [(0, 1, S)], y0=S)
    # tour de guet au bord du rocher
    if rng.random() < .8 or t > 1:
        gx, gz = cx + 13, cz + 5
        g.pose("base", rect(gx - 4, gz - 4, gx + 4, gz + 4), 1, S)
        tour_etages(g, gx, gz, 3, int(12 + 8 * k), coiffe, not ronde or rng.random() < .5, [S], [(-1, 0, S)], y0=S)
    # parapet crénelé au bord du plateau
    for x, z in bord(P):
        if (x, z) in cour and g.get(x, S + 1, z).name == "air":
            g.put("base", x, S + 1, z)
            if (x + z) % 3:
                g.put("base", x, S + 2, z)
    # porte et rampe : descend plein sud puis longe la façade
    n = 0  # la rampe perd un bloc tous les deux pas
    px, pz = cx + 4, max(z for x, z in P if x == cx + 4)
    g.vide(rect(px - 2, pz - 1, px + 2, pz + 1), S + 1, S + 5)
    for s in (-3, 3):
        g.fill("base", px + s, 1, pz, px + s, S + 6, pz); g.fill("base", px + s, 1, pz - 1, px + s, S + 6, pz - 1)
    g.fill("mur", px - 3, S + 6, pz - 1, px + 3, S + 8, pz); g.toit(dilate(rect(px - 3, pz - 1, px + 3, pz)), S + 9, 1)
    g.fill("iron_bars", px - 2, S + 5, pz, px + 2, S + 5, pz)
    z = pz + 1
    y = S
    # descente en zigzag : volées est-ouest le long du rocher
    x, sens = px, -1
    chem = []
    while y > 0:
        chem.append((x, y, z))
        nx = x + sens
        if (sens < 0 and nx < px - 11) or (sens > 0 and nx > px + 11):
            for _ in range(4):
                z += 1; chem.append((x, y, z))
            sens = -sens
        else:
            x = nx
            n += 1
            if n % 2 == 0:
                y -= 1
    for x, y, z in chem:
        for a in (-1, 0, 1):
            for b in (0, 1, 2):
                if z + b < Z:
                    g.fill("cobblestone", x + a, 0, z + b, x + a, y, z + b)
                    g.vide({(x + a, z + b)}, y + 1, y + 4)
    x, y, z = chem[-1]
    for zz in range(z, Z):
        g.fill("chemin", x - 1, 0, zz, x + 1, 0, zz); g.vide(rect(x - 1, zz, x + 1, zz), 1, 4)
    g.pose("chemin", rect(min(x, X // 2) - 1, Z - 3, max(x, X // 2) + 1, Z - 1), 0)
    puits(g, cx + 5, cz + 4 if cz + 4 < pz - 4 else cz + 2, S)
    for _ in range(26):  # sapins autour du rocher
        x, z = rng.randrange(3, X - 3), rng.randrange(3, Z - 3)
        if haut[x, z] == 0 and all(g.get(a, 1, b).name == "air" and g.get(a, 0, b).name == "grass_block" for a, b in rect(x - 2, z - 2, x + 2, z + 2)):
            sapin(g, x, 1, z, rng.randint(6, 10))
    return g.v


def bloc(g, E, S, H, coiffe, rng, axe="x"):
    """Aile habitable : étages de 5, relié à la cour par une porte au sud et un escalier intérieur."""
    x0, z0 = min(E); x1, z1 = max(E)
    g.murs(E, S + 1, H); g.vide(ronge(E), S + 1, H); g.pose("base", bord(E), S + 1, S + 2); g.pose("sol", ronge(E), S)
    niv = list(range(S, H, 5))
    for y in niv[1:] + [H]:
        g.pose("sol", ronge(E), y); g.pose("cadre", bord(E), y, axis="x") if g.st["cadre"].endswith("log") else g.pose("accent", bord(E), y)
    for y in niv:
        fenetres(g, E, y + 2, y + 3, 4)
    for a, b in zip(niv, niv[1:]):
        g.colimacon(x1 - 2, z0 + 2, a, b, g.st["pierre"])
    X = rect(x0 - 20, z0, x1 + 20, z1) if axe == "x" else rect(x0, z0 - 20, x1, z1 + 20)
    g.toit(dilate(X), H + 1, 2 if coiffe == "fleche" else 1, clip=dilate(E), murs=E)
    m = x1 - 3
    g.door(m, S + 1, z1)
    # cuisine au rez-de-chaussée
    for x in range(x0 + 2, x0 + 6):
        g.put(("furnace", "smoker", "barrel", "crafting_table")[x - x0 - 2], x, S + 1, z0 + 1, **({"facing": "south"} if x - x0 < 5 else {}))
    for x in range(x0 + 3, x0 + 8):
        g.put("dark_oak_slab", x, S + 1, z1 - 3, type="top"); g.put(stairs(g.st["banc"]), x, S + 1, z1 - 2, facing="south")
    g.hang((x0 + x1) // 2, S + 4, (z0 + z1) // 2)
    for i, y in enumerate(niv[1:]):
        chambres(g, ronge(E), y + 1, rng, i + 3); g.hang((x0 + x1) // 2, y + 4, (z0 + z1) // 2)


def sapin(g, x, y, z, h):
    g.fill("spruce_log", x, y, z, x, y + h - 1, z)
    for i in range(2, h + 2):
        r = (h + 1 - i) / h * 3 if i % 2 else (h + 1 - i) / h * 2
        for a, b in disque(x, z, max(0, r - .2)):
            if g.get(a, y + i, b) is None or g.get(a, y + i, b).name == "air":
                g.put("spruce_leaves", a, y + i, b, persistent="true")
