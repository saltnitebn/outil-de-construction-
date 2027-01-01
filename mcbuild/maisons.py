"""Huit modèles de maisons médiévales, chacun avec sa forme : MODELES[id] -> construction, façade au sud.

rang : 0 pauvre (près des remparts), 1 aisé, 2 riche (près de la place).
Le toit, l'enduit et les couleurs viennent de la palette de la ville : deux maisons du même modèle diffèrent.
"""
import random
import re

from . import entites
from .formes import Bat, V4, bord, dilate, disque, rect, ronge
from .logis import COL, FLEURS, _lit, _meubles, _montee, _style
from .styles import slab, stairs

PIERRES = ["stone_bricks", "stone_bricks", "cobblestone", "andesite", "stone", "mossy_stone_bricks", "cracked_stone_bricks"]
LONG = 60   # prolongement des toits au-delà des pignons


def _pierre(g, E, y0, y1, rng, choix=PIERRES, coin="polished_andesite"):
    """Mur de pierres mêlées, chaînes d'angle régulières."""
    for x, z in bord(E):
        angle = sum((x + a, z + b) not in E for a, b in V4) > 1
        for y in range(y0, y1 + 1):
            g.put(coin if angle else rng.choice(choix), x, y, z)


def _pans(g, E, y0, y1, pas=3, mur="mur", bois=None):
    """Pans de bois : poteaux aux angles et tous les `pas`, sablière en haut et en bas."""
    bois = bois or g.st["cadre"]
    ligne = bois.endswith(("log", "wood"))
    xs, zs = [x for x, _ in E], [z for _, z in E]
    for x, z in bord(E):
        angle = sum((x + a, z + b) not in E for a, b in V4) > 1
        en_x = (x, z + 1) not in E or (x, z - 1) not in E
        u = x - min(xs) if en_x else z - min(zs)
        g.fill(bois if angle or u % pas == 0 else mur, x, y0, z, x, y1, z)
        g.put(bois, x, y0 - 1, z, **({"axis": "x" if en_x else "z"} if ligne else {}))


def _fen(g, x, y, z, face="south", h=2, volets=True, fleurs=None):
    """Fenêtre de 1 de large ; volets ouverts de chaque côté, jardinière dessous."""
    a, b = {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}[face]
    g.fill("vitre", x, y, z, x, y + h - 1, z)
    if volets:
        for s in (-1, 1):
            for j in range(h):
                q = (x + a + (s if b else 0), y + j, z + b + (s if a else 0))
                if g.get(*q) is None and g.get(q[0] - a, q[1], q[2] - b) is not None and "glass" not in g.get(q[0] - a, q[1], q[2] - b).name:
                    g.put(g.st.get("volet", "spruce_trapdoor"), *q, facing=face, open="true")
    if fleurs and g.get(x + a, y - 1, z + b) is None:
        g.put("spruce_trapdoor", x + a, y - 1, z + b, facing=face, half="top", open="false")
        g.put("potted_" + fleurs, x + a, y, z + b)


def _deux_pans(g, E, y, axe, pente=1, fam=None, plein=None, pignon="mur", deb=1):
    """Toit à deux pans sur le rectangle E, faîte selon axe ; renvoie le sommet."""
    x0, x1, z0, z1 = min(x for x, _ in E), max(x for x, _ in E), min(z for _, z in E), max(z for _, z in E)
    R = rect(x0, z0 - LONG, x1, z1 + LONG) if axe == "z" else rect(x0 - LONG, z0, x1 + LONG, z1)
    return g.toit(dilate(R), y, pente, clip=dilate(E, deb), murs=E, fam=fam, plein=plein, pignon=pignon)


def _equerre(g, A, B, y):
    """Toit de deux ailes en équerre : A faîtée en x, B en z ; à chaque case, le plus haut des deux pans."""
    es, pl, E = stairs(g.st["toit"]), g.st["toit_plein"], A | B
    DA, DB = dilate(A), dilate(B)
    za, zb = min(z for _, z in DA), max(z for _, z in DA)
    xa, xb = min(x for x, _ in DB), max(x for x, _ in DB)
    for x, z in DA | DB:
        pans = []
        if (x, z) in DA:
            pans.append((min(z - za, zb - z), None if z - za == zb - z else "south" if z - za < zb - z else "north"))
        if (x, z) in DB:
            pans.append((min(x - xa, xb - x), None if x - xa == xb - x else "east" if x - xa < xb - x else "west"))
        h, f = max(pans, key=lambda q: q[0])
        if (x, z) in E:
            g.fill("mur" if (x, z) in bord(E) else "air", x, y, z, x, y + h - 1, z) if h else None
        if f:
            g.put(es, x, y + h, z, facing=f)
        else:
            g.put(pl, x, y + h, z); g.put(slab(g.st["toit"]), x, y + h + 1, z)


