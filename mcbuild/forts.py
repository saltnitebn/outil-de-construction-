"""Châteaux reconstruits pour eux-mêmes : Neuschwanstein et Burg Eltz (appelés par batisses.DEDIEES).

corps() élève un logis à étages sur une emprise quelconque (tourelles d'angle comprises : ce sont des alcôves
des pièces) ; chaque château ne partage que cette mécanique, jamais son plan ni sa silhouette.
"""
import math
import random

from .chateau import chambres, puits, salle_du_trone, tour_etages
from .formes import SENS, V4, Bat, bord, dilate, disque, rect, ronge
from .styles import STYLES, slab, stairs

ROCHE = ("stone", "andesite", "stone", "mossy_cobblestone", "cobblestone", "tuff")


def _rocher(g, sommet, pente=3, graine=0):
    """sommet : {(x, z): hauteur}. Falaises irrégulières autour, terre-plein plein dessous."""
    X, _, Z = g.v.size
    h, front = dict(sommet), list(sommet)
    rng = random.Random(graine)
    bruit = {(a, b): rng.random() for a in range(X // 4 + 2) for b in range(Z // 4 + 2)}
    while front:
        suite = []
        for x, z in front:
            for a, b in V4:
                p = (x + a, z + b)
                if 0 <= p[0] < X and 0 <= p[1] < Z:
                    q = h[x, z] - 1 - int(pente * bruit[p[0] // 4, p[1] // 4] + ((x * 7 + z * 13) % 3 == 0))
                    if q > 0 and q > h.get(p, 0) and p not in sommet:
                        h[p] = q; suite.append(p)
        front = suite
    for x in range(X):
        for z in range(Z):
            y1 = h.get((x, z), 0)
            for y in range(0, y1 + 1):
                haut = y == y1 and (x, z) not in sommet
                b = "grass_block" if y == 0 else "moss_block" if haut and (x * 5 + z * 3) % 7 < 3 else ROCHE[(x * 3 + y * 5 + z * 7 + (x * z) % 5) % 6]
                g.put(b, x, y, z)
    return h


def _libre(g, x, y, z):
    b = g.get(x, y, z)
    return b is None or b.name == "air"


def _baies(g, E, y, cadre=None, pas=5, k="vitre", h=2, large=(1, 3)):
    """Fenêtres jumelées, encadrées, sur les pans droits qui donnent dehors."""
    B0 = bord(E)
    for x, z in B0:
        for a, b in V4:
            if (x + a, z + b) in E or (x - a, z - b) not in E or not _libre(g, x + a, y, z + b):
                continue
            u = (x if b else z) % pas
            if (x + b, z + a) in B0 and (x - b, z - a) in B0:
                if u in large:
                    g.fill(k, x, y, z, x, y + h - 1, z)
                if cadre and u in range(large[0], large[-1] + 1):
                    g.put(cadre, x, y + h, z); g.put(cadre, x, y - 1, z)
                    if u not in large:
                        g.fill(cadre, x, y, z, x, y + h - 1, z)


def _flanc(g, E, y, k):
    """Corbeaux sous un débord : escaliers renversés tout autour de E."""
    for x, z in dilate(E) - E:
        for a, b in V4:
            if (x - a, z - b) in E and _libre(g, x, y, z):
                g.put(stairs(k), x, y, z, facing=SENS[(-a, -b)], half="top")
                break


def _pan_de_bois(g, E, y0, y1, bois, hourdis, pas=4):
    """Colombage : sablières, poteaux, écharpes une travée sur deux."""
    B0 = bord(E)
    axe = lambda x, z: "x" if (x + 1, z) in B0 or (x - 1, z) in B0 else "z"
    for x, z in B0:
        u = x + z
        for y in range(y0, y1 + 1):
            t = (y - y0) % 5
            if t == 0:
                g.put(bois, x, y, z, axis=axe(x, z))
            elif u % pas == 0 or (u // pas) % 3 == 0 and u % pas == (t - 1 if t < 4 else 3):
                g.put(bois, x, y, z)
            else:
                g.put(hourdis, x, y, z)


def _chapeau(g, cx, cz, r, y, h, pointe=True):
    g.fleche(cx, cz, r, y, h)
    if pointe:
        g.put("lightning_rod", cx, y + h, cz)


def _lucarne(g, x, z, y, a, b, mur="mur"):
    """Petite lucarne dont la fenêtre regarde vers (a, b)."""
    for d in (-1, 0, 1):
        for q in range(0, 3):
            g.fill(mur, x + d * b - a * q, y, z + d * a - b * q, x + d * b - a * q, y + 1, z + d * a - b * q)
    g.fill("vitre", x, y, z, x, y + 1, z)
    for q in range(-1, 4):
        for d in (-1, 1):
            f = SENS[(-d * abs(b), -d * abs(a))]
            g.put(stairs(g.st["toit"]), x + d * abs(b) - a * q, y + 2, z + d * abs(a) - b * q, facing=f)
        g.put("toit_plein", x - a * q, y + 2, z - b * q) if q >= 0 else None
        g.put(slab(g.st["toit"]), x - a * q, y + 3, z - b * q)


def _cuisine(g, x0, z0, x1, z1, y):
    for i, k in enumerate(("furnace", "smoker", "barrel", "crafting_table", "cauldron")):
        if x0 + i < x1 - 3:
            g.put(k, x0 + i, y, z0, **({"facing": "south"} if i < 2 else {}))
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2 + 1
    for x in range(cx - 2, cx + 3):
        g.put("dark_oak_slab", x, y, cz, type="top")
        g.put(stairs(g.st["banc"]), x, y, cz + 1, facing="south"); g.put(stairs(g.st["banc"]), x, y, cz - 1, facing="north")
    g.put("candle", cx, y + 1, cz, candles="3", lit="true")


def _porte(g, x, y, z, a, b, larg=1, k="colonne"):
    """Porte dans un mur dont le dehors est vers (a, b) ; y : première case d'air."""
    t = larg // 2 + 1
    for d in range(-t, t + 1):
        for h in range(4):
            g.put(k, x + d * abs(b), y + h, z + d * abs(a))
    if larg == 1:
        g.door(x, y, z, facing=SENS[(a, b)])
    else:
        for d in range(-t + 1, t):
            g.fill("air", x + d * abs(b), y, z + d * abs(a), x + d * abs(b), y + 2, z + d * abs(a))
    for q in (1, 2):
        g.fill("air", x - a * q, y, z - b * q, x - a * q, y + 1, z - b * q)


def _rampe(g, cx, z0, S, w, base, sol, arches=False):
    """Descend plein sud de S à 0, un bloc tous les deux pas ; parapets. Rend le premier z au sol."""
    z = z0
    for i in range(2 * S):
        y = S - (i + 1) // 2
        for x in range(cx - w - 1, cx + w + 2):
            bordure = abs(x - cx) == w + 1
            for yy in range(0, y + 1):
                a = arches and i % 8 not in (0, 1) and yy < y - 2 - (i % 8 in (2, 7)) and yy >= 1
                g.put("air" if a else base if bordure or yy < y else sol, x, yy, z)
            g.vide({(x, z)}, y + 1, y + 4)
            if bordure:
                g.put(base, x, y + 1, z)
        z += 1
    return z


# --- Neuschwanstein ---------------------------------------------------------------------------
def neuschwanstein(rng=None):
    """Tout en longueur sur sa crête : porterie rouge à pignon à redents et deux tourelles, cour basse, tour carrée,
    cour haute entre la Kemenate et la maison des Chevaliers, puis le Palas de cinq étages, sa salle du trône
    double hauteur, la salle des Chanteurs au sommet et la grande tour d'escalier (65 m au vrai)."""
    rng = rng or random.Random(1)
    st = {**STYLES["baroque"], "mur": "calcite", "base": "polished_diorite", "cadre": "smooth_quartz", "accent": "smooth_quartz",
          "colonne": "quartz_pillar", "sol": "spruce_planks", "sol2": "stripped_oak_wood", "plafond": "oak_planks", "chemin": "andesite",
          "porte": "dark_oak_door", "pierre": "stone_brick", "vitre": "glass_pane", "coiffe": "fleche"}
    X, Z = 55, 98
    g = Bat((X, 88, Z), st)
    B, H = 5, 9                                   # cour basse, cour haute
    N, S_ = rect(17, 6, 31, 21), rect(19, 22, 33, 40)            # les deux corps du Palas, légèrement décalés
    kem, chev = rect(10, 45, 18, 61), rect(36, 45, 43, 58)       # Kemenate, maison des Chevaliers
    porterie = rect(16, 76, 38, 84)
    haute = rect(18, 41, 36, 64)
    basse = rect(16, 65, 38, 84)
    som = {}
    for p in dilate(N | S_ | kem | chev | haute | rect(32, 24, 42, 34) | rect(12, 18, 19, 27) | rect(33, 56, 43, 66), 1):
        som[p] = H
    for p in dilate(basse | rect(12, 74, 42, 84), 1):
        som.setdefault(p, B)
    _rocher(g, som, 3, 4)
    for x, z in haute:
        g.put("polished_andesite" if (x + z) % 5 else "andesite", x, H, z)
    for x, z in basse:
        g.put(("andesite", "stone_bricks", "andesite", "cobblestone")[(x * 3 + z * 5) % 4], x, B, z)

    # -- Palas
    P = N | S_
    niv = [H + 5 * i for i in range(6)]
    ega = H + 25                                  # égout du toit
    for E in (N, S_):
        g.murs(E, H + 1, ega); g.vide(ronge(E), H + 1, ega)
        for y in niv:
            g.pose("sol", ronge(E), y)
    g.pose("base", bord(P), H + 1, H + 2)
    for y in niv[1:]:
        g.pose("cadre", bord(P), y)
    g.vide(rect(18, 7, 30, 20), niv[3] + 1, niv[5] - 1)          # salle du trône sur deux niveaux
    for x, z in bord(P):                           # chaînes d'angle
        if (x, z) in ((17, 6), (31, 6), (17, 21), (33, 22), (19, 40), (33, 40)):
            g.fill("cadre", x, H + 1, z, x, ega, z)
    for y in niv[:-1]:
        _baies(g, P, y + 2, "cadre", 5 if y < niv[3] else 4)
    _flanc(g, P, ega, "quartz")
    for E, (z0, z1), x0, x1 in ((N, (6, 21), 17, 31), (S_, (22, 40), 19, 33)):
        g.toit(rect(x0 - 1, z0 - 20, x1 + 1, z1 + 20), ega + 1, 2, clip=E | dilate(E) - P, murs=E)
        for z in range(z0 + 4, z1 - 2, 6):
            for a, x in ((-1, x0 + 1), (1, x1 - 1)):
                _lucarne(g, x, z, ega + 3, a, 0)
        for z in ((z0 + 2,) if E is N else (z1 - 5,)):
            g.fill("bricks", (x0 + x1) // 2 + 3, ega + 5, z, (x0 + x1) // 2 + 3, ega + 17, z)
    # pignon sur la cour : perron, portail, fresques, rose et tourelles d'angle ; pignon nord : loggia à deux étages
    for px, pz in ((19, 40), (33, 40), (17, 6), (31, 6)):
        for i in range(3):
            g.pose("cadre", disque(px, pz, .4 + .6 * i) - ronge(P), ega - 8 + i)
        q = disque(px, pz, 1.8)
        g.pose("mur", q - ronge(P), ega - 5, ega + 6); g.pose("cadre", (dilate(q) & disque(px, pz, 2.6)) - ronge(P), ega + 7)
        for a, b in V4:
            g.put("vitre", px + 2 * a, ega + 4, pz + 2 * b) if (px + 2 * a, pz + 2 * b) in q else None
        _chapeau(g, px, pz, 2.7, ega + 8, 10)
    for zz, m in ((40, 26), (6, 24)):
        for y, r in ((ega + 3, 4), (ega + 8, 1)):
            for d in range(-r, r + 1):
                if d % 2 == 0:
                    g.fill("vitre2", m + d, y, zz, m + d, y + 2, zz)
                    g.put("cadre", m + d, y + 3, zz)
    for m, c in ((22, ("yellow_terracotta", "light_blue_terracotta", "red_terracotta")), (30, ("light_blue_terracotta", "yellow_terracotta", "white_concrete"))):
        g.fill("gold_block", m - 1, H + 11, 40, m + 1, H + 18, 40)   # les deux fresques de la cour
        g.fill(c[0], m - 1, H + 12, 40, m + 1, H + 17, 40)
        g.fill(c[1], m, H + 12, 40, m, H + 15, 40); g.put(c[2], m, H + 16, 40); g.put(c[2], m - 1, H + 14, 40)
    for y in (niv[3], niv[4]):                      # loggia du pignon nord
        g.fill("cadre", 20, y, 4, 28, y, 5)
        for x in range(20, 29):
            if x % 2 == 0:
                g.fill("colonne", x, y + 1, 4, x, y + 3, 4)
            else:
                g.put("quartz_slab", x, y + 1, 4)
            g.put("cadre", x, y + 4, 4)
        g.fill("cadre", 20, y + 4, 5, 28, y + 4, 5)
        g.fill("quartz_slab", 20, y + 5, 4, 28, y + 5, 5) if y == niv[4] else None
    for i, w in enumerate((1, 2, 3)):
        g.fill("cadre", 24 + i - 1, niv[3] - 1 - i, 5, 24 + 3 - i, niv[3] - 1 - i, 5)
    _porte(g, 24, niv[3] + 1, 6, 0, -1, 1, "cadre")
    _porte(g, 26, H + 1, 40, 0, 1, 3, "cadre")
    g.fill("cadre", 24, H + 5, 41, 28, H + 5, 41); g.fill("red_wall_banner", 23, H + 3, 41, 23, H + 3, 41, facing="south")
    g.put("red_wall_banner", 29, H + 3, 41, facing="south")
    # passages entre les deux corps, à chaque étage
    for y in niv[:4]:
        for d in (-1, 0, 1):
            g.fill("air", 25 + d, y + 1, 21, 25 + d, y + 3, 22)
            g.pose("sol", {(25 + d, 21), (25 + d, 22)}, y)
    # grande tour d'escalier, à l'angle des deux corps, et sa petite sœur au sud-ouest
    tour_etages(g, 38, 29, 4, 50, "fleche", True, niv[:5], [(-1, 0, y) for y in niv[:5]] + [(0, 1, H)], y0=H)
    top = H + 50
    g.pose("cadre", disque(38, 29, 5) - disque(38, 29, 4), top - 1)
    g.pose("stone_brick_wall", bord(disque(38, 29, 5)), top)
    for q in range(8):                              # couronne de colonnettes sous la flèche
        a = math.radians(45 * q)
        g.fill("colonne", round(38 + 4 * math.cos(a)), top + 1, round(29 + 4 * math.sin(a)), round(38 + 4 * math.cos(a)), top + 3, round(29 + 4 * math.sin(a)))
    g.pose("mur", rect(34, 28, 34, 30), H, ega)
    for y in niv[:5]:
        g.fill("air", 32, y + 1, 29, 35, y + 2, 29); g.fill("sol", 32, y, 29, 35, y, 29)
    tour_etages(g, 15, 22, 3, 36, "fleche", True, niv[:3], [(1, 0, y) for y in niv[:3]], y0=H)

    # -- intérieurs du Palas
    y = H + 1
    g.fill("tapis", 26, y, 23, 26, y, 39)
    for z in range(26, 38, 4):
        for x in (22, 30):
            g.fill("colonne", x, y, z, x, y + 3, z)
        g.hang(26, y + 3, z)
    _cuisine(g, 18, 7, 30, 18, y); g.hang(24, y + 3, 14)
    chambres(g, ronge(N), niv[1] + 1, rng, 0); chambres(g, ronge(S_), niv[1] + 1, rng, 1)
    chambres(g, ronge(N), niv[2] + 1, rng, 2)
    y = niv[2] + 1                                   # bibliothèque et salon d'Adoration
    for x in list(range(20, 24)) + list(range(28, 32)):
        for z in (26, 32, 36):
            g.fill("bookshelf", x, y, z, x, y + 2, z)
    g.put("lectern", 26, y, 34, facing="south"); g.fill("blue_carpet", 25, y, 24, 27, y, 32); g.hang(26, y + 3, 29)
    old = dict(g.st)
    g.st.update(colonne="lapis_block", sol="polished_blackstone", sol2="yellow_terracotta")
    salle_du_trone(g, 18, 7, 30, 20, niv[3] + 1, 9)
    g.st.update(old)
    g.fill("gold_block", 18, niv[4], 7, 18, niv[4], 20); g.fill("gold_block", 30, niv[4], 7, 30, niv[4], 20)
    chambres(g, ronge(S_), niv[3] + 1, rng, 3)
    y = niv[4] + 1                                   # salle des Chanteurs
    g.pose("sol2", rect(20, 23, 32, 39), y - 1); g.pose("spruce_planks", rect(20, 23, 32, 25), y)
    for x in range(21, 32, 2):
        g.put("note_block", x, y + 1, 23)
    g.fill("red_wool", 20, y + 1, 23, 20, y + 3, 23); g.fill("red_wool", 32, y + 1, 23, 32, y + 3, 23)
    for z in range(31, 38, 2):
        for x in list(range(21, 25)) + list(range(28, 32)):
            g.put(stairs(st["banc"]), x, y, z, facing="south")
    g.fill("tapis", 26, y, 26, 26, y, 38)
    for z in (27, 32, 37):
        g.hang(23, y + 3, z); g.hang(29, y + 3, z)

    # -- Kemenate (ouest) et maison des Chevaliers (est)
    for E, n, coiffe_h, cote in ((kem, 3, 2, 1), (chev, 3, 2, -1)):
        (x0, z0), (x1, z1) = min(E), max(E)
        h1 = H + 5 * n
        nv = [H + 5 * i for i in range(n)]
        g.murs(E, H + 1, h1); g.vide(ronge(E), H + 1, h1); g.pose("base", bord(E), H + 1, H + 1)
        for y in nv + [h1]:
            g.pose("sol", ronge(E), y)
        for y in nv[1:] + [h1]:
            g.pose("cadre", bord(E), y)
        for y in nv:
            _baies(g, E, y + 2, "cadre", 4, large=(1, 2))
        for a, b in zip(nv, nv[1:]):
            g.colimacon(x1 - 2 if cote > 0 else x0 + 2, z0 + 3, a, b, "stone_brick")
        g.toit(rect(x0 - 1, z0 - 12, x1 + 1, z1 + 12), h1 + 1, 2, clip=dilate(E), murs=E)
        for z in range(z0 + 4, z1 - 2, 5):
            _lucarne(g, x1 - 1 if cote > 0 else x0 + 1, z, h1 + 3, cote, 0)
        px = x1 if cote > 0 else x0
        _porte(g, px, H + 1, z0 + 8, cote, 0, 1, "cadre")
        _cuisine(g, x0 + 1, z0 + 6, x1 - 1, z1 - 1, H + 1) if cote < 0 else chambres(g, ronge(E), H + 1, rng, 4)
        for i, y in enumerate(nv[1:]):
            chambres(g, ronge(E), y + 1, rng, 5 + i); g.hang((x0 + x1) // 2, y + 4, z1 - 4)
    q = disque(10, 53, 2.6)                          # oriel rond de la Kemenate, vers le ravin
    E = q - ronge(kem)
    g.pose("base", E, 1, H); g.pose("mur", bord(q) - kem, H + 1, H + 18)
    for y in range(H + 3, H + 15, 5):
        g.fill("vitre", 7, y, 53, 7, y + 1, 53)
    _chapeau(g, 10, 53, 3.6, H + 19, 10)

    # -- tour carrée, entre les deux cours
    tour_etages(g, 38, 62, 4, 38, "creneaux", False, [H], [(-1, 0, H)], y0=H)
    t = H + 38
    for a in (-4, 4):                               # échauguettes aux angles du belvédère
        for b in (-4, 4):
            q = disque(38 + a, 62 + b, 1)
            for i in range(3):
                g.pose("cadre", {(38 + a, 62 + b)} if i == 0 else q - rect(35, 59, 41, 65), t - 5 + i)
            g.pose("mur", q - rect(35, 59, 41, 65), t - 2, t + 3); _chapeau(g, 38 + a, 62 + b, 2, t + 4, 5)
    for y in (H + 14, H + 26):
        g.pose("cadre", bord(rect(34, 58, 42, 66)), y)
    for y in (H + 17, H + 29):                      # baies triples du haut
        for d in (-2, 0, 2):
            for a in (-4, 4):
                for x, zz in ((38 + d, 62 + a), (38 + a, 62 + d)):
                    g.fill("vitre", x, y, zz, x, y + 3, zz); g.put("cadre", x, y + 4, zz)
    for y in range(H + 10, top - 4, 10):
        g.pose("cadre", bord(disque(38, 29, 4)) - P, y)

    # -- escalier entre les cours, murs et galerie de la cour basse
    for i in range(H - B):
        z = 64 - 0 + i
        g.fill("cadre", 21, B, z, 33, H - i, z); g.vide(rect(21, z, 33, z), H - i + 1, H - i + 5)
    for x in list(range(18, 21)) + [34]:
        g.fill("base", x, B, 64, x, H + 1, 64)
    for x in (18, 19, 20):
        g.put("stone_brick_wall", x, H + 2, 64)
    g.fill("mur", 15, B - 2, 65, 15, B + 6, 76); g.fill("base", 15, B - 3, 65, 15, B + 1, 76)
    for z in range(65, 77):
        g.put("mur", 15, B + 7, z) if z % 2 else None
    for z in range(62, 66):
        g.fill("mur", 17, H, z, 17, H + 2, z)
    g.fill("mur", 39, B - 2, 67, 39, B + 8, 76); g.fill("base", 39, B - 3, 67, 39, B + 1, 76)   # galerie couverte à arcades
    for z in range(67, 76):
        if z % 3 == 1:
            g.fill("colonne", 36, B + 1, z, 36, B + 4, z)
        g.put("cadre", 36, B + 5, z); g.fill("plafond", 37, B + 5, z, 38, B + 5, z)
        for i, x in enumerate((35, 36, 37, 38)):
            g.put(stairs(st["toit"]), x, B + 6 + i, z, facing="east") if i < 3 else g.put("toit_plein", x, B + 8, z)
        if z % 3 == 0:
            g.fill("vitre", 39, B + 2, z, 39, B + 3, z)
    for x, z in ((20, 71), (32, 72)):
        g.put("oak_leaves", x, B + 1, z, persistent="true")
    puits(g, 21, 70, B)
    puits(g, 31, 56, H)

    # -- porterie rouge, pignon à redents, deux tourelles rondes
    E = porterie
    b1 = B + 12
    g.murs(E, B + 1, b1, "bricks"); g.vide(ronge(E), B + 1, b1)
    g.pose("smooth_sandstone", bord(E), B + 1, B + 2)
    for y in (B, B + 6, b1):
        g.pose("sol", ronge(E), y)
    for y in (B + 6, b1):
        g.pose("smooth_sandstone", bord(E), y)
    for x, z in ((16, 76), (38, 76), (16, 84), (38, 84)):
        g.fill("smooth_sandstone", x, B + 1, z, x, b1, z)
    g.st["vitre"] = "glass_pane"
    _baies(g, E, B + 8, "smooth_sandstone", 4, large=(1, 2), h=3)
    for x in (22, 32):                             # murs de la voûte ; écuries et corps de garde
        g.fill("bricks", x, B + 1, 77, x, B + 5, 83)
        g.fill("air", x, B + 1, 80, x, B + 2, 80)
    g.pose("polished_andesite", rect(23, 76, 31, 84), B)
    for z in (76, 84):
        g.fill("smooth_sandstone", 23, B + 1, z, 31, B + 6, z)
        g.vide(rect(25, z, 29, z), B + 1, B + 4); g.vide(rect(26, z, 28, z), B + 5, B + 5)
    g.fill("iron_bars", 25, B + 5, 84, 29, B + 5, 84)
    g.put("blue_wall_banner", 24, B + 4, 85, facing="south"); g.put("blue_wall_banner", 30, B + 4, 85, facing="south")
    g.fill("light_blue_terracotta", 26, B + 8, 84, 28, B + 9, 84); g.fill("gold_block", 27, B + 8, 84, 27, B + 10, 84)
    for i, x in enumerate(range(17, 21)):
        g.put("hay_block", x, B + 1, 77) if i % 2 else g.put("barrel", x, B + 1, 77)
    for z in (79, 82):
        g.fill("oak_fence", 17, B + 1, z, 19, B + 1, z)
    g.lit("blue", 36, B + 1, 82); g.put("chest", 35, B + 1, 77, facing="south"); g.put("lantern", 36, B + 1, 77)
    for x in (18, 27, 36):
        g.hang(x, B + 5, 80); g.hang(x, b1 - 1, 80)
    g.colimacon(34, 78, B, B + 6, "stone_brick")
    chambres(g, ronge(E), B + 7, rng, 2)
    g.fill("smooth_sandstone", 22, b1, 84, 32, b1, 84)
    g.toit(rect(16 - 14, 75, 38 + 14, 85), b1 + 1, 1, clip=dilate(E), murs=E)
    for zz in (76, 84):
        for i in range(7):
            g.fill("bricks" if zz == 84 else "smooth_sandstone", 21 + i, b1 + 1 + 2 * i, zz, 33 - i, b1 + 2 + 2 * i, zz)
            for x in (21 + i, 33 - i):
                g.put("smooth_sandstone", x, b1 + 2 + 2 * i, zz); g.put("smooth_sandstone_slab", x, b1 + 3 + 2 * i, zz)
        for x in (25, 27, 29):
            g.fill("vitre", x, b1 + 3, zz, x, b1 + 5, zz)
        g.fill("vitre", 27, b1 + 8, zz, 27, b1 + 9, zz)
    g.toit(rect(21, 76 - 15, 33, 84 + 15), b1 + 1, 2, clip=rect(21, 77, 33, 83), murs=rect(21, 60, 33, 99), pignon=None)
    for px in (15, 39):
        tour_etages(g, px, 81, 3, 20, "creneaux", True, [B, B + 6], [(1 if px < 20 else -1, 0, B + 6)], y0=B)
        for x, z in bord(disque(px, 81, 3)):
            for y in range(B + 1, B + 20):
                if g.get(x, y, z) is not None and g.get(x, y, z).name in ("calcite", "polished_diorite"):
                    g.put("bricks" if y % 6 and y > B + 2 else "smooth_sandstone", x, y, z)
    z = _rampe(g, 27, 85, B, 2, "stone_bricks", "andesite")
    # la rampe commence au ras de la porte : bannières au-dessus
    g.pose("chemin", rect(25, z, 29, Z - 1), 0)
    g.patine("mur", [("polished_diorite", .06)], 3)
    g.patine("bricks", [("granite", .07)], 5)
    g.v.info = {"entree": 27}
    return g.v


# --- Burg Eltz ---------------------------------------------------------------------------------
def eltz(rng=None):
    """Couronne serrée de maisons hautes autour d'une cour minuscule, sur un rocher : Platteltz en moellons,
    Rübenach, Rodendorf, Kempenich, chacune à sa hauteur, étages hauts à pans de bois, huit tours, pont en rampe."""
    rng = rng or random.Random(1)
    st = {**STYLES["medieval"], "mur": "stone", "base": "cobblestone", "cadre": "stripped_dark_oak_log", "toit": "deepslate_tile",
          "toit_plein": "deepslate_tiles", "colonne": "polished_andesite", "accent": "stone_bricks", "pierre": "stone_brick", "chemin": "cobblestone",
          "sol": "spruce_planks", "sol2": "dark_oak_planks", "plafond": "spruce_planks", "coiffe": "fleche"}
    X, Z, S = 53, 70, 8
    g = Bat((X, 84, Z), st)
    dx = 2
    R = lambda a, b, c, d: rect(a + dx, b, c + dx, d)
    D = lambda a, b, r: disque(a + dx, b, r)
    # emprise, tourelles (x, z, r, surélévation, flèche), étages de pierre, étages de bois, mur, hourdis, axe du toit, porte (x, z, a, b)
    M = [
        dict(n="rodendorf", E=R(15, 6, 32, 17), T=[(15, 7, 3, 7, 11), (32, 7, 3, 3, 9)], p=6, b=1, mur="calcite", h="calcite", axe="x", d=(25, 17, 0, 1)),
        dict(n="rubenach", E=R(9, 18, 19, 29), T=[(9, 19, 3, 6, 10)], p=4, b=2, mur="cobblestone", h="calcite", axe="z", d=(19, 25, 1, 0)),
        dict(n="kempenich", E=R(29, 18, 39, 31), T=[(39, 19, 2.6, 3, 8), (40, 27, 3, 8, 11), (29, 20, 2, 5, 9)], p=3, b=2, mur="smooth_sandstone", h="smooth_sandstone", axe="z", d=(29, 25, -1, 0)),
        dict(n="platteltz", E=R(11, 30, 20, 39), T=[(12, 39, 2.6, -9, 7)], p=8, b=0, mur="stone", h=None, axe="4", d=(20, 35, 1, 0)),
        dict(n="petit", E=R(28, 32, 37, 40), T=[(37, 40, 3, 4, 9)], p=2, b=2, mur="stone_bricks", h="calcite", axe="x", d=(28, 36, -1, 0)),
        dict(n="porte", E=R(21, 33, 27, 39), T=[], p=2, b=1, mur="stone", h="calcite", axe="z", d=None),
    ]
    for m in M:
        m["F"] = set(m["E"])
        for a, b, r, *_ in m["T"]:
            m["F"] |= D(a, b, r)
    libre = set()
    for m in M:                                    # les emprises se touchent sans se recouvrir
        m["F"] -= libre
        libre |= m["F"]
    cour = R(20, 18, 28, 32) - libre
    som = {p: S for p in dilate(libre | cour, 2)}
    _rocher(g, som, 3, 9)
    for x, z in dilate(libre | cour, 2) - libre:
        g.put(("cobblestone", "andesite", "mossy_cobblestone", "cobblestone", "stone")[(x * 3 + z * 7) % 5], x, S, z)
    # gros œuvre
    for m in M:
        F, n = m["F"], m["p"] + m["b"]
        m["niv"] = [S + 5 * i for i in range(n)]
        m["ht"] = S + 5 * n
        hp = S + 5 * m["p"]
        g.murs(F, S + 1, m["ht"], m["mur"]); g.vide(ronge(F), S + 1, m["ht"])
        g.pose("base", bord(F), S + 1, S + 2)
        for y in m["niv"] + [m["ht"]]:
            g.pose("sol", ronge(F), y)
        if m["b"]:
            _pan_de_bois(g, F, hp, m["ht"], "stripped_dark_oak_log", m["h"])
        elif m["axe"] == "4":
            for x, z in bord(m["E"]):               # chaînes d'angle du donjon roman
                if (x - dx, z) in ((11, 30), (20, 30), (20, 39)):
                    for y in range(S + 1, m["ht"]):
                        g.put("stone_bricks" if y % 2 else "polished_andesite", x, y, z)
    # débords à pans de bois au-dessus du vide, là où rien ne gêne
    for m in M:
        if not m["b"]:
            continue
        hp = S + 5 * m["p"]
        for x, z in dilate(m["E"]) - m["F"]:
            if all(_libre(g, x, y, z) for y in range(hp - 1, m["ht"] + 1)) and (x, z) not in libre:
                m.setdefault("J", set()).add((x, z))
        J = m.get("J", set())
        for x, z in J:
            v = [(a, b) for a, b in V4 if (x + a, z + b) in m["F"]]
            if v:
                g.put("dark_oak_stairs", x, hp - 1, z, facing=SENS[v[0]], half="top")
        G = m["F"] | J
        if J:
            _pan_de_bois(g, G, hp, m["ht"], "stripped_dark_oak_log", m["h"])
            for x, z in bord(m["F"]) - bord(G):
                g.fill("air", x, hp + 1, z, x, m["ht"] - 1, z)
                for y in range(hp, m["ht"] + 1, 5):
                    g.put("sol", x, y, z)
        m["G"] = G
    for m in M:
        for i, y in enumerate(m["niv"]):
            bois = i >= m["p"]
            _baies(g, m.get("G", m["F"]) if bois else m["F"], y + 2, None if bois else "polished_andesite" if m["mur"] != "calcite" else "red_terracotta",
                   4 if m["axe"] != "4" else 5, large=(1, 2) if m["axe"] != "4" else (2,), h=2)
        for a, b, r, *_ in m["T"]:                 # les tourelles ont leurs propres fenêtres
            for y in m["niv"]:
                for p, q in V4:
                    x, z = a + dx + p * round(r), b + q * round(r)
                    if (x, z) in bord(m["F"]) and _libre(g, x + p, y + 2, z + q):
                        g.fill("vitre", x, y + 2, z, x, y + 3, z)
    # toits raides, puis tourelles qui les dépassent
    for m in M:
        (x0, z0), (x1, z1) = min(m["E"]), max(m["E"])
        G, y = m.get("G", m["F"]), m["ht"] + 1
        L = rect(x0 - 1, z0 - 1, x1 + 1, z1 + 1)
        autres = set()
        for o in M:
            if o is not m and o["ht"] >= m["ht"]:
                autres |= o["F"]
        g.toit(L, y, 2, clip=L - autres, pignon=None)
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        if m["axe"] == "x":
            for x in range(x0 + 5, x1 - 3, 5):
                for b, z in ((1, z1 - 1), (-1, z0 + 1)):
                    _lucarne(g, x, z, y + 2, 0, b, m["h"] or "mur")
        elif m["axe"] == "z":
            for z in range(z0 + 5, z1 - 3, 5):
                for a, x in ((1, x1 - 1), (-1, x0 + 1)):
                    if (x + 2 * a, z) not in autres:
                        _lucarne(g, x, z, y + 2, a, 0, m["h"] or "mur")
        g.fill("bricks", cx + 2, y + 4, cz, cx + 2, y + min(x1 - x0, z1 - z0) + 2, cz)
    for m in M:
        for a, b, r, sur, fl in m["T"]:
            q = D(a, b, r)
            t = m["ht"] + sur
            y0 = m["ht"] - 4 if sur > 0 else t
            if sur > 0:
                g.murs(q, m["ht"], t, m["h"] or m["mur"]); g.vide(ronge(q), m["ht"] + 1, t)
                for x, z in bord(q):                # étage haut de la tour en pans de bois
                    if (x + z) % 2:
                        g.fill("stripped_dark_oak_log", x, m["ht"], z, x, t, z)
                    g.put("stripped_dark_oak_log", x, t, z, axis="x")
                for p, s in V4:
                    g.fill("vitre", a + dx + p * round(r), t - 2, b + s * round(r), a + dx + p * round(r), t - 1, b + s * round(r))
            else:                                    # tourelle plus basse que son logis : le toit s'y adosse
                g.vide(q - m["E"], t + 1, m["ht"])
                g.pose("toit_plein", q - m["E"], t); g.pose(m["mur"], bord(m["E"]) & q, t, m["ht"])
            if sur > 0:
                _chapeau(g, a + dx, b, r + 1.3, t + 1, fl)
            else:
                for i in range(fl):
                    g.pose("toit_plein", D(a, b, (r + 1.2) * (1 - i / fl)) - m["E"], t + 1 + i)
    p4 = M[3]                                        # échauguettes du donjon
    for a, b in ((11, 30), (20, 39)):
        q = D(a, b, 1.6)
        for i in range(3):
            g.pose("stone_bricks", D(a, b, .5 * i + .2) - ronge(p4["E"]) if i else {(a + dx, b)}, p4["ht"] - 6 + i)
        g.pose("mur", q - ronge(p4["E"]), p4["ht"] - 3, p4["ht"] + 3); g.put("vitre", a + dx + (1 if a > 15 else -1) * 2, p4["ht"] + 1, b)
        _chapeau(g, a + dx, b, 2.6, p4["ht"] + 4, 7)

    # portail : passage voûté sous la chapelle, oriel au-dessus
    m = M[5]
    g.vide(R(22, 32, 26, 40) & m["F"], S + 1, S + 4)
    for z in (33, 39):
        g.fill("stone_bricks", 21 + dx, S + 1, z, 27 + dx, S + 4, z)
        g.vide(R(23, z, 25, z), S + 1, S + 3); g.put("air", 24 + dx, S + 4, z)
    g.pose("cobblestone", R(22, 33, 26, 39), S)
    g.fill("iron_bars", 23 + dx, S + 4, 40, 25 + dx, S + 4, 40)
    for y, k in ((S + 5, "stone_bricks"), (S + 6, "smooth_sandstone"), (S + 9, "smooth_sandstone")):
        g.fill(k, 22 + dx, y, 40, 26 + dx, y, 41 if y > S + 5 else 40)
    for x in range(22, 27):
        g.fill("yellow_stained_glass_pane" if x % 2 else "red_stained_glass_pane", x + dx, S + 7, 41, x + dx, S + 8, 41)
        g.fill("air", x + dx, S + 7, 40, x + dx, S + 8, 40); g.fill("air", x + dx, S + 7, 39, x + dx, S + 8, 39)
        g.put("deepslate_tile_stairs", x + dx, S + 10, 41, facing="north"); g.put("toit_plein", x + dx, S + 10, 40)
    g.fill("smooth_sandstone", 22 + dx, S + 6, 40, 22 + dx, S + 9, 41); g.fill("smooth_sandstone", 26 + dx, S + 6, 40, 26 + dx, S + 9, 41)

    # portes, escaliers à vis, communication avec la chapelle
    for m in M:
        (x0, z0), (x1, z1) = min(m["E"]), max(m["E"])
        if m["n"] == "porte":
            g.colimacon(x1 - 2, z0 + 2, S + 5, S + 10, "stone_brick")
            continue
        niv = m["niv"]
        if m["n"] == "rodendorf":
            g.vide(ronge(m["F"]), S + 5, S + 9); niv = [S] + niv[2:]     # grande salle double hauteur
        m["vis"] = (x1 - 2, z0 + 2) if m["n"] not in ("kempenich", "petit") else (x1 - 2, z0 + 3)
        for a, b in zip(niv, niv[1:]):
            g.colimacon(*m["vis"], a, b, "stone_brick")
        a, b, p, q = m["d"]
        _porte(g, a + dx, S + 1, b, p, q, 1, "stone_bricks")
        g.fill("air", a + dx + p, S + 1, b + q, a + dx + p, S + 3, b + q)
        g.fill("cobblestone", a + dx + p, S, b + q, a + dx + p, S, b + q)
    for y in (S + 5, S + 10):                        # du donjon à la chapelle
        g.fill("air", 20 + dx, y + 1, 36, 21 + dx, y + 2, 36); g.fill("sol", 20 + dx, y, 36, 21 + dx, y, 36)
        g.fill("air", 27 + dx, y + 1, 37, 28 + dx, y + 2, 37); g.fill("sol", 27 + dx, y, 37, 28 + dx, y, 37)

    # intérieurs
    salle_du_trone(g, 17 + dx, 7, 31 + dx, 16, S + 1, 9)
    for m in M:
        (x0, z0), (x1, z1) = min(m["E"]), max(m["E"])
        for i, y in enumerate(m["niv"]):
            if m["n"] == "porte" or m["n"] == "rodendorf" and i < 2:
                continue
            if i == 0 and m["n"] in ("rubenach", "kempenich"):
                _cuisine(g, x0 + 1, z0 + 1, x1 - 1, z1 - 1, y + 1)
            else:
                chambres(g, ronge(rect(x0, z0, x1, z1)), y + 1, rng, i + ord(m["n"][0]))
            g.hang((x0 + x1) // 2, y + 4, (z0 + z1) // 2 + 1)
    g.put("lectern", 24 + dx, S + 6, 38, facing="north"); g.fill("red_carpet", 24 + dx, S + 6, 36, 24 + dx, S + 6, 37)
    g.hang(24 + dx, S + 9, 37); g.hang(24 + dx, S + 4, 36)
    g.put("chest", 23 + dx, S + 11, 38, facing="north")
    puits(g, 24 + dx, 21, S)
    # parapet du rocher, pont en rampe porté par des arches
    P = dilate(libre | cour, 2)
    for x, z in bord(P):
        if _libre(g, x, S + 1, z):
            g.put("cobblestone", x, S + 1, z)
            g.put("cobblestone_wall", x, S + 2, z) if (x + z) % 3 == 0 else None
    zp = max(z for x, z in P if x == 24 + dx)
    g.vide(R(22, 41, 26, zp), S + 1, S + 4)
    for x, z in R(22, 40, 26, zp):
        g.put("cobblestone", x, S, z)
    for s in (-3, 3):                                # petits piliers de l'entrée
        g.fill("stone_bricks", 24 + dx + s, S, zp, 24 + dx + s, S + 3, zp); g.put("lantern", 24 + dx + s, S + 4, zp)
    z = _rampe(g, 24 + dx, zp + 1, S, 2, "cobblestone", "andesite", arches=True)
    g.pose("chemin", R(22, z, 26, Z - 1), 0)
    g.patine("stone", [("cobblestone", .22), ("andesite", .16), ("tuff", .08)], 3)
    g.patine("cobblestone", [("stone", .14), ("mossy_cobblestone", .08), ("andesite", .1)], 6)
    g.patine("smooth_sandstone", [("sandstone", .12), ("end_stone", .05)], 7)
    g.v.info = {"entree": 24 + dx}
    return g.v
