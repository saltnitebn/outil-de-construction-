"""Pyramides visitables, d'après deux vraies : Khéops (Égypte) et El Castillo (Chichén Itzá, maya).

Khéops : pente de 51,8°, couloir ascendant à mi-pente, chambre de la reine, grande galerie en encorbellement,
chambre du roi en granit sous ses chambres de décharge, chambre inférieure inachevée, petites pyramides de reines.
Castillo : neuf terrasses, quatre escaliers à 45°, serpents au pied de la rampe, temple au sommet, et la pyramide
intérieure avec le chacmool et le trône du jaguar rouge.
Façade (entrée) au sud, comme toutes les constructions de l'outil.
"""
import math
import random

from . import entites
from .formes import Bat, V4, bord, rect

GENRES = {"egyptienne": {"id": "egyptienne", "nom": "Pyramide de Khéops", "lieu": "égyptienne, Gizeh"},
          "maya": {"id": "maya", "nom": "El Castillo de Chichén Itzá", "lieu": "maya, Mexique"}}

# côté, niveau de l'entrée, niveau de la chambre du roi
EGYPTE = {"mini": (31, 1, 5), "petit": (41, 2, 7), "moyen": (61, 3, 11), "grand": (81, 4, 15), "immense": (101, 5, 19)}
# hauteur des neuf terrasses, demi-largeur du sommet, demi-largeur des escaliers
MAYA = {"mini": ([1] * 9, 6, 1), "petit": ([2] * 9, 7, 2), "moyen": ([3, 2, 3, 2, 3, 2, 3, 2, 2], 8, 3),
        "grand": ([3] * 9, 9, 4), "immense": ([4] * 9, 11, 5)}


def genre(d):
    """Genre demandé, ou celui qui va avec le style."""
    g = d.get("reference") or d.get("ref_pyramide")
    return g if g in GENRES else "egyptienne"


def gen(quel, taille, rng=None, complexe=True):
    rng = rng or random.Random(0)
    v = maya(taille, rng) if quel == "maya" else egyptienne(taille, rng, complexe)
    entites.garnir(v, "pyramide", rng.randrange(1 << 30))
    return v


def _torche(g, x, y, z, vers):
    g.put("wall_torch", x, y, z, facing=vers)


# --- Égypte ---------------------------------------------------------------------------------
def _demi(H, y):
    """Demi-côté de l'assise y (1 = la première) : 14 de haut pour 11 de recul."""
    return round(H - (y - 1) * 11 / 14)


def _massif(g, cx, cz, H, rng, pointe="gold_block"):
    y = 1
    coeur, lisse, use = g.blk("sandstone"), g.blk("smooth_sandstone"), g.blk("cut_sandstone")
    while _demi(H, y) >= 0:
        q, suiv = _demi(H, y), _demi(H, y + 1)
        E = rect(cx - q, cz - q, cx + q, cz + q)
        g.pose(coeur, E, y)
        for x, z in bord(E):
            if q <= 1:
                g.put(pointe, x, y, z)
            elif suiv < q:     # recul : un escalier adoucit la pente
                f = "east" if x == cx - q else "west" if x == cx + q else "south" if z == cz - q else "north"
                g.put("smooth_sandstone_stairs", x, y, z, facing=f)
            else:
                g.put(use if rng.random() < .12 else lisse, x, y, z)
        if q <= 1:
            g.put(pointe, cx, y, cz)
        y += 1
    return y