def _lucarne(g, x, z, y, prof=3):
    """Petite lucarne en façade : sa fenêtre est en z, elle rentre de `prof` dans le toit."""
    es, pl, dl = stairs(g.st["toit"]), g.st["toit_plein"], slab(g.st["toit"])
    for k in range(prof):
        g.vide({(x, z - k)}, y, y + 1)
        for s in (-1, 1):
            g.fill("mur", x + s, y, z - k, x + s, y + 1, z - k)
    g.fill("vitre", x, y, z, x, y + 1, z)
    for k in range(-1, prof + 1):
        g.put(es, x - 1, y + 2, z - k, facing="east"); g.put(es, x + 1, y + 2, z - k, facing="west")
        g.put(pl, x, y + 2, z - k); g.put(dl, x, y + 3, z - k)


def _cheminee(g, x, z, haut, vers, y0=1, bloc="cobblestone"):
    g.fill(bloc, x, y0, z, x, haut, z)
    g.put("campfire", x, haut + 1, z, signal_fire="false")
    g.put("furnace", x, y0, z, facing=vers, lit="true")


def _porte(g, x, z, y=1, linteau=None):
    g.vide({(x, z)}, y, y + 1)
    g.door(x, y, z)
    if linteau:
        g.put(linteau, x, y + 2, z)


def _sol(g, E, y=0, bordure="base"):
    g.pose(bordure, E, y); g.pose("sol", ronge(E), y)


def _bout_de_jardin(g, E, rng, quoi=None):
    """Potager ou parterre dans l'emprise E (sur la terre)."""
    quoi = quoi or rng.choice(["wheat", "carrots", "potatoes", "fleurs"])
    for x, z in E:
        if quoi == "fleurs":
            g.put("grass_block", x, 0, z); g.put(rng.choice(["poppy", "dandelion", "cornflower", "oxeye_daisy", "azure_bluet"]), x, 1, z)
        else:
            g.put("farmland", x, 0, z, moisture="7"); g.put(quoi, x, 1, z, age="7")


# --- pauvres --------------------------------------------------------------------------------
def chaumiere(st, rng):
    """Basse, coins arrondis, gros toit de chaume qui descend presque au sol."""
    g = Bat((13, 18, 12), st, clear=False)
    E = rect(2, 2, 10, 8) - {(2, 2), (10, 2), (2, 8), (10, 8)}
    _sol(g, E); g.vide(ronge(E), 1, 6)
    g.pose("sol", ronge(E), 0)
    g.murs(E, 1, 1, "cobblestone"); g.murs(E, 2, 3)
    for x, z in ((3, 2), (9, 2), (3, 8), (9, 8), (2, 3), (2, 7), (10, 3), (10, 7), (5, 8), (7, 8)):
        g.fill("spruce_log", x, 2, z, x, 3, z)
    T = rect(1, 1, 11, 9)
    g.toit(T, 4, 2, fam="bamboo", plein="hay_block", pignon=None, n=2)
    haut = g.toit(ronge(T, 2), 8, 1, fam="bamboo", plein="hay_block", pignon=None)
    for x in range(4, 9):
        if g.get(x, haut - 1, 5) is not None:
            g.put("spruce_slab", x, haut, 5)
    _porte(g, 6, 8)
    for x in (4, 8):
        _fen(g, x, 2, 8, h=1, volets=False)
    _fen(g, 10, 2, 5, "east", 1, False); _fen(g, 6, 2, 2, "north", 1, False)
    _cheminee(g, 2, 5, 11, "east")
    _meubles(g, 3, 3, 9, 7, 1, rng, 0, False)
    for x in (8, 9):
        _lit(g, "brown" if x == 8 else "white", x, 1, 3)
    g.put("chest", 7, 1, 3, facing="south")
    g.put("barrel", 4, 1, 9, facing="up"); g.put("composter", 9, 1, 9); g.put("hay_block", 10, 1, 9)
    return g.v


def longere(st, rng):
    """Longue et basse : le logis et l'étable sous le même toit."""
    g = Bat((23, 15, 13), st, clear=False)
    E = rect(2, 3, 20, 9)
    _sol(g, E); g.vide(ronge(E), 1, 3)
    logis, etable = rect(2, 3, 13, 9), rect(13, 3, 20, 9)
    _pierre(g, E, 1, 1, rng, coin="cobblestone")
    _pans(g, etable, 2, 3, 3, "spruce_planks", "spruce_log")
    _pans(g, logis, 2, 3, 4)
    for x in range(14, 20):
        g.put("cobblestone", x, 1, 9), g.put("cobblestone", x, 1, 3)
    g.fill("mur", 13, 1, 4, 13, 3, 8)
    g.pose("plafond", ronge(E), 4)
    g.pose("coarse_dirt", rect(14, 4, 19, 8), 0)
    _deux_pans(g, E, 4, "x")
    for x in (5, 10):
        _lucarne(g, x, 9, 5, 2)
    _porte(g, 8, 9)
    for x in (4, 12):
        _fen(g, x, 2, 9, fleurs=rng.choice(FLEURS))
    for x in (4, 8, 12):
        _fen(g, x, 2, 3, "north")
    _cheminee(g, 2, 6, 11, "east")
    # étable : grande ouverture, stalles, foin
    g.vide(rect(16, 9, 17, 9), 1, 3)
    g.put("spruce_trapdoor", 15, 2, 10, facing="south", open="true"); g.put("spruce_trapdoor", 18, 2, 10, facing="south", open="true")
    for x in (14, 15, 18, 19):
        g.put("spruce_fence", x, 1, 6)
    g.fill("hay_block", 18, 1, 4, 19, 1, 4); g.put("hay_block", 19, 2, 4); g.put("water_cauldron", 14, 1, 8, level="3")
    g.put("hay_block", 14, 1, 4)
    _meubles(g, 3, 4, 12, 8, 1, rng, 0, False)
    for x, c in ((8, 0), (10, 1), (11, 2)):
        _lit(g, COL[(c + rng.randrange(8)) % 8], x, 1, 4)
    g.put("chest", 9, 1, 4, facing="south")
    g.put("barrel", 12, 1, 8, facing="up")
    return g.v