def egyptienne(taille, rng, complexe=True):
    B, E, K = EGYPTE[taille]
    complexe = complexe and taille != "mini"
    H = B // 2
    M = 7 if complexe else 3
    q = ((H + H // 2 - 14) // 3 - 1) // 2 if complexe else 0      # demi-côté des pyramides de reines
    est = max(2 * q + 1, 11) + 4 if complexe else 0
    W, L = M + B + est + M, M + B + 1 + M
    cx, cz = M + H, M + H
    g = Bat((W, math.ceil(H * 14 / 11) + 3, L), "desert")
    g.pose("sand", rect(0, 0, W - 1, L - 1), 0)
    g.pose("sandstone", rect(cx - H, cz - H, cx + H, cz + H), 0)
    _massif(g, cx, cz, H, rng)
    zf = cz + _demi(H, E + 1)

    # perron et porte à chevrons
    for i in range(0, E + 1):
        z, y = zf + 1 + i, E + 1 - i
        larg = rect(cx - 1, z, cx + 1, z)
        g.vide(larg, y + (i > 0), y + 4)
        if i:
            g.pose("sandstone", larg, 0, y - 1)
            g.pose("smooth_sandstone_stairs", larg, y, facing="north")
        else:
            g.pose("smooth_sandstone", larg, 0, E)
        for x in (cx - 2, cx + 2):
            g.fill("cut_sandstone", x, 1, z, x, max(1, y), z)
    niche = rect(cx - 1, zf - 1, cx + 1, zf)
    g.vide(niche, E + 1, E + 4)
    g.pose("smooth_sandstone", niche, E)
    g.fill("chiseled_sandstone", cx - 1, E + 1, zf - 2, cx + 1, E + 4, zf - 2)
    for a, f in ((-1, "west"), (1, "east")):
        g.put("smooth_sandstone_stairs", cx + a, E + 4, zf - 1, facing=f, half="top")
    _torche(g, cx - 1, E + 3, zf - 1, "south"), _torche(g, cx + 1, E + 3, zf - 1, "south")

    # couloir d'entrée et carrefour
    J = zf - 6
    g.vide(rect(cx, zf - 3, cx, zf - 2), E + 1, E + 3)
    salle = rect(cx - 2, J, cx + 2, J + 2)
    g.vide(salle, E + 1, E + 3)
    g.pose("cut_sandstone", salle | rect(cx, zf - 3, cx, zf - 2), E)
    _torche(g, cx - 2, E + 2, J + 1, "east")

    # à droite, la descente vers la chambre inférieure, jamais achevée
    for i in range(1, E + 1):
        x, y = cx + 2 + i, E + 1 - i
        g.vide({(x, J + 1)}, y + 1, y + 3)
        g.put("smooth_sandstone_stairs", x, y, J + 1, facing="west")
    x0 = cx + 3 + E
    bas = rect(x0 + 1, J - 1, x0 + 5, J + 3)
    for x, z in rect(x0, J - 2, x0 + 6, J + 4):
        for y in range(0, 5):
            if g.get(x, y, z) is not None and g.get(x, y, z).name in ("sandstone",):
                g.put(rng.choice(["stone", "tuff", "cobblestone"]), x, y, z)
    g.vide(bas | {(x0, J + 1)}, 1, 3)
    for x, z, k in ((x0 + 1, J - 1, "cobweb"), (x0 + 5, J - 1, "chest"), (x0 + 4, J - 1, "gravel"), (x0 + 1, J + 3, "bone_block"),
                    (x0 + 5, J + 3, "decorated_pot"), (x0 + 3, J + 3, "gravel")):
        g.put(k, x, 1, z, **({"facing": "south"} if k == "chest" else {}))
    _torche(g, x0 + 5, 2, J + 1, "west")

    # couloir ascendant (un bloc tous les deux pas), puis grande galerie
    R = 2 * (K - E)
    sq = max(2, R // 3 // 2 * 2)
    for s in range(1, R + 1):
        z, y = J - s, E + (s + 1) // 2
        galerie = s > sq + 1
        E3 = rect(cx - 1, z, cx + 1, z) if galerie else {(cx, z)}
        g.vide(E3, y, y + 3)
        if galerie:
            g.vide({(cx, z)}, y + 4, y + 5)
        g.pose("smooth_sandstone_slab" if s % 2 else "smooth_sandstone", E3, y)
        if galerie:                       # encorbellement
            g.pose("smooth_sandstone", {(cx - 2, z), (cx + 2, z)}, y, y + 3)
            g.pose("smooth_sandstone", {(cx - 1, z), (cx + 1, z)}, y + 4, y + 5)
            if s % 4 == 0:
                _torche(g, cx - 1, y + 3, z, "east"), _torche(g, cx + 1, y + 3, z, "west")

    # chambre de la reine : à l'ouest, toit en pointe et niche
    Q, zq = E + sq // 2, J - sq
    g.vide(rect(cx - 6, zq, cx - 1, zq), Q + 1, Q + 2)
    g.pose("cut_sandstone", rect(cx - 6, zq, cx - 1, zq), Q)
    for x in range(cx - 11, cx - 6):
        h = 5 - abs(x - (cx - 9))
        g.vide(rect(x, zq - 4, x, zq), Q + 1, Q + h)
        g.pose("cut_sandstone", rect(x, zq - 4, x, zq), Q)
    g.put("chiseled_sandstone", cx - 9, Q + 1, zq - 4)
    g.put("candle", cx - 9, Q + 2, zq - 4, candles="3", lit="true")
    g.put("chest", cx - 11, Q + 1, zq - 4, facing="south")
    g.put("decorated_pot", cx - 7, Q + 1, zq - 4)
    _torche(g, cx - 11, Q + 2, zq - 1, "east")

    # antichambre et chambre du roi, en granit rose
    z1 = J - R - 3
    l, ht = (3 if taille == "mini" else 4), (4 if taille in ("mini", "petit") else 5)
    g.fill("polished_granite", cx - l - 1, K, z1 - 5, cx + l + 1, K + ht + 1, z1 + 1)
    roi = rect(cx - l, z1 - 4, cx + l, z1)
    g.vide(roi | rect(cx, z1, cx, z1 + 2), K + 1, K + 2)
    g.vide(roi, K + 3, K + ht)
    g.pose("polished_granite", rect(cx, z1 + 1, cx, z1 + 2), K)
    g.pose("granite", {p for p in roi if (p[0] + p[1]) % 2}, K)
    if taille != "mini":                  # chambres de décharge : visibles avec la coupe
        for i in range(3):
            y = K + ht + 2 + 2 * i
            g.vide(rect(cx - 2, z1 - 3, cx + 2, z1 - 1), y, y)
            g.pose("polished_granite", rect(cx - 2, z1 - 3, cx + 2, z1 - 1), y + 1)
    for i, z in enumerate((z1 - 3, z1 - 2, z1 - 1)):       # sarcophage, à l'ouest comme le vrai
        g.put("polished_blackstone", cx - l + 1, K + 1, z)
        g.put("gold_block" if i == 0 else "waxed_cut_copper_slab", cx - l + 1, K + 2, z)
    g.put("chest", cx + l, K + 1, z1 - 3, facing="west"), g.put("chest", cx + l, K + 1, z1 - 1, facing="west")
    g.put("gold_block", cx + l, K + 1, z1 - 4), g.put("decorated_pot", cx + l, K + 2, z1 - 4)
    g.put("decorated_pot", cx - l, K + 1, z1 - 4), g.put("decorated_pot", cx - l, K + 1, z1)
    _torche(g, cx - 1, K + 3, z1 - 4, "south"), _torche(g, cx + 1, K + 3, z1 - 4, "south")
    _torche(g, cx - 2, K + 3, z1, "north"), _torche(g, cx + 2, K + 3, z1, "north")

    # allée
    g.pose("smooth_sandstone", rect(cx - 1, zf + E + 2, cx + 1, L - 1), 0)
    if complexe:
        _complexe(g, cx, cz, H, q, est, W, L, rng)
    for _ in range(W // 6):
        x, z = rng.randrange(W), rng.randrange(L)
        if g.get(x, 0, z).name == "sand" and g.get(x, 1, z).name == "air":
            g.put("dead_bush", x, 1, z)
    g.v.info = {"entree": cx}
    return g.v


def _complexe(g, cx, cz, H, q, est, W, L, rng):
    """Mur d'enceinte et sa porte, temple funéraire et trois pyramides de reines à l'est."""
    mur = bord(rect(1, 1, W - 2, L - 2)) - rect(cx - 2, L - 2, cx + 2, L - 2)
    g.pose("cut_sandstone", mur, 0, 2)
    g.pose("sandstone_slab", mur, 3)
    for a in (-4, 4):                     # deux pylônes
        E = rect(cx + a - 1, L - 3, cx + a + 1, L - 1)
        g.pose("smooth_sandstone", E, 0, 4)
        g.pose("chiseled_sandstone", bord(E), 5)
        g.pose("sandstone_slab", E, 6)
    ex = cx + H + 3 + (est - 4) // 2      # axe de la bande est
    t = rect(ex - 5, cz - H, ex + 5, cz - H + 12)
    g.pose("smooth_sandstone", t, 0)
    g.murs(t, 1, 4, "cut_sandstone")
    g.pose("chiseled_sandstone", bord(t), 5)
    g.vide(rect(ex - 1, cz - H + 12, ex + 1, cz - H + 12), 1, 3)
    for z in range(cz - H + 3, cz - H + 11, 3):            # cour à piliers de granit
        for a in (-3, 3):
            g.fill("polished_granite", ex + a, 1, z, ex + a, 4, z)
    g.pose("smooth_sandstone", rect(ex - 5, cz - H, ex + 5, cz - H + 3), 5)
    g.fill("chiseled_sandstone", ex - 1, 1, cz - H + 1, ex + 1, 1, cz - H + 1)
    g.put("chest", ex, 2, cz - H + 1, facing="south")
    g.put("candle", ex - 1, 2, cz - H + 1, candles="4", lit="true"), g.put("candle", ex + 1, 2, cz - H + 1, candles="4", lit="true")
    _torche(g, ex - 4, 3, cz - H + 6, "east"), _torche(g, ex + 4, 3, cz - H + 6, "west")
    for i in range(3):
        z = cz + H - q - i * (2 * q + 2)
        g.pose("sandstone", rect(ex - q, z - q, ex + q, z + q), 0)
        _massif(g, ex, z, q, rng, "smooth_sandstone")


# --- Maya -----------------------------------------------------------------------------------
def maya(taille, rng):
    t, T, w = MAYA[taille]
    h = sum(t)
    demi = [T + sum(t[i + 1:]) for i in range(9)]
    pied = T + h
    c = pied + 6
    N = 2 * c + 1
    tw = T - 2
    g = Bat((N, h + 13, N), "medieval")
    for x, z in rect(0, 0, N - 1, N - 1):
        d = max(abs(x - c), abs(z - c))
        g.put("grass_block" if d > demi[0] + 2 + rng.random() * 2 else rng.choice(["gravel", "coarse_dirt", "stone_bricks"]), x, 0, z)
    # neuf terrasses : panneaux en creux et corniche claire
    vieux = ["stone_bricks"] * 7 + ["cracked_stone_bricks", "mossy_stone_bricks", "andesite"]
    y = 1
    for i, k in enumerate(t):
        E = rect(c - demi[i], c - demi[i], c + demi[i], c + demi[i])
        g.pose("stone", E, y, y + k - 1)
        if y == 1:
            g.pose("stone", E, 0)
        for x, z in bord(E):
            long = x - c if abs(z - c) == demi[i] else z - c
            for j in range(k):
                creux = k > 2 and 0 < j < k - 1 and long % 4 in (1, 2) and abs(long) < demi[i] - 1
                g.put("tuff" if creux else rng.choice(vieux), x, y + j, z)
            g.put("polished_andesite", x, y + k - 1, z)
        y += k
    g.pose("smooth_stone", rect(c - T, c - T, c + T, c + T), h)
    # quatre escaliers à 45°, une marche par bloc, entre deux rampes
    for (dx, dz), f in zip(V4, ("west", "east", "north", "south")):
        for i in range(1, h + 1):
            y = h + 1 - i
            for a in range(-w - 1, w + 2):
                x, z = c + dx * (T + i) + dz * a, c + dz * (T + i) + dx * a
                rampe = abs(a) == w + 1
                g.fill("stone_bricks", x, 0, z, x, y - (not rampe), z)
                g.put("polished_andesite_stairs" if rampe else "stone_brick_stairs", x, y + rampe, z, facing=f)
    # têtes de serpent au pied de l'escalier principal
    for s in (-1, 1):
        for e in (0, 1):
            x = c + s * (w + 1 + e)
            g.fill("polished_andesite", x, 1, c + pied + 1, x, 1, c + pied + 3)
            g.fill("polished_andesite", x, 2, c + pied + 1, x, 3, c + pied + 1)
            g.put("polished_andesite", x, 3, c + pied + 2)
            g.put("stone_brick_stairs", x, 3, c + pied + 3, facing="north")
            g.put("smooth_quartz_slab", x, 2, c + pied + 3, type="top")
        g.put("lime_terracotta", c + s * (w + 2), 3, c + pied + 2)   # œil
    _temple_maya(g, c, h, tw, rng)
    _coeur_maya(g, c, h, w, demi[0])
    # la forêt aux quatre coins
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.arbre(c + sx * (pied + 2), 1, c + sz * (pied + 2), "jungle_log", "jungle_leaves", 5 + rng.randrange(3), 2.8)
            for _ in range(8):
                x, z = c + sx * (pied + 4 - rng.randrange(9)), c + sz * (pied + 4 - rng.randrange(9))
                if g.get(x, 0, z).name == "grass_block" and g.get(x, 1, z).name == "air":
                    g.put(rng.choice(["short_grass", "fern"]), x, 1, z)
    g.v.info = {"entree": c}
    return g.v


def _temple_maya(g, c, h, tw, rng):
    y = h + 1
    E = rect(c - tw, c - tw, c + tw, c + tw)
    g.murs(E, y, y + 5, "stone_bricks")
    g.pose("polished_andesite", bord(E), y + 3)
    debord = bord(rect(c - tw - 1, c - tw - 1, c + tw + 1, c + tw + 1))
    g.pose("smooth_stone_slab", debord, y + 4, type="top"), g.pose("smooth_stone_slab", debord, y + 6)
    g.pose("smooth_stone", E, y + 6)
    for x, z in bord(rect(c - tw, c - tw, c + tw, c + tw)):       # masques de Chac et crête du toit
        a = x - c if abs(z - c) == tw else z - c
        if a % 3 == 0:
            g.put("chiseled_stone_bricks", x, y + 5, z)
        if a % 2 == 0:
            g.put("stone_brick_wall", x, y + 7, z)
    # entrée principale à deux colonnes-serpents, portes simples ailleurs
    r = 3 if tw >= 6 else 2
    g.vide(rect(c - r, c + tw, c + r, c + tw), y, y + 2)
    for a in (-1, 1):
        g.fill("polished_andesite", c + a * (r - 1), y, c + tw, c + a * (r - 1), y + 2, c + tw)
        g.put("chiseled_stone_bricks", c + a * (r - 1), y, c + tw)
    for a, b in ((tw, 0), (-tw, 0), (0, -tw)):
        g.vide({(c + a, c + b)}, y, y + 2)
    fond = c - tw + 1
    if tw >= 6:                           # sanctuaire au centre, ouvert sur le vestibule
        S = rect(c - tw + 3, c - tw + 3, c + tw - 3, c + tw - 3)
        g.murs(S, y, y + 5, "stone_bricks")
        g.vide(rect(c - 1, c + tw - 3, c + 1, c + tw - 3), y, y + 2)
        fond = c - tw + 4
        if tw >= 7:
            for a in (-2, 2):
                g.fill("chiseled_stone_bricks", c + a, y, c, c + a, y + 5, c)
        for a, f in ((-tw + 1, "east"), (tw - 1, "west")):
            _torche(g, c + a, y + 2, c + 2, f), _torche(g, c + a, y + 2, c - 2, f)
    g.fill("polished_andesite", c - 1, y, fond, c + 1, y, fond)
    g.put("campfire", c, y + 1, fond, lit="true", signal_fire="false")
    g.put("decorated_pot", c - 1, y + 1, fond), g.put("decorated_pot", c + 1, y + 1, fond)
    g.put("chest", c + 2, y, fond, facing="south")
    _torche(g, c - 2, y + 2, fond, "south")


def _coeur_maya(g, c, h, w, demi):
    """La pyramide plus ancienne, à l'intérieur : tunnel, escalier, chacmool et trône du jaguar."""
    r = h // 2
    xt, zb = c + w + 4, c + r + 2
    tunnel = rect(xt, zb, xt, c + demi)
    palier = rect(c - 1, zb - 1, xt, zb)
    g.vide(tunnel | palier, 1, 3)
    g.pose("cobblestone", tunnel | palier, 0)
    for a in (-1, 1):                     # encadrement de la porte
        g.fill("chiseled_stone_bricks", xt + a, 1, c + demi, xt + a, 3, c + demi)
    g.put("chiseled_stone_bricks", xt, 4, c + demi)
    g.fill("mossy_stone_bricks", c - 2, 1, c, c + 2, r + 1, zb - 2)
    for i in range(1, r + 1):
        y = r + 1 - i
        E = rect(c - 1, c + i, c + 1, c + i)
        g.vide(E, y + 1, y + 4)
        g.pose("mossy_stone_brick_stairs", E, y, facing="north")
        if i % 4 == 1:
            _torche(g, c - 1, y + 3, c + i, "east")
    for z in range(zb + 2, c + demi, 5):
        _torche(g, xt, 2, z, "east")
    _torche(g, c - 1, 2, zb, "east")
    salle = rect(c - 3, c - 6, c + 3, c)
    g.pose("mossy_stone_bricks", rect(c - 4, c - 7, c + 4, c + 1), r)
    g.vide(salle, r + 1, r + 4)
    g.pose("smooth_stone", salle, r)
    cloison = rect(c - 3, c - 3, c + 3, c - 3)
    g.pose("stone_bricks", cloison, r + 1, r + 4)
    g.vide(rect(c - 1, c - 3, c + 1, c - 3), r + 1, r + 3)
    y = r + 1                             # chacmool : couché, la coupe sur le ventre
    g.put("smooth_stone_slab", c - 3, y, c - 1), g.put("smooth_stone", c - 2, y, c - 1), g.put("decorated_pot", c - 2, y + 1, c - 1)
    g.put("chiseled_stone_bricks", c - 3, y, c - 2), g.put("smooth_stone_slab", c - 2, y, c - 2)
    g.fill("red_concrete", c - 1, y, c - 5, c + 1, y, c - 5)      # jaguar rouge aux taches de jade
    g.put("lime_terracotta", c, y, c - 5)
    g.put("red_concrete", c + 1, y + 1, c - 5), g.put("red_carpet", c, y + 1, c - 5), g.put("red_carpet", c - 1, y + 1, c - 5)
    g.put("chest", c + 3, y, c - 6, facing="west"), g.put("gold_block", c - 3, y, c - 6), g.put("candle", c - 3, y + 1, c - 6, candles="3", lit="true")
    _torche(g, c - 2, y + 2, c - 6, "south"), _torche(g, c + 2, y + 2, c - 6, "south"), _torche(g, c + 3, y + 2, c - 1, "west")