def ferme(st, rng):
    """Une cour fermée, la maison à gauche, une grande grange à droite, potager et fumier."""
    g = Bat((24, 20, 20), st, clear=False)
    g.pose("coarse_dirt", rect(1, 12, 22, 18) | rect(9, 3, 11, 12), 0)
    for x, z in rect(1, 12, 22, 18) | rect(9, 3, 11, 12):
        if rng.random() < .45:
            g.put(rng.choice(["dirt_path", "gravel", "grass_block"]), x, 0, z)
    # maison d'un étage sous comble habité
    E = rect(2, 3, 8, 11)
    _sol(g, E); g.vide(ronge(E), 1, 3)
    _pierre(g, E, 1, 2, rng, coin="cobblestone"); _pans(g, E, 3, 3, 3)
    g.pose("sol", ronge(E), 4)
    _deux_pans(g, E, 5, "z", 2); g.pose("cadre", bord(E), 4)
    g.vide(rect(4, 4, 6, 10), 5, 7)
    _porte(g, 5, 11, linteau="mur")
    for x in (3, 7):
        _fen(g, x, 2, 11, h=1)
    _fen(g, 5, 6, 11, fleurs=rng.choice(FLEURS))
    for z in (5, 8):
        _fen(g, 2, 2, z, "west", 1)
    _cheminee(g, 8, 8, 14, "west")
    for y in range(1, 5):
        g.put("ladder", 6, y, 4, facing="south")
    g.vide({(6, 4)}, 5, 6)
    _meubles(g, 3, 4, 7, 10, 1, rng, 0, False)
    for z in (6, 8):
        _lit(g, rng.choice(COL), 4, 5, z)
    g.put("chest", 6, 5, 9, facing="west")
    # grange : bardage sombre, toit brisé, porte charretière, fenil
    G = rect(12, 3, 20, 13)
    _pierre(g, G, 0, 1, rng, coin="cobblestone"); g.pose("coarse_dirt", ronge(G), 0); g.vide(ronge(G), 1, 5)
    _pans(g, G, 2, 5, 4, "dark_oak_planks" if st["toit"] != "dark_oak" else "spruce_planks", "stripped_spruce_log")
    R = rect(12, 3 - LONG, 20, 13 + LONG)
    pig = "dark_oak_planks" if st["toit"] != "dark_oak" else "spruce_planks"
    g.toit(dilate(R), 6, 2, clip=dilate(G), murs=G, n=3, pignon=pig)
    g.toit(ronge(dilate(R), 3), 12, 1, clip=dilate(G) & rect(14, 0, 18, 20), murs=rect(14, 3, 18, 13), pignon=pig)
    g.vide(rect(15, 13, 17, 13), 1, 4)
    g.fill("stripped_spruce_log", 14, 1, 13, 14, 5, 13); g.fill("stripped_spruce_log", 18, 1, 13, 18, 5, 13); g.fill("stripped_spruce_log", 14, 5, 13, 18, 5, 13, axis="x")
    for x in (13, 19):
        g.fill("spruce_trapdoor", x, 1, 14, x, 4, 14, facing="south", open="true")
    g.fill("vitre", 16, 8, 13, 16, 9, 13)
    F = rect(13, 4, 19, 7)                       # fenil et son échelle
    g.pose("spruce_planks", F, 5)
    for y in range(1, 6):
        g.put("ladder", 13, y, 7, facing="south")
    g.fill("spruce_planks", 13, 1, 6, 13, 4, 6); g.vide({(13, 7)}, 6, 7)
    for x, z, h in ((15, 4, 2), (16, 4, 3), (17, 4, 2), (18, 5, 1), (16, 5, 1)):
        g.fill("hay_block", x, 6, z, x, 5 + h, z)
    for x in (15, 17, 19):
        g.fill("spruce_fence", x, 1, 4, x, 1, 5)
    g.put("hay_block", 14, 1, 4); g.put("hay_block", 18, 1, 4); g.put("barrel", 19, 1, 12, facing="up"); g.put("barrel", 19, 1, 11, facing="up")
    # cour : clôture ouverte sur la rue, potager, puits, charrette
    C = {(x, z) for x, z in bord(rect(1, 3, 22, 18)) if z > 11 and not (9 <= x <= 12 and z == 18)}
    g.pose("spruce_fence", C - dilate(G), 1)
    _bout_de_jardin(g, rect(2, 14, 6, 17), rng, rng.choice(["carrots", "potatoes", "wheat"]))
    g.fill("water", 4, 0, 14, 4, 0, 17); g.fill("air", 4, 1, 14, 4, 1, 17)
    g.fill("podzol", 10, 0, 4, 11, 0, 5); g.fill("mud", 10, 1, 4, 11, 1, 4)
    g.fill("spruce_slab", 18, 1, 16, 20, 1, 17, type="top"); g.fill("hay_block", 19, 2, 16, 20, 2, 17); g.put("spruce_fence", 17, 1, 16)
    return g.v


# --- aisés ----------------------------------------------------------------------------------
def pierre(st, rng):
    """Toute en pierre, pignons à redents, petites ouvertures."""
    g = Bat((13, 21, 13), st, clear=False)
    E = rect(2, 2, 10, 10)
    choix = rng.choice([PIERRES, ["stone_bricks", "stone_bricks", "andesite", "tuff"], ["cobblestone", "cobblestone", "stone", "mossy_cobblestone", "andesite"]])
    for f in (0, 1):
        _sol(g, E, 4 * f); g.vide(ronge(E), 4 * f + 1, 4 * f + 3)
    _pierre(g, E, 0, 8, rng, choix); g.pose("polished_andesite", bord(E), 4)
    g.pose("plafond", ronge(E), 8)
    R = rect(2, 2 - LONG, 10, 10 + LONG)
    g.toit(dilate(R), 9, 1, clip=rect(1, 3, 11, 9), murs=rect(1, 3, 11, 9), pignon=None)
    for z in (2, 10):                            # redents
        for x in range(2, 11):
            h = 10 + min(x - 1, 11 - x)
            for y in range(9, h + 1):
                g.put(rng.choice(choix), x, y, z)
            if x != 6:
                g.put("stone_brick_slab", x, h + 1, z)
        g.fill("polished_andesite", 6, 15, z, 6, 16, z)
        g.fill("vitre", 6, 11, z, 6, 12, z)
    _porte(g, 6, 10)
    g.fill("polished_andesite", 5, 1, 10, 5, 3, 10); g.fill("polished_andesite", 7, 1, 10, 7, 3, 10); g.put("chiseled_stone_bricks", 6, 3, 10)
    for y, xs in ((2, (3, 9)), (6, (4, 8))):
        for x in xs:
            _fen(g, x, y, 10, fleurs=rng.choice(FLEURS) if y == 6 else None)
    for z in (4, 7):
        for y in (2, 6):
            _fen(g, 10, y, z, "east", volets=False), _fen(g, 2, y, z + 1, "west", volets=False)
    _montee(g, 9, 3, 0, 4, 7)
    _meubles(g, 3, 3, 9, 9, 1, rng, 0, False); _meubles(g, 3, 3, 9, 9, 5, rng, 1, True)
    _cheminee(g, 2, 6, 15, "east", bloc="stone_bricks")
    for x in (4, 8):
        g.put("potted_" + rng.choice(FLEURS), x, 1, 11)
    return g.v


def etroite(st, rng):
    """Maison de ville de 5 de large, trois étages qui avancent sur la rue, pignon pointu et poulie."""
    g = Bat((9, 26, 18), st, clear=False)
    E = rect(2, 3, 6, 12)
    enduit = rng.choice(["yellow_terracotta", "white_terracotta", "orange_terracotta", "light_gray_terracotta", "red_terracotta", st["mur"]])
    for f in range(3):
        F = rect(2, 3, 6, 12 + f)
        g.pose("sol", F, 4 * f); g.vide(ronge(F), 4 * f + 1, 4 * f + 3)
        if f:
            _pans(g, F, 4 * f + 1, 4 * f + 3, 2, enduit)
            for x in (3, 5):
                _fen(g, x, 4 * f + 2, 12 + f, volets=False)
            g.put("spruce_trapdoor", 4, 4 * f + 1, 13 + f, facing="south", half="top", open="false")
            g.put("potted_" + rng.choice(FLEURS), 4, 4 * f + 2, 13 + f)
            for x in (2, 6):   # corbeaux sous l'avancée
                g.put("spruce_stairs", x, 4 * f - 1, 12 + f, facing="north", half="top")
        else:
            _pierre(g, F, 0, 3, rng); g.pose("sol", ronge(F), 0)
    for f in range(3):
        for z in (5, 9):
            _fen(g, 2, 4 * f + 2, z, "west", volets=False), _fen(g, 6, 4 * f + 2, z + 1, "east", volets=False)
    F = rect(2, 3, 6, 14)
    g.pose("cadre", bord(F), 12, axis="x") if st["cadre"].endswith(("log", "wood")) else g.pose("cadre", bord(F), 12)
    g.pose("plafond", ronge(F), 12)
    _deux_pans(g, F, 13, "z", 2, pignon=enduit)
    g.fill("vitre", 4, 14, 14, 4, 15, 14)
    g.fill("stripped_spruce_log", 4, 18, 14, 4, 18, 16, axis="z"); g.put("chain", 4, 17, 16); g.put("chain", 4, 16, 16); g.put("barrel", 4, 15, 16, facing="up")
    _porte(g, 4, 12, linteau="polished_andesite")
    for x in (3, 5):
        g.put("vitre", x, 2, 12)
    g.put("lumiere", 5, 3, 13, hanging="true")
    for y in range(1, 9):
        g.put("ladder", 5, y, 4, facing="south")
    g.vide({(5, 4)}, 9, 10)
    _meubles(g, 3, 4, 5, 11, 1, rng, 0, False)
    for f in (1, 2):
        y = 4 * f + 1
        _lit(g, rng.choice(COL), 3, y, 4)
        if f == 2:
            _lit(g, rng.choice(COL), 3, y, 7)
        g.put("chest", 3, y, 11, facing="east"); g.put("bookshelf", 5, y, 11 + f - 1)
        g.hang(4, y + 2, 8, 0)
    return g.v


def en_l(st, rng):
    """Deux ailes en équerre autour d'un jardin, galerie de bois à l'étage."""
    g = Bat((17, 19, 18), st, clear=False)
    A, B = rect(2, 2, 14, 8), rect(2, 2, 8, 14)
    E = A | B
    _sol(g, E); g.vide(ronge(E), 1, 3); g.pose("sol", E, 4); g.vide(ronge(E), 5, 7)
    _pierre(g, E, 1, 3, rng); _pans(g, E, 5, 7, 3)
    g.pose("cadre", bord(E), 8); g.pose("plafond", ronge(E), 8)
    _equerre(g, A, B, 9)
    _porte(g, 11, 8, linteau="polished_andesite")
    # galerie
    Ga = rect(9, 9, 14, 10)
    g.pose("spruce_planks", Ga, 4)
    g.pose("spruce_fence", {p for p in Ga if p[1] == 10 or p[0] == 14}, 5)
    for x in (9, 14):
        g.fill("spruce_log", x, 1, 10, x, 3, 10)
    for x in (9, 14):
        g.fill("spruce_fence", x, 5, 10, x, 7, 10)
    g.pose(slab(st["toit"]), rect(9, 9, 15, 11), 8, type="bottom")
    g.vide({(11, 8)}, 5, 6); g.door(11, 5, 8); g.put("mur", 11, 7, 8)
    for x, y, z, f in ((13, 2, 8, "south"), (4, 2, 14, "south"), (6, 2, 14, "south"), (5, 6, 14, "south"), (13, 6, 8, "south"),
                       (14, 2, 5, "east"), (14, 6, 5, "east"), (8, 6, 12, "east"), (8, 2, 12, "east"),
                       (2, 2, 5, "west"), (2, 6, 10, "west"), (5, 2, 2, "north"), (11, 6, 2, "north")):
        _fen(g, x, y, z, f, fleurs=rng.choice(FLEURS) if z == 14 else None)
    _montee(g, 13, 3, 0, 4, 7)
    _meubles(g, 3, 8, 7, 13, 1, rng, 0, False)
    g.put("bookshelf", 3, 1, 3); g.put("loom", 4, 1, 3, facing="south"); g.put("crafting_table", 5, 1, 3)
    for x, z in ((3, 3), (5, 3), (3, 11)):
        _lit(g, rng.choice(COL), x, 5, z)
    g.put("chest", 4, 5, 3, facing="south"); g.fill("bookshelf", 7, 5, 13, 7, 6, 13)
    g.hang(5, 3, 6, 0); g.hang(5, 7, 7, 0)
    _cheminee(g, 2, 11, 14, "east")
    # jardin clos dans l'angle, allée jusqu'à la porte
    g.pose("chemin", rect(11, 9, 11, 16), 0)
    _bout_de_jardin(g, rect(13, 12, 14, 14), rng); _bout_de_jardin(g, rect(9, 12, 9, 14), rng, "fleurs")
    g.pose("spruce_fence", {(x, 15) for x in range(9, 16) if x != 11} | {(15, z) for z in range(9, 16)}, 1)
    return g.v


METIERS = [("Boulangerie", ["hay_block", "composter", "smoker"], ("bread", 12, "wheat", 20)), ("Forge", ["anvil", "blast_furnace", "grindstone"], ("iron_ingot", 10, "coal", 16)),
           ("Drapier", ["red_wool", "blue_wool", "loom"], ("white_wool", 16, "string", 12)), ("Potier", ["decorated_pot", "terracotta", "decorated_pot"], ("clay_ball", 20, "brick", 16)),
           ("Apothicaire", ["brewing_stand", "potted_red_mushroom", "bookshelf"], ("glass_bottle", 8, "sweet_berries", 12)), ("Primeur", ["melon", "pumpkin", "composter"], ("carrot", 16, "apple", 12))]


def boutique(st, rng):
    """Rez-de-chaussée ouvert sur la rue par deux arcades, auvent rayé, oriel au-dessus de la porte."""
    g = Bat((13, 22, 16), st, clear=False)
    nom, etal, stock = rng.choice(METIERS)
    E, F = rect(2, 2, 10, 10), rect(2, 2, 10, 11)
    _sol(g, E); g.vide(ronge(E), 1, 3); _pierre(g, E, 0, 3, rng, ["stone_bricks", "stone_bricks", "andesite"])
    g.pose("sol", ronge(E), 0); g.pose("sol", F, 4); g.vide(ronge(F), 5, 7); _pans(g, F, 5, 7, 2)
    g.pose("cadre", bord(F), 8); g.pose("plafond", ronge(F), 8)
    haut = _deux_pans(g, F, 9, "x", 1)
    _lucarne(g, 4, 11, 10, 2), _lucarne(g, 8, 11, 10, 2)
    # arcades et étals
    for x0, sg in ((3, 0), (8, 1)):
        g.vide(rect(x0, 10, x0 + 1, 10), 2, 3)
        g.put("stone_brick_stairs", x0, 3, 10, facing="west", half="top"); g.put("stone_brick_stairs", x0 + 1, 3, 10, facing="east", half="top")
        g.fill("spruce_planks", x0, 1, 10, x0 + 1, 1, 10)
        g.put(etal[sg], x0, 2, 10); g.put(etal[sg], x0 + 1, 2, 10)
        g.put("barrel", x0, 1, 12, facing="up")
    _porte(g, 6, 10, linteau="chiseled_stone_bricks")
    a, b = rng.sample(["red", "blue", "green", "yellow", "orange"], 2)
    for x in range(2, 11):
        g.put((a if x % 2 else "white") + "_wool", x, 3, 12); g.put((a if x % 2 else "white") + "_carpet", x, 4, 12)
        if x in (2, 10):
            g.fill("spruce_fence", x, 1, 13, x, 2, 13); g.put((a if x % 2 else "white") + "_wool", x, 3, 13)
        else:
            g.put((a if x % 2 else "white") + "_wool", x, 3, 13)
    g.fill("air", 6, 3, 12, 6, 3, 12)
    # oriel
    O = rect(5, 12, 7, 12)
    g.pose("spruce_planks", O, 4); g.pose("vitre", O, 5, 7); g.pose("cadre", {(5, 12), (7, 12)}, 5, 7); g.pose("toit_plein", O, 8); g.vide({(6, 11)}, 5, 7)
    g.put("mur", 6, 5, 12)
    g.put("oak_wall_sign", 7, 3, 11, facing="south"); g.v.entites[7, 3, 11] = entites.panneau(nom)
    for x in (3, 9):
        _fen(g, x, 6, 11, fleurs=rng.choice(FLEURS))
    for z in (4, 8):
        _fen(g, 2, 6, z, "west"), _fen(g, 10, 6, z, "east"), _fen(g, 2, 2, z, "west", volets=False)
    # boutique
    for x in range(3, 8):
        g.put("spruce_stairs", x, 1, 6, facing="north", half="top")
    g.put("lectern", 4, 1, 6, facing="south"); g.put(etal[2], 3, 1, 3); g.fill("barrel", 5, 1, 3, 6, 2, 3, facing="south"); g.put("chest", 4, 1, 3, facing="south")
    g.v.entites[4, 1, 3] = entites.coffre((stock[0], stock[1]), (stock[2], stock[3]), ("emerald", 4))
    _montee(g, 9, 3, 0, 4, 7)
    _meubles(g, 3, 3, 9, 10, 5, rng, 1, True)
    g.hang(6, 3, 8, 0)
    _cheminee(g, 2, 6, haut + 1, "east", 5)
    return g.v


# --- riche ----------------------------------------------------------------------------------
def tourelle(st, rng):
    """Maison de notable : corps en pierre et pans de bois, tourelle d'angle ronde avec l'escalier, flèche."""
    g = Bat((19, 27, 16), st, clear=False)
    E = rect(2, 2, 13, 10)
    tx, tz = 13, 10
    T = disque(tx, tz, 2.3)
    for f in (0, 1):
        _sol(g, E, 4 * f); g.vide(ronge(E), 4 * f + 1, 4 * f + 3)
    _pierre(g, E, 0, 3, rng, ["stone_bricks", "stone_bricks", "andesite", "stone"]); g.pose("sol", ronge(E), 0)
    _pans(g, E, 5, 7, 2 if rng.random() < .5 else 3)
    g.pose("cadre", bord(E), 8); g.pose("plafond", ronge(E), 8)
    haut = _deux_pans(g, E, 9, "x", 1)
    _lucarne(g, 5, 10, 10, 2); _lucarne(g, 9, 10, 10, 2)
    # tourelle
    g.pose("base", T, 0); g.vide(ronge(T), 1, 15)
    for x, z in bord(T):
        for y in range(1, 15):
            g.put("chiseled_stone_bricks" if y in (4, 14) else rng.choice(["stone_bricks", "stone_bricks", "andesite", "stone"]), x, y, z)
    g.colimacon(tx, tz, 0, 4, "stone_brick", "stripped_spruce_log", repart=True)
    g.colimacon(tx, tz, 4, 8, "stone_brick", "stripped_spruce_log", repart=True)
    g.vide({(tx - 2, tz - 1)}, 1, 2); g.vide({(tx - 2, tz - 1)}, 5, 6)
    for a, b in ((2, 0), (0, 2), (-2, 0), (0, -2)):
        for y in (3, 7, 10):
            if (tx + a, tz + b) not in ronge(E) and (y > 9 or a > 0 or b > 0):
                g.fill("vitre", tx + a, y, tz + b, tx + a, y + (1 if y > 9 else 0), tz + b)
    g.pose("plafond", ronge(T), 14)
    for i, r in enumerate((3.1, 2.6, 2.3, 2.3, 1.6, 1.6, 1, 1, .4, .4)):
        C = disque(tx, tz, r) if r > .5 else {(tx, tz)}
        g.pose("toit_plein", bord(C) if r > 1.2 else C, 15 + i)
    g.put("lightning_rod", tx, 25, tz)
    # façade : perron, porte encadrée, blason, fenêtres doubles fleuries
    _porte(g, 7, 10)
    for x in (6, 8):
        g.fill("polished_andesite", x, 1, 10, x, 3, 10)
    g.put("chiseled_stone_bricks", 7, 3, 10); g.put(rng.choice(["red", "blue", "green"]) + "_wall_banner", 7, 7, 11, facing="south")
    g.pose(slab(st["toit"]), rect(5, 11, 9, 12), 4)
    for x in (5, 9):
        g.fill("spruce_fence", x, 1, 12, x, 3, 12)
    for x in (3, 4):
        g.fill("vitre", x, 2, 10, x, 3, 10)
    for x in (4, 10):
        _fen(g, x, 6, 10, fleurs=rng.choice(FLEURS))
    for x in (4, 8, 11):
        _fen(g, x, 6, 2, "north"), _fen(g, x, 2, 2, "north", volets=False)
    for y in (2, 6):
        _fen(g, 2, y, 4, "west"), _fen(g, 13, y, 5, "east")
    _cheminee(g, 2, 7, haut + 1, "east", bloc="stone_bricks")
    _meubles(g, 3, 3, 11, 9, 1, rng, 0, False)
    g.fill("bookshelf", 9, 1, 3, 10, 2, 3); g.fill("tapis", 6, 1, 7, 8, 1, 8)
    y = 5
    c = rng.choice(COL)
    for x, z in ((3, 3), (4, 3), (8, 3)):
        _lit(g, c, x, y, z)
    g.fill("mur", 6, y, 3, 6, y + 2, 6)
    g.put("chest", 5, y, 3, facing="south"); g.put("chest", 9, y, 3, facing="south"); g.fill("bookshelf", 11, y, 3, 11, y + 1, 4)
    g.fill(c + "_carpet", 8, y, 6, 9, y, 7); g.put("dark_oak_slab", 4, y, 8, type="top"); g.put("lectern", 3, y, 8, facing="east")
    g.hang(5, 3, 6, 0); g.hang(9, 7, 6, 0)
    return g.v


MODELES = {"chaumiere": (chaumiere, 0, "Chaumière"), "longere": (longere, 0, "Longère"), "ferme": (ferme, 0, "Ferme avec grange"),
           "pierre": (pierre, 1, "Maison en pierre"), "en_l": (en_l, 1, "Maison en L"), "etroite": (etroite, 1, "Maison de ville étroite"),
           "boutique": (boutique, 1, "Maison-boutique"), "tourelle": (tourelle, 2, "Maison à tourelle")}


MOTS = (("chaumiere", r"chaumiere|chaume"), ("longere", r"longere"), ("ferme", r"ferme|grange"), ("tourelle", r"tourelle|notable"),
        ("boutique", r"maison.{0,4}boutique"), ("etroite", r"etroite|(3|trois) etages|maison de ville"), ("en_l", r"en l\b|equerre"), ("pierre", r"en pierre"))
# couvertures possibles quand la ville n'impose pas les siennes
TOITS = {"longere": ["spruce", "dark_oak"], "ferme": ["spruce", "dark_oak"], "pierre": ["deepslate_tile"], "en_l": ["brick", "dark_oak", "mangrove"],
         "etroite": ["brick", "deepslate_tile", "dark_oak"], "boutique": ["brick", "spruce", "deepslate_tile"], "tourelle": ["deepslate_tile", "brick"]}


def cherche(texte):
    """Modèle nommé dans une phrase sans accents, ou None."""
    return next((m for m, r in MOTS if re.search(r, texte)), None)


def gen(modele, style="medieval", rng=None):
    rng = rng or random.Random(0)
    st = _style(style)
    if st["toit"] == "dark_oak" and modele in TOITS:
        t = rng.choice(TOITS[modele])
        st["toit"], st["toit_plein"] = t, t + ("s" if t in ("brick", "deepslate_tile") else "_planks")
    v = MODELES[modele][0](st, rng)
    entites.garnir(v, "maison", rng.randrange(1 << 30))
    return v
