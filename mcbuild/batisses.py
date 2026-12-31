"""Bâtisses reconstruites une par une, chacune avec sa silhouette (aucun gabarit commun).

DEDIEES : id de references/batisses.yaml -> constructeur(rng) -> Volume. Façade au sud, taille unique.
"""
import math
import random

from . import forts
from .formes import Bat, bord, dilate, disque, octo, rect, ronge, V4
from .styles import STYLES, stairs


def _st(modele, **kw):
    return {**STYLES[modele], **kw}


# --- Cathédrale de Cologne (1 bloc ≈ 1,6 m) ---------------------------------------------------
def cologne(rng=None):
    """144 m de long, deux tours de 157 m à flèches ajourées, 5 vaisseaux, arcs-boutants, chevet à 7 chapelles."""
    rng = rng or random.Random(1)
    st = _st("gothique", mur="tuff_bricks", base="deepslate_bricks", colonne="polished_tuff", sol="polished_andesite",
             sol2="polished_diorite", plafond="stone_bricks", toit="deepslate_tile", toit_plein="deepslate_tiles",
             pinacle="deepslate_brick_wall", corniche="tuff_brick_stairs", chemin="stone_bricks", lumiere="lantern")
    cx = 30
    za, zt0, zt1, zn, zf = 18, 38, 60, 80, 94
    g = Bat((61, 104, 102), st)
    zc = (zt0 + zt1) // 2
    HB, HN = 11, 27  # voûte des bas-côtés / de la nef
    chap = [(round(cx + 12 * math.cos(math.radians(a))), round(za + 12 * math.sin(math.radians(a))))
            for a in (180, 210, 240, 270, 300, 330, 360)]
    haut = rect(cx - 5, za, cx + 5, zf - 2) | disque(cx, za, 5) | rect(cx - 26, zc - 5, cx + 26, zc + 5)
    choeur = rect(cx - 15, za, cx + 15, zt0) | disque(cx, za, 11)
    for a, b in chap:
        choeur |= octo(a, b, 3)
    bas = choeur | rect(cx - 15, zt0, cx + 15, zn) | rect(cx - 26, zt0, cx + 26, zt1)
    tours = [rect(cx - 19, zn, cx - 5, zf), rect(cx + 5, zn, cx + 19, zf)]
    sol = bas | haut | tours[0] | tours[1]
    g.pose("chemin", rect(2, zf + 1, 58, 101) | dilate(sol, 2), 0)
    for x, z in sol:
        g.put("sol" if (x // 2 + z // 2) % 2 else "sol2", x, 0, z)
    verre = ["blue", "light_blue", "red", "yellow", "purple", "blue"]

    def vitrail(seed):
        def f(d, y):
            c = verre[(seed + y // 2 + abs(d) * 2) % 6] if y % 4 else "gray"
            return c + "_stained_glass_pane"
        return f

    def richter(d, y):  # transept sud : les pixels de Gerhard Richter
        return rng.choice(["red", "yellow", "blue", "green", "orange", "light_blue", "purple", "lime"]) + "_stained_glass_pane"
    # bas-côtés, puis vaisseau haut
    g.murs(bas, 1, HB)
    g.pose("base", bord(bas), 1, 2)
    g.pose("plafond", ronge(bas) - haut, HB)
    g.murs(haut, 1, HN)
    # couverture des bas-côtés : terrasse en pente douce, balustrade au bord
    for x, z in bas - haut:
        g.put("toit_plein", x, HB + 1, z)
    for x, z in bord(bas) - haut:
        g.put("pinacle", x, HB + 2, z)
    # chapelles rayonnantes : petits toits coniques et vitraux
    for i, (a, b) in enumerate(chap):
        g.toit(octo(a, b, 3) - haut, HB + 2, 1)
        g.pinacle(a, b, HB + 6, 2)
        vx, vz = a - cx, b - za
        n = math.hypot(vx, vz)
        for s in (-35, 0, 35):
            t = math.atan2(vz, vx) + math.radians(s)
            x, z = round(a + 3 * math.cos(t)), round(b + 3 * math.sin(t))
            if (x, z) in bord(bas):
                g.fill(vitrail(i)(0, 1), x, 3, z, x, HB - 2, z)
        px, pz = round(cx + 16 * math.cos(math.atan2(vz, vx) + .26)), round(za + 16 * math.sin(math.atan2(vz, vx) + .26))
        if i < 6:
            g.fill("base", px, 1, pz, px, 16, pz)
            g.pinacle(px, pz, 17, 3)
            for q in range(6, 16):  # arcs-boutants rayonnants
                t = math.atan2(vz, vx) + .26
                g.put("colonne", round(cx + q * math.cos(t)), 17 + round((15 - q) * .7), round(za + q * math.sin(t)))
    # travées de 4 : arcades, vitraux, contreforts, doubles arcs-boutants
    def travee(z, sens):
        for s in (-1, 1):
            if z not in range(zt0, zt1 + 1):
                g.fill("base", cx + s * 16, 1, z, cx + s * 17, 13, z)
                g.fill("colonne", cx + s * 16, 14, z, cx + s * 16, 16, z)
                g.pinacle(cx + s * 16, z, 17, 3)
                g.put("pinacle", cx + s * 17, 14, z); g.put("lightning_rod", cx + s * 17, 15, z)
                g.fill("colonne", cx + s * 10, HB + 1, z, cx + s * 10, 20, z)
                g.pinacle(cx + s * 10, z, 21, 2)
                for y0, e in ((13, 0), (18, 1)):
                    for q in range(6, 16):
                        y = y0 + round((15 - q) * .7)
                        g.put("colonne", cx + s * q, y, z)
                        g.put("corniche", cx + s * q, y + 1, z, facing="west" if s > 0 else "east")
            g.fill("colonne", cx + s * 6, HB + 1, z, cx + s * 6, HN, z)
            g.pinacle(cx + s * 6, z, HN + 2, 2)
            g.fill("colonne", cx + s * 5, 1, z, cx + s * 5, HN, z)
            g.fill("colonne", cx + s * 4, 1, z, cx + s * 4, 20, z)
            g.fill("colonne", cx + s * 10, 1, z, cx + s * 10, HB - 1, z)
    for z in list(range(za, zt0 + 1, 4)) + list(range(zt1, zn + 1, 4)):
        travee(z, 0)
    for i, z in enumerate(list(range(za + 2, zt0, 4)) + list(range(zt1 + 2, zn, 4))):
        for s in (-1, 1):
            g.baie("z", cx + s * 15, z, 3, HB - 1, vitrail(i + (s > 0)), 3, "tuff_brick")
            g.baie("z", cx + s * 5, z, 1, 9, "air", 3, "tuff_brick")
            g.baie("z", cx + s * 5, z, HB + 3, HN - 1, vitrail(i * 2 + (s > 0)), 3, "tuff_brick")
            g.fill("pinacle", cx + s * 5, HB + 1, z - 1, cx + s * 5, HB + 1, z + 1)  # triforium
    for x, z in bord(disque(cx, za, 5)):  # abside haute : cinq pans ouverts sur le déambulatoire
        if z < za:
            q = (math.degrees(math.atan2(za - z, x - cx))) / 36
            if abs(q - round(q)) > .22:
                g.fill("air", x, 1, z, x, 8, z)
                g.fill(vitrail(int(q))(0, 1), x, HB + 3, z, x, HN - 2, z)
            else:
                g.fill("colonne", x, 1, z, x, HN, z)
    # transept : croisée ouverte, arcades, façades nord/sud -> est/ouest ici
    g.vide(rect(cx - 25, zc - 4, cx + 25, zc + 4), 1, HN - 1)
    g.vide(rect(cx - 4, za, cx + 4, zf - 3), 1, HN - 1)
    for s in (-1, 1):
        for x in range(cx + s * 9, cx + s * 26, s * 4):
            for zz in (zc - 5, zc + 5):
                g.fill("colonne", x, 1, zz, x, HN, zz)
                g.fill("colonne", x, HB + 1, zz + (1 if zz > zc else -1), x, HN, zz + (1 if zz > zc else -1))
                g.pinacle(x, zz + (1 if zz > zc else -1), HN + 1, 2)
        for x in (cx + s * 11, cx + s * 15, cx + s * 19, cx + s * 23):
            for zz in (zc - 5, zc + 5):
                g.baie("x", zz, x, 1, 9, "air", 3, "tuff_brick")
                g.baie("x", zz, x, HB + 3, HN - 1, vitrail(x), 3, "tuff_brick")
            for zz in (zt0, zt1):
                if abs(x - cx) > 16:
                    g.baie("x", zz, x, 3, HB - 1, vitrail(x), 3, "tuff_brick")
        for zz in (zc - 8, zc + 8):
            g.baie("z", cx + s * 5, zz, 1, 9, "air", 3, "tuff_brick"); g.baie("z", cx + s * 5, zz, HB + 3, HN - 1, vitrail(zz), 3, "tuff_brick")
        for zz in (zc - 5, zc + 5):
            g.baie("x", zz, cx + s * 7, 1, 9, "air", 3, "tuff_brick"); g.baie("x", zz, cx + s * 7, HB + 3, HN - 1, vitrail(zz), 3, "tuff_brick")
        xx = cx + s * 26
        g.baie("z", xx, zc, 13, HN + 2, richter if s > 0 else vitrail(3), 7, "tuff_brick")
        for zz in (zc - 8, zc + 8):
            g.baie("z", xx, zz, 4, 9, vitrail(zz), 3, "tuff_brick")
        for zz in (zt0, zc - 5, zc + 5, zt1):
            h = 32 if abs(zz - zc) == 5 else 14
            g.fill("base", xx + s, 1, zz, xx + s, h - 6, zz); g.fill("colonne", xx, 1, zz, xx, h, zz)
            g.pinacle(xx, zz, h + 1, 4)
        g.baie("z", xx, zc, 1, 6, "air", 5, "tuff_brick")
        for d in (-2, -1, 1, 2):
            g.put("pinacle", xx + s, 8 + 3 - abs(d), zc + d)
        g.fill("base", xx, 1, zc, xx, 5, zc)
        for dz in (-1, 1):
            g.door(xx, 1, zc + dz, "east" if s > 0 else "west")
            g.fill("base", xx, 3, zc + dz, xx, 4, zc + dz)
        g.fill("base", xx, 1, zc - 2, xx, 3, zc - 2); g.fill("base", xx, 1, zc + 2, xx, 3, zc + 2)
    # voûte d'ogives puis grand comble
    for x, z in ronge(haut):
        dn = abs(x - cx) if abs(x - cx) <= 4 else 9
        dt = abs(z - zc) if abs(z - zc) <= 4 else 9
        d = min(dn, dt) if z >= za else round(math.hypot(x - cx, z - za))
        y = HN - (0, 0, 1, 2, 4)[min(d, 4)]
        nerv = (z % 4 == 2 and dt > 4) or (dn > 4 and (x - cx) % 4 == 1)
        g.fill("colonne" if nerv else "plafond", x, y, z, x, HN, z)
    comble = haut | rect(cx - 5, zf - 2, cx + 5, zf + 12) | rect(cx - 40, zc - 5, cx + 40, zc + 5)
    g.toit(dilate(comble), HN + 1, 2, clip=haut | {(x + a, z) for x, z in haut for a in (-1, 1) if z != zc and abs(x + a - cx) < 26 and (abs(x - cx) == 5)}
           | {(x, z + b) for x, z in haut for b in (-1, 1) if abs(z - zc) == 5} | dilate(disque(cx, za, 5)))
    for z in range(za, zf - 2):  # crête du faîtage
        g.put("pinacle", cx, HN + 15, z)
    for x in range(cx - 25, cx + 26):
        g.put("pinacle", x, HN + 15, zc)
    # flèche de croisée
    g.pose("base", bord(octo(cx, zc, 3)), 36, 49)
    for a, b in V4:
        g.fill("light_gray_stained_glass_pane", cx + 3 * a, 43, zc + 3 * b, cx + 3 * a, 48, zc + 3 * b)
        g.pinacle(cx + 4 * a, zc + 4 * b, 43, 6)
    g.pose("pinacle", bord(octo(cx, zc, 4)), 50)
    g.pose("plafond", octo(cx, zc, 3), 50)
    g.fleche(cx, zc, 3, 51, 18)
    g.put("gold_block", cx, 69, zc); g.put("lightning_rod", cx, 70, zc)
    # tours de façade
    for E, s in zip(tours, (-1, 1)):
        x0, x1 = min(E)[0], max(E)[0]
        mx, mz = (x0 + x1) // 2, (zn + zf) // 2
        g.vide(ronge(E), 1, 46)
        g.murs(E, 1, 46)
        g.pose("base", bord(E), 1, 2)
        for y in (18, 33):
            g.pose("sol", ronge(E), y)
        for y in (17, 32, 46):  # cordons
            for x, z in dilate(E) - E:
                g.put("corniche", x, y, z, half="top", facing="east" if x < x0 else "west" if x > x1 else "south" if z < zn else "north")
        for u in (0, 7, 14):  # contreforts à ressauts
            for (x, z, ax, az) in ((x0 + u, zf, 0, 1), (x0 + u, zn, 0, -1), (x0, zn + u, -1, 0), (x1, zn + u, 1, 0)):
                if az == -1 and x in range(cx - 15, cx + 16):
                    yb = HB + 6
                elif ax and (x + ax, z) in haut:
                    yb = HN + 4
                else:
                    yb = 1
                    if u != 7:
                        g.fill("base", x + 2 * ax, 1, z + 2 * az, x + 2 * ax, 15, z + 2 * az)
                        g.pinacle(x + 2 * ax, z + 2 * az, 16, 3)
                g.fill("colonne", x + ax, yb, z + az, x + ax, 44, z + az)
                g.fill("colonne", x, 1, z, x, 46, z)
                g.pinacle(x + ax, z + az, 47, 4 if u != 7 else 2)
        for u in (3, 11):  # hautes baies jumelles, trois étages
            u += 1 if u == 3 else -1
            for y0, y1 in ((4, 15), (20, 30), (35, 44)):
                k = vitrail(u + y0) if y0 < 30 else "deepslate_brick_wall"
                g.baie("x", zf, x0 + u, y0, y1, k, 5, "tuff_brick")
                if y0 > 30:
                    g.baie("x", zn, x0 + u, y0, y1, k, 5, "tuff_brick")
                    g.baie("z", cx + s * 5, zn + u, y0, y1, k, 5, "tuff_brick")
                g.baie("z", cx + s * 19, zn + u, y0, y1, k, 5, "tuff_brick")
                g.fill("colonne", x0 + u, y0, zf, x0 + u, y1 - 2, zf)
                g.fill("colonne", cx + s * 19, y0, zn + u, cx + s * 19, y1 - 2, zn + u)
        # étage octogonal, clochetons d'angle, flèche ajourée
        g.pose("sol", E, 46)
        oc = octo(mx, mz, 6)
        g.murs(oc, 47, 62)
        g.pose("pinacle", bord(E) - oc, 47)
        for a, b in V4:
            g.baie("x" if b else "z", mz + 6 * b if b else mx + 6 * a, mx if b else mz, 49, 60, "iron_bars", 3, "tuff_brick")
        for a in (-1, 1):
            for b in (-1, 1):
                g.fill("iron_bars", mx + 5 * a, 50, mz + 4 * b, mx + 5 * a, 58, mz + 4 * b)
                p = octo(mx + 6 * a, mz + 6 * b, 1)
                g.pose("colonne", p, 47, 55)
                g.fleche(mx + 6 * a, mz + 6 * b, 1.4, 56, 7, "base")
                g.pinacle(mx + 6 * a, mz + 6 * b, 63, 1)
        g.pose("sol", ronge(oc), 62)
        g.pose("pinacle", bord(dilate(oc)), 62)
        for a, b in V4:
            g.pinacle(mx + 7 * a, mz + 7 * b, 63, 2)
        g.fleche(mx, mz, 6, 63, 36, "colonne", ajour=True)
        g.fill("base", mx - 1, 98, mz, mx + 1, 98, mz); g.fill("base", mx, 98, mz - 1, mx, 98, mz + 1)
        g.put("pinacle", mx, 99, mz); g.put("lightning_rod", mx, 100, mz)
        # escalier jusqu'au beffroi, grosse cloche
        ex, ez = cx + s * 16, zn + 3
        for y0, y1 in ((0, 18), (18, 33), (33, 46)):
            g.colimacon(ex, ez, y0, y1, "tuff_brick")
        g.fill("dark_oak_log", mx - 3, 43, mz + 3, mx + 3, 43, mz + 3, axis="x")
        g.put("bell", mx, 42, mz + 3, attachment="ceiling"); g.put("bell", mx - 2, 42, mz + 3, attachment="ceiling")
        g.baie("z", cx + s * 5, mz, 1, 10, "air", 5, "tuff_brick")   # tour ouverte sur la nef
        g.baie("x", zn, cx + s * 12, 1, 9, "air", 3, "tuff_brick")
        g.hang(mx, 17, mz, 5)
    # grande façade : portail profond, gâble, verrière, pignon
    zz = zf - 2
    g.fill("mur", cx - 4, 1, zz, cx + 4, HN + 3, zz)
    g.baie("x", zz, cx, 15, HN + 2, vitrail(5), 7, "tuff_brick")
    g.fill("colonne", cx, 15, zz, cx, HN - 2, zz)
    g.fill("colonne", cx - 4, 1, zf - 1, cx - 4, 13, zf); g.fill("colonne", cx + 4, 1, zf - 1, cx + 4, 13, zf)
    g.baie("x", zz, cx, 1, 9, "chiseled_tuff_bricks", 7, "tuff_brick")
    for d in (-1, 1):
        g.fill("air", cx + d, 1, zz, cx + d, 2, zz); g.door(cx + d, 1, zz)
        g.fill("oxidized_cut_copper", cx + d, 3, zz, cx + d, 5, zz)
    g.fill("colonne", cx, 1, zz, cx, 6, zz)
    for i in range(6):  # gâble du portail
        for d in (-1, 1):
            g.put("tuff_brick_stairs", cx + d * (5 - i) if i < 5 else cx, 10 + i, zf, facing="east" if d < 0 else "west")
    g.fill("mur", cx - 3, 10, zf - 1, cx + 3, 11, zf - 1); g.fill("mur", cx - 1, 12, zf - 1, cx + 1, 13, zf - 1)
    g.pinacle(cx, zf, 16, 2)
    for a in range(-3, 4, 2):
        g.fill("light_gray_stained_glass_pane", cx + a, HN + 5, zz, cx + a, HN + 11 - 2 * abs(a), zz)
    # intérieur
    for z in range(zt1 + 1, zn + 4, 2):
        for d in (2, 3):
            for s in (-1, 1):
                g.put("dark_oak_stairs", cx + s * d, 1, z, facing="south")
    g.fill("tapis", cx, 1, za + 3, cx, 1, zz - 1)
    for z in range(za + 9, zt0 - 1):  # stalles
        for s, f in ((-1, "west"), (1, "east")):
            g.put("dark_oak_stairs", cx + s * 3, 1, z, facing=f)
            g.put("dark_oak_planks" if z % 2 else "bookshelf", cx + s * 4, 1, z); g.put("dark_oak_fence", cx + s * 4, 2, z)
    g.fill("polished_blackstone", cx - 2, 1, za + 3, cx + 2, 1, za + 3)
    g.fill("polished_blackstone", cx - 1, 1, za + 2, cx + 1, 1, za + 2)
    for d in (-2, 2):
        g.put("white_candle", cx + d, 2, za + 3, candles="4", lit="true")
    g.fill("gold_block", cx - 1, 1, za - 2, cx + 1, 3, za - 1)  # châsse des Rois mages
    g.fill("raw_gold_block", cx, 2, za - 1, cx, 2, za - 1); g.fill("gold_block", cx, 4, za - 2, cx, 4, za - 1)
    for d in (-2, 2):
        g.put("lantern", cx + d, 1, za - 1)
    for z in list(range(zt1 + 4, zn, 8)) + [za + 12]:
        g.hang(cx, HN - 1, z, 9)
    for z in list(range(za + 4, zn, 8)):
        for s in (-1, 1):
            g.hang(cx + s * 8, HB - 1, z, 2)
    for i, (a, b) in enumerate(chap):  # autels des chapelles
        g.put("chiseled_quartz_block", a, 1, b); g.put("candle", a, 2, b, candles="3", lit="true")
        g.put("lantern", a, HB - 1, b, hanging="true")
    for s in (-1, 1):
        g.hang(cx + s * 16, HN - 1, zc, 8)
        g.put("lectern", cx + s * 3, 1, zt1 - 2, facing="south")
    g.patine("mur", [("stone_bricks", .28), ("deepslate_bricks", .2), ("tuff", .07)])
    g.patine("colonne", [("deepslate_bricks", .22), ("stone_bricks", .2)], 2)
    return g.v


# --- Église en bois debout de Borgund (1 m ≈ 1,7 bloc) ------------------------------------------
def borgund(rng=None):
    """Toits en cascade : galerie, bas-côtés, haute nef à pignons, clocheton ; têtes de dragon ; chœur et abside."""
    st = _st("nordique", mur="dark_oak_planks", base="cobblestone", cadre="dark_oak_log", toit="spruce",
             toit_plein="spruce_planks", sol="spruce_planks", plafond="spruce_planks", pinacle="dark_oak_fence",
             vitre="dark_oak_trapdoor")
    cx = 17
    g = Bat((35, 52, 54), st)
    nef = rect(cx - 6, 21, cx + 6, 41)
    coeur = rect(cx - 3, 25, cx + 3, 37)
    ch = rect(cx - 3, 11, cx + 3, 21)
    ab = disque(cx, 10, 3)
    corps = nef | ch | ab
    gal = dilate(corps, 2)
    g.pose("grass_block", rect(0, 0, 34, 53), 0)
    g.pose("base", dilate(gal), 0)
    g.pose("sol", gal, 1)
    g.pose("base", bord(dilate(gal)), 0)
    # galerie (svalgang) : bardage bas, arcades ouvertes, appentis
    ext = bord(gal)
    g.pose("mur", ext, 2, 3)
    for x, z in ext:
        coin = sum((x + a, z + b) not in gal for a, b in V4) > 1
        k = "cadre" if coin or (x + z) % 3 == 0 else "pinacle"
        g.fill(k, x, 4, z, x, 5, z)
    g.toit(dilate(gal), 6, 1, n=4, pignon=None, creux=False)
    # murs de la nef basse, du chœur, de l'abside
    g.murs(nef, 2, 12); g.murs(ch | ab, 2, 11)
    for x, z in ((cx - 6, 21), (cx + 6, 21), (cx - 6, 41), (cx + 6, 41), (cx - 3, 11), (cx + 3, 11)):
        g.fill("cadre", x, 2, z, x, 12, z)
    g.vide(rect(cx - 2, 11, cx + 2, 21), 2, 10); g.vide(ronge(ab), 2, 9)
    g.toit(dilate(nef), 12, 1, n=4, pignon=None, creux=False)
    # haute nef sur ses mâts
    g.murs(coeur, 14, 21)
    for x in (cx - 3, cx + 3):
        for z in range(25, 38, 3):
            g.fill("cadre", x, 2, z, x, 21, z)
        for z in (26, 29, 32, 35):  # croix de Saint-André
            g.put("spruce_stairs", x, 12, z, facing="north"); g.put("spruce_stairs", x, 12, z + 1, facing="south")
            g.put("spruce_stairs", x, 13, z, facing="north", half="top"); g.put("spruce_stairs", x, 13, z + 1, facing="south", half="top")
            g.put("yellow_stained_glass_pane", x, 18, z); g.put("yellow_stained_glass_pane", x, 18, z + 1)
    for z in (25, 37):
        g.fill("cadre", cx, 2, z, cx, 2, z) if z == 25 else None
        for x in (cx - 1, cx + 1):
            g.fill("yellow_stained_glass_pane", x, 17, z, x, 18, z)
    g.vide({(cx, 25)}, 2, 2)
    haut = g.toit(dilate(rect(cx - 3, 0, cx + 3, 60)), 22, 2, clip=rect(cx - 4, 24, cx + 4, 38), pignon="mur")
    for z in (24, 38):  # pignons en retrait : planches de rive
        for i in range(4):
            for y in (22 + 2 * i, 23 + 2 * i):
                for x in range(cx - 3 + i, cx + 4 - i):
                    g.put("air", x, y, z)
                    g.put("mur", x, y, z + (1 if z == 24 else -1))
        g.put("yellow_stained_glass_pane", cx, 25, z + (1 if z == 24 else -1))
    # chœur : son propre pignon ; abside : cône et tourelle ronde
    g.toit(dilate(rect(cx - 3, -10, cx + 3, 40)), 12, 2, clip=rect(cx - 4, 9, cx + 4, 21) - rect(cx - 6, 21, cx + 6, 41), pignon="mur")
    g.toit(dilate(ab) - rect(cx - 9, 10, cx + 9, 30), 11, 1, n=2, pignon=None, creux=False)
    g.pose("mur", bord(disque(cx, 8, 2)), 11, 15)
    g.fleche(cx, 8, 3, 16, 6)
    g.pinacle(cx, 8, 22, 1)
    # clocheton à trois ressauts à cheval sur le faîtage
    zc = 31
    y = haut - 3
    for r, h in ((2, 4), (1, 3)):
        E = rect(cx - r, zc - r, cx + r, zc + r)
        g.murs(E, y - 2, y + h)
        for a, b in V4:
            g.fill("pinacle", cx + a * r, y + 2, zc + b * r, cx + a * r, y + h - 1, zc + b * r)
        y = g.toit(dilate(E), y + h + 1, 1 if r == 2 else 3, n=2 if r == 2 else 9, pignon=None)
    g.fill("cadre", cx, y, zc, cx, y + 3, zc)
    g.put("bell", cx, haut + 1, zc, attachment="ceiling"); g.put("cadre", cx, haut + 2, zc, axis="x")

    def dragon(x, y, z, sens):  # tête de dragon : cou qui s'élance hors du pignon
        g.put("spruce_stairs", x, y, z, facing="south" if sens > 0 else "north", half="top")
        g.put("dark_oak_fence", x, y + 1, z + sens); g.put("spruce_slab", x, y, z + sens, type="top")
        g.put("spruce_stairs", x, y + 2, z + sens, facing="south" if sens < 0 else "north")
        g.put("dark_oak_trapdoor", x, y + 2, z + 2 * sens, facing="south" if sens > 0 else "north", half="top")
    dragon(cx, haut - 1, 39, 1); dragon(cx, haut - 1, 23, -1)
    dragon(cx, 21, 8, -1)
    # porches ouest (ici sud) et sud (ici est)
    p = rect(cx - 2, 43, cx + 2, 47)
    g.pose("base", p, 0); g.pose("sol", p, 1); g.vide(rect(cx - 1, 42, cx + 1, 47), 2, 6)
    for x in (cx - 2, cx + 2):
        g.fill("cadre", x, 2, 46, x, 5, 46); g.fill("mur", x, 2, 44, x, 3, 45); g.fill("pinacle", x, 4, 44, x, 5, 45)
    g.toit(dilate(rect(cx - 2, 30, cx + 2, 60)), 6, 2, clip=rect(cx - 3, 42, cx + 3, 47), pignon="mur")
    g.fill("mur", cx - 1, 6, 47, cx + 1, 6, 47)
    dragon(cx, 13, 48, 1)
    g.put("cobblestone_stairs", cx, 1, 48, facing="north"); g.put("cobblestone_stairs", cx - 1, 1, 48, facing="north"); g.put("cobblestone_stairs", cx + 1, 1, 48, facing="north")
    g.vide(rect(cx - 1, 43, cx + 1, 43), 2, 5)
    # portail sculpté
    g.fill("stripped_dark_oak_log", cx - 1, 2, 41, cx + 1, 5, 41)
    g.fill("air", cx, 2, 41, cx, 3, 41)
    g.door(cx, 2, 41)
    for x in (cx - 2, cx + 2):
        g.fill("cadre", x, 2, 41, x, 6, 41)
    g.fill("cadre", cx - 1, 5, 42, cx + 1, 5, 42, axis="x")
    # intérieur
    for x, z in ronge(nef):
        if g.get(x, 13, z) is not None and (x, z) not in coeur:
            g.put("plafond", x, 13, z) if abs(x - cx) == 4 or z in (24, 38, 23, 39) else None
    g.vide(ronge(coeur), 2, 21)
    for z in range(27, 40, 3):
        for s, f in ((-1, "west"), (1, "east")):
            g.put("spruce_stairs", cx + s * 5, 2, z, facing=f); g.put("spruce_stairs", cx + s * 5, 2, z + 1, facing=f)
            if z < 36:
                g.put("spruce_stairs", cx + s * 2, 2, z, facing="south"); g.put("spruce_stairs", cx + s, 2, z, facing="south")
    g.fill("cadre", cx - 2, 21, 28, cx + 2, 21, 28, axis="x"); g.fill("cadre", cx - 2, 21, 34, cx + 2, 21, 34, axis="x")
    g.hang(cx, 20, 28, 8); g.hang(cx, 20, 34, 8)
    g.fill("air", cx - 1, 2, 21, cx + 1, 6, 21); g.fill("cadre", cx - 2, 2, 21, cx - 2, 7, 21); g.fill("cadre", cx + 2, 2, 21, cx + 2, 7, 21)
    g.fill("tapis", cx, 2, 13, cx, 2, 40)
    g.fill("stripped_spruce_wood", cx - 1, 2, 11, cx + 1, 2, 11)
    for d in (-1, 1):
        g.put("white_candle", cx + d, 3, 11, candles="3", lit="true")
    g.fill("black_terracotta", cx - 1, 3, 9, cx + 1, 5, 9); g.put("gold_block", cx, 4, 9); g.put("light_blue_terracotta", cx, 5, 9)
    g.put("cauldron", cx - 4, 2, 38); g.put("lectern", cx + 2, 2, 19, facing="south")
    g.hang(cx, 10, 15, 3)
    for z in (13, 17):
        for s in (-1, 1):
            g.put("yellow_stained_glass_pane", cx + 3 * s, 8, z)
    for z in range(22, 41, 6):
        for s in (-1, 1):
            g.put("lantern", cx + 7 * s, 5, z, hanging="true")
    # cimetière, muret, sentier
    enc = bord(rect(1, 1, 33, 52))
    g.pose("mossy_cobblestone_wall", enc, 1)
    g.vide(rect(cx - 1, 52, cx + 1, 52), 1, 1)
    g.pose("chemin", rect(cx - 1, 49, cx + 1, 53), 0)
    for i, (x, z) in enumerate(((3, 46), (5, 49), (9, 47), (3, 40), (30, 44), (27, 48), (31, 38), (30, 50), (3, 14), (31, 12), (5, 8), (29, 6))):
        g.put(("mossy_cobblestone_wall", "stone_brick_wall", "andesite_wall")[i % 3], x, 1, z)
        g.put("stone_brick_slab", x, 2, z)
    g.patine("mur", [("dark_oak_wood", .2)], 3)
    return g.v


# --- Kiyomizu-dera (1 bloc ≈ 1 m) ----------------------------------------------------------------
def kiyomizu(rng=None):
    """Grand pavillon au toit d'écorce sur sa terrasse à pilotis, au-dessus du ravin ; pagode vermillon, cascade Otowa."""
    rng = rng or random.Random(3)
    st = _st("japonais", mur="white_concrete", base="stone_bricks", cadre="stripped_dark_oak_log", colonne="spruce_log",
             toit="dark_oak", toit_plein="dark_oak_planks", sol="spruce_planks", sol2="polished_andesite", chemin="gravel")
    X, Z, cx, S = 78, 76, 42, 15  # S = niveau du plateau
    g = Bat((X, 54, Z), st)
    bosse = [rng.random() * 6.28 for _ in range(4)]
    haut = {}
    for x in range(X):
        crete = 36 + 2.2 * math.sin(x / 7 + bosse[0]) + 1.3 * math.sin(x / 3.1 + bosse[1])
        for z in range(Z):
            pente = (z - crete) / 11
            h = S if pente <= 0 else max(0, round(S * (1 - pente) ** 1.4)) if pente < 1 else 0
            haut[x, z] = h
            for y in range(0, h + 1):
                if y == h:
                    k = "moss_block" if 0 < pente < 1 and (x * 7 + z * 5) % 3 else "stone" if 0 < pente < .6 else "grass_block"
                else:
                    k = "stone" if h - y > 2 else "dirt"
                g.put(k, x, y, z)
    g.pose("chemin", rect(6, 6, X - 4, 33), S)
    # pilotis : poteaux tous les 4, moises horizontales
    x0, x1, zb, zs = cx - 18, cx + 18, 13, 50
    for x in range(x0, x1 + 1, 4):
        for z in range(34, zs + 1, 4):
            for y in range(haut[x, z] + 1, S + 1):
                g.put("colonne", x, y, z)
    for y in range(3, S, 4):
        for x in range(x0, x1 + 1):
            for z in range(34, zs + 1):
                if y > haut[x, z] and ((x - x0) % 4 == 0) != ((z - 34) % 4 == 0):
                    g.put("stripped_spruce_log", x, y, z, axis="z" if (x - x0) % 4 == 0 else "x")
    F = S + 1
    salle = rect(x0, zb, x1, 40)
    scene = rect(x0, 40, x1, zs)
    g.pose("spruce_planks", salle | scene, F)
    g.pose("stripped_oak_log", ronge(scene) , F, axis="x")
    g.pose("spruce_slab", bord(dilate(salle | scene)) - rect(0, 0, X, 33), F, type="top")
    for x, z in bord(scene):
        if z > 40:
            g.put("dark_oak_fence", x, F + 1, z)
    # pavillon : poteaux, murs blancs au nord et sur les côtés, façade ouverte à volets relevés
    HM = F + 8
    for x in range(x0, x1 + 1, 4):
        for z in (zb, zb + 5, 24, 32, 40):
            g.fill("cadre", x, F + 1, z, x, HM, z)
    g.pose("cadre", bord(salle), HM, axis="x")
    for x, z in bord(salle):
        if z < 26 and g.get(x, F + 1, z).name == "air":
            g.fill("dark_oak_planks", x, F + 1, z, x, F + 2, z); g.fill("mur", x, F + 3, z, x, HM - 1, z)
        elif g.get(x, F + 1, z).name == "air" and (x in (x0, x1)):
            g.fill("dark_oak_trapdoor", x, HM - 1, z, x, HM - 1, z, half="top")
    g.pose("plafond", ronge(salle), HM)
    # grand toit en croupe, courbe : doux à l'avancée, raide vers le faîte
    E = dilate(salle, 5)
    g.pose("spruce_slab", E - salle, HM - 1, type="top")
    y = HM
    g.toit(E, y, .5, n=6, pignon=None, creux=False)
    y = g.toit(ronge(E, 6), y + 3, 1, n=9, creux=False)
    y = g.toit(ronge(E, 15), y, 2, creux=False)
    for x in range(cx - 7, cx + 8):  # faîtière
        g.fill("deepslate_tiles", x, y - 1, 26, x, y, 27)
    for x in (cx - 8, cx + 8):
        g.fill("deepslate_tiles", x, y - 1, 26, x, y + 1, 27)
    # ailes de danse de part et d'autre de la scène, avec pignon tourné vers le ravin
    for a, b in ((x0, x0 + 7), (x1 - 7, x1)):
        m = (a + b) // 2
        for x in (a, b):
            for z in (44, 48):
                g.fill("cadre", x, F + 1, z, x, F + 6, z)
        g.fill("cadre", a, F + 6, 48, b, F + 6, 48, axis="x")
        g.fill("cadre", a, F + 6, 41, a, F + 6, 48, axis="z"); g.fill("cadre", b, F + 6, 41, b, F + 6, 48, axis="z")
        corps = rect(a, 38, b, 48)
        g.toit(dilate(rect(a, 20, b, 60), 2), F + 7, 1, clip=rect(a - 2, 40, b + 2, 50), pignon=None, creux=False)
        for i in range(5):
            g.fill("mur", a + i, F + 7 + i, 48, b - i, F + 7 + i, 48)
        g.fill("cadre", a, F + 7, 48, b, F + 7, 48, axis="x")
        g.hang(m, F + 6, 46, 1)
    # sanctuaire (naijin) : sol de pierre, autel doré ; lanternes et tronc aux offrandes
    g.pose("sol2", rect(x0 + 1, zb + 1, x1 - 1, 24), F)
    for x in range(x0 + 1, x1):
        if (x - x0) % 4:
            g.put("dark_oak_fence", x, F + 1, 24)
            g.fill("dark_oak_slab", x, HM - 1, 24, x, HM - 1, 24, type="top")
    g.vide(rect(cx - 5, 24, cx - 3, 24) | rect(cx + 3, 24, cx + 5, 24), F + 1, F + 2)
    g.fill("red_terracotta", cx - 9, F + 1, zb + 2, cx + 9, F + 1, zb + 4)
    for i in range(-8, 9, 2):  # les 28 gardiens et Kannon
        g.fill("gold_block" if i == 0 else "raw_gold_block", cx + i, F + 2, zb + 3, cx + i, F + (4 if i == 0 else 2), zb + 3)
        g.put("candle", cx + i, F + 2, zb + 4, candles="2", lit="true")
    g.fill("dark_oak_slab", cx - 3, F + 6, zb + 2, cx + 3, F + 6, zb + 4)
    for x in (cx - 3, cx + 3):
        g.fill("red_terracotta", x, F + 2, zb + 3, x, F + 5, zb + 3)
    g.put("barrel", cx - 1, F + 1, 27, facing="up"); g.put("barrel", cx, F + 1, 27, facing="up"); g.put("barrel", cx + 1, F + 1, 27, facing="up")
    g.fill("green_carpet", x0 + 2, F + 1, 34, x1 - 2, F + 1, 38)
    for x in range(x0 + 2, x1, 4):
        for z in (28, 37):
            g.hang(x, HM - 1, z, 2)
    for x in (x0 + 6, x1 - 6):
        g.put("bell", x, F + 1, 27)
    # entrée côté nord-est et nord-ouest : emmarchements depuis le plateau
    for x, f in ((x0 - 1, "east"), (x1 + 1, "west")):
        for z in range(29, 32):
            g.put("stone_brick_stairs", x, F, z, facing=f)
    # pagode à trois étages, vermillon
    px, pz = 11, 17
    g.pose("base", rect(px - 6, pz - 6, px + 6, pz + 6), S)
    y = S + 1
    for r in (4, 3, 3):
        T = rect(px - r, pz - r, px + r, pz + r)
        g.murs(T, y, y + 4, "mur")
        for x, z in bord(T):
            if (abs(x - px) == r and abs(z - pz) == r) or (x - px) % 3 == 0 and abs(z - pz) == r or (z - pz) % 3 == 0 and abs(x - px) == r:
                g.fill("mangrove_log", x, y, z, x, y + 4, z)
        g.pose("mangrove_planks", bord(T), y + 4)
        g.pose("mangrove_planks", ronge(T), y - 1)
        g.pose("mangrove_slab", dilate(T, 3) - T, y + 4, type="top")
        for a, b in V4:
            g.fill("green_terracotta", px + a * r, y + 1, pz + b * r, px + a * r, y + 2, pz + b * r)
        g.toit(dilate(T, 4), y + 5, .5, n=4, pignon=None, creux=False, fam="deepslate_tile", plein="deepslate_tiles")
        y += 7
        if r == 4 or y < S + 18:
            g.pose("mangrove_fence", bord(dilate(rect(px - 3, pz - 3, px + 3, pz + 3))), y)
    y = g.toit(rect(px - 3, pz - 3, px + 3, pz + 3), y, 1, fam="deepslate_tile", plein="deepslate_tiles", creux=False)
    g.fill("cut_copper", px, y, pz, px, y, pz); g.fill("chain", px, y + 1, pz, px, y + 5, pz); g.put("lightning_rod", px, y + 6, pz)
    g.fill("air", px, S + 1, pz + 4, px, S + 2, pz + 4); g.put("mangrove_door", px, S + 1, pz + 4, half="lower", facing="south"); g.put("mangrove_door", px, S + 2, pz + 4, half="upper", facing="south")
    g.put("gold_block", px, S + 1, pz); g.put("lantern", px, S + 2, pz)
    # escalier de pierre du ravin au plateau, porte rouge au sommet
    for i in range(S):
        z = 34 + S - 1 - i
        for x in range(8, 13):
            g.fill("stone_bricks", x, 0, z, x, i, z)
            g.vide({(x, z)}, i + 1, S + 8)
            g.put("stone_brick_stairs", x, i + 1, z, facing="north")
        for x in (7, 13):
            g.fill("stone_bricks", x, 0, z, x, i + 1, z); g.put("stone_brick_wall", x, i + 2, z)
    g.pose("stone_bricks", rect(7, 28, 13, 33), S)
    g.vide(rect(7, 28, 13, 33), S + 1, S + 8)
    for x in (7, 13):
        for z in (28, 32):
            g.fill("mangrove_log", x, S + 1, z, x, S + 6, z)
    g.pose("mangrove_planks", bord(rect(7, 28, 13, 32)), S + 6)
    g.fill("mur", 8, S + 5, 32, 12, S + 5, 32); g.fill("mur", 8, S + 5, 28, 12, S + 5, 28)
    g.toit(dilate(rect(7, 28, 13, 32), 2), S + 7, 1, fam="deepslate_tile", plein="deepslate_tiles", creux=False)
    g.hang(10, S + 6, 30, 1)
    # cascade Otowa : trois filets d'eau dans un bassin
    ox, oz = cx + 27, 47
    g.fill("stone_bricks", ox - 4, 1, oz - 3, ox + 4, 7, oz - 1)
    g.vide(rect(ox - 4, oz, ox + 4, 60), 1, 14)
    g.pose("stone_bricks", rect(ox - 4, oz, ox + 4, oz + 5), 0)
    g.pose("stone_brick_slab", bord(rect(ox - 4, oz, ox + 4, oz + 4)), 1); g.pose("water", rect(ox - 3, oz, ox + 3, oz + 3), 0)
    g.pose("stone_bricks", rect(ox - 3, oz, ox + 3, oz + 3), 0); g.pose("water", rect(ox - 3, oz, ox + 3, oz + 3), 1)
    for d in (-2, 0, 2):
        g.put("stone_brick_slab", ox + d, 6, oz, type="top")
        g.fill("water", ox + d, 2, oz + 1, ox + d, 6, oz + 1, level="8")
    for x in (ox - 4, ox + 4):
        g.fill("cadre", x, 8, oz - 1, x, 9, oz - 1); g.fill("cadre", x, 1, oz + 2, x, 9, oz + 2)
    g.toit(dilate(rect(ox - 4, oz - 2, ox + 4, oz + 2)), 10, 1, creux=False)
    # sentier du bas, cerisiers et érables
    for z in range(49, Z):
        g.fill("chemin", 8, 0, z, 12, 0, z)
    for x in range(8, ox + 1):
        g.fill("chemin", x, 0, 62 + round(2 * math.sin(x / 6)), x, 0, 64 + round(2 * math.sin(x / 6)))
    for z in range(oz + 5, 64):
        g.fill("chemin", ox - 1, 0, z, ox + 1, 0, z)
    plantes = 0
    for _ in range(400):
        x, z = rng.randrange(3, X - 3), rng.randrange(3, Z - 3)
        y = haut[x, z]
        zone = rect(x - 3, z - 3, x + 3, z + 3)
        if zone & (dilate(salle | scene, 6) | rect(2, 8, 21, 36) | rect(6, 34, 15, Z) | rect(ox - 6, oz - 4, ox + 6, 63)) or \
                any(g.get(a, y + 4, b).name != "air" for a, b in zone if 0 <= a < X and 0 <= b < Z) or 60 < z < 67:
            continue
        rouge = rng.random() < .3
        g.arbre(x, y + 1, z, "dark_oak_log" if rouge else "cherry_log", "mangrove_leaves" if rouge else "cherry_leaves", rng.randint(4, 6))
        plantes += 1
        if plantes > 26:
            break
    return g.v


# --- Palais de Westminster (1 bloc ≈ 1,9 m) --------------------------------------------------------
def westminster(rng=None):
    """Longue façade gothique perpendiculaire sur la Tamise ; tours Victoria, centrale et Elizabeth (Big Ben) ;
    enfilade des chambres : galerie royale, Lords (rouge), lobby central, Communes (vert) ; Westminster Hall."""
    st = _st("gothique", mur="smooth_sandstone", base="cut_sandstone", colonne="sandstone", cadre="sandstone", corniche="sandstone_stairs",
             toit="deepslate_tile", toit_plein="deepslate_tiles", pinacle="sandstone_wall", sol="polished_andesite", sol2="polished_diorite",
             plafond="oak_planks", vitre="light_blue_stained_glass_pane", accent="chiseled_sandstone", chemin="stone_bricks", lumiere="lantern")
    X, cx = 147, 73
    g = Bat((X, 68, 66), st)
    zr = 48                                     # façade sur la Tamise
    g.pose("grass_block", rect(0, 0, X - 1, zr), 0)
    g.pose("chemin", rect(2, 2, X - 3, zr + 5), 0)
    g.pose("water", rect(0, zr + 7, X - 1, 65), 0)
    g.pose("stone_bricks", rect(0, zr + 6, X - 1, zr + 6), 0, 1)
    for x in range(0, X):
        g.put("stone_brick_wall", x, 2, zr + 6)
        if x % 8 == 1:
            g.fill("stone_brick_wall", x, 2, zr + 6, x, 3, zr + 6); g.put("lantern", x, 4, zr + 6)
    H = 14
    quai = rect(5, 38, 141, zr)
    long_ = rect(20, 18, 126, 28)               # enfilade des chambres
    liens = [rect(5, 18, 15, zr), rect(131, 18, 141, zr), rect(5, 18, 22, 28), rect(124, 18, 141, 28),
             rect(cx - 5, 28, cx + 5, 38), rect(37, 28, 43, 38), rect(103, 28, 109, 38)]
    tout = quai | long_
    for e in liens:
        tout |= e
    inter = ronge(tout)
    for x, z in tout:
        g.put("sol" if (x + z) % 2 else "sol2", x, 0, z)
    g.murs(tout, 1, H)
    contour = bord(tout)
    g.pose("plafond", inter, H)
    g.pose("accent", contour, 7); g.pose("base", contour, 1); g.pose("accent", contour, H)

    def travees(E, h, etages, pas=4, ox=0, oz=0):
        """Rythme perpendiculaire : pilier saillant à pinacle, fenêtres hautes à meneaux entre deux."""
        B0 = bord(E)
        for x, z in B0:
            for a, b in V4:
                if (x + a, z + b) in E or (x + a, z + b) in tout:
                    continue
                u = (x - ox) if b else (z - oz)
                if (x + b, z + a) not in B0 or (x - b, z - a) not in B0:
                    u = 0
                if u % pas == 0:
                    g.fill("colonne", x + a, 1, z + b, x + a, h + 1, z + b)
                    g.fill("colonne", x, 1, z, x, h, z)
                    g.pinacle(x + a, z + b, h + 2, 2)
                else:
                    for y0, y1 in etages:
                        g.fill("vitre", x, y0, z, x, y1, z)
                        if u % pas == pas // 2:
                            g.put("vitre", x, y1 + 1, z)
                        else:
                            f = ("west" if u % pas < pas // 2 else "east") if b else ("north" if u % pas < pas // 2 else "south")
                            g.put("corniche", x, y1 + 1, z, facing=f, half="top")
                g.put("sandstone_wall" if u % 2 else "sandstone_slab", x, h + 1, z)
    travees(tout, H, ((2, 5), (9, 12)), ox=cx + 2, oz=2)

    def comble(E, clip, y=H + 1, pente=1):
        t = g.toit(E, y, pente, clip=clip, pignon="mur")
        return t
    comble(ronge(quai), None); comble(ronge(long_ | liens[2] | liens[3]), None)
    for e in liens[:2] + liens[4:]:
        x0, x1 = min(e)[0], max(e)[0]
        g.toit(rect(x0 + 1, 10, x1 - 1, 60), H + 1, 1, clip=rect(x0 + 1, 23, x1 - 1, 43), pignon=None, creux=False)
    for x in range(12, 135):
        for z in (43, 23):
            if g.get(x, H + 5, z).name != "air" and g.get(x, H + 6, z).name == "air":
                g.put("iron_bars", x, H + 6, z)
    # pavillons de la façade : deux aux extrémités, deux au centre
    for x0, x1, h in ((3, 17, 20), (129, 143, 20), (cx - 20, cx - 10, 21), (cx + 10, cx + 20, 21)):
        P = rect(x0, 37, x1, zr + 2)
        g.murs(P, 1, h); g.vide(ronge(P), 1, h - 1)
        g.pose("sol", ronge(P), 0); g.pose("plafond", ronge(P), 7); g.pose("plafond", ronge(P), H); g.pose("plafond", ronge(P), h)
        for y in (7, H, h):
            g.pose("accent", bord(P), y)
        mx = (x0 + x1) // 2
        # fenêtres même là où le pavillon touche le corps : seulement en saillie
        for x in range(x0, x1 + 1):
            for y0, y1 in ((2, 5), (9, 12), (16, h - 2)):
                if (x - mx) % 4 and x not in (x0, x1):
                    g.fill("vitre", x, y0, zr + 2, x, y1, zr + 2)
                    if y0 > 14:
                        g.fill("vitre", x, y0, 37, x, y1, 37)
            if (x - mx) % 4 == 0:
                g.fill("colonne", x, 1, zr + 3, x, h + 1, zr + 3); g.pinacle(x, zr + 3, h + 2, 2)
        for z in range(40, zr, 4):
            for x in (x0, x1):
                g.fill("vitre", x, 16, z, x, h - 2, z + 1)
        g.toit(ronge(P), h + 1, 2, n=4)
        g.pose("iron_bars", bord(ronge(P, 5)), h + 9)
        g.pose("deepslate_tiles", ronge(P, 5), h + 8)
        for x in (x0, x1):  # tourelles octogonales d'angle
            for z in (37, zr + 2):
                g.pose("colonne", octo(x, z, 1), 1, h + 4)
                g.fleche(x, z, 1.4, h + 5, 4, "accent"); g.pinacle(x, z, h + 9, 1)
        for z in (37, 38):  # passages
            g.vide(rect(mx - 1, z, mx + 1, z), 1, 4)
        for x in (x0, x1):
            if 5 < x < 141:
                g.vide(rect(x - 1, 42, x + 1, 44), 1, 4); g.vide(rect(x - 1, 42, x + 1, 44), 8, 11)
                g.pose("plafond", rect(x - 1, 42, x + 1, 44), 7)
    # tour centrale : octogone, lanterne, flèche (91 m)
    zc = 23
    O = octo(cx, zc, 7)
    g.vide(ronge(O), 1, 40); g.murs(O, 1, 30); g.pose("sol", ronge(O), 0)
    for x, z in ronge(O):
        g.put("sol2" if (abs(x - cx) + abs(z - zc)) % 3 else "gold_block" if (x, z) == (cx, zc) else "blue_terracotta", x, 0, z)
    for a in range(8):
        t = math.radians(45 * a + 22.5)
        x, z = round(cx + 7.6 * math.cos(t)), round(zc + 7.6 * math.sin(t))
        g.fill("colonne", x, H + 1, z, x, 32, z); g.pinacle(x, z, 33, 3)
    for a, b in V4:
        g.baie("x" if b else "z", zc + 7 * b if b else cx + 7 * a, cx if b else zc, 19, 28, "vitre", 5, "sandstone")
        g.baie("x" if b else "z", zc + 7 * b if b else cx + 7 * a, cx if b else zc, 1, 6, "air", 3, "sandstone")
    g.pose("accent", bord(O), 30); g.toit(ronge(O), 31, 1, n=3, creux=False)
    g.pose("plafond", ronge(O), 30)
    L = octo(cx, zc, 3)
    g.murs(L, 33, 40)
    for a, b in V4:
        g.baie("x" if b else "z", zc + 3 * b if b else cx + 3 * a, cx if b else zc, 35, 39, "vitre", 3)
        g.pinacle(cx + 4 * a, zc + 4 * b, 33, 7)
    g.pose("accent", L, 41)
    t = g.fleche(cx, zc, 3.4, 42, 15, "sandstone"); g.pinacle(cx, zc, t, 1)
    # tour Victoria (98 m) : carrée, tourelles d'angle, drapeau
    V = rect(4, 5, 18, 19)
    mx, mz, hv = 11, 12, 46
    g.vide(ronge(V), 1, hv); g.murs(V, 1, hv); g.pose("sol", V, 0)
    for y in (15, 24, 33, hv):
        g.pose("plafond", ronge(V), y); g.pose("accent", bord(V), y)
    for d in (-4, 0, 4):
        for a, b in V4:
            for y0, y1 in ((17, 22), (26, 31), (35, 43)):
                axe, c, m = ("x", mz + 7 * b, mx + d) if b else ("z", mx + 7 * a, mz + d)
                g.baie(axe, c, m, y0, y1, "vitre", 3, "sandstone")
    for d in (-6, -2, 2, 6):
        for a, b in V4:
            x, z = (mx + d, mz + 8 * b) if b else (mx + 8 * a, mz + d)
            g.fill("colonne", x, 1 if (x, z) not in tout else H + 1, z, x, hv + 1, z)
            g.pinacle(x, z, hv + 2, 1)
    for a in (-7, 7):
        for b in (-7, 7):
            g.pose("colonne", octo(mx + a, mz + b, 2), 1, hv + 5)
            g.pose("accent", octo(mx + a, mz + b, 2), hv); g.pose("vitre", {(mx + a + 2 * p, mz + b + 2 * q) for p, q in V4}, hv + 2, hv + 4)
            g.fleche(mx + a, mz + b, 2.2, hv + 6, 5, "accent"); g.pinacle(mx + a, mz + b, hv + 11, 1)
    g.pose("sandstone_wall", bord(V), hv + 1)
    g.toit(ronge(V, 2), hv + 1, 1, n=4, creux=False)
    g.fill("iron_bars", mx, hv + 5, mz, mx, hv + 14, mz)
    for i, l in enumerate(("blue_wool", "white_wool", "red_wool", "white_wool", "blue_wool")):
        g.fill(l, mx + 1, hv + 12, mz, mx + i, hv + 14, mz) if i == 4 else None
    for i in range(1, 7):
        for j in range(4):
            k = "red_wool" if i == 3 or j == 2 else "white_wool" if i in (2, 4) or j in (1, 3) else "blue_wool"
            g.put(k, mx + i, hv + 11 + j, mz)
    g.baie("z", 4, mz, 1, 11, "air", 7, "sandstone")   # entrée du souverain : grande arche
    g.baie("x", 19, mx, 1, 6, "air", 3, "sandstone"); g.vide(rect(mx - 1, 18, mx + 1, 20), 1, 5)
    for y0, y1 in ((0, 15), (15, 24), (24, 33), (33, hv)):
        g.colimacon(15, 9, y0, y1, "sandstone")
    for y in (15, 24, 33):  # archives du Parlement
        for z in range(9, 17, 3):
            g.fill("bookshelf", 7, y + 1, z, 12, y + 3, z)
        g.hang(13, y + 8, 13, 2)
    # tour Elizabeth (96 m) : fût à nervures, horloge dorée, beffroi, flèche à deux étages
    ex, ez = 135, 10
    W = rect(ex - 4, ez - 4, ex + 4, ez + 4)
    g.murs(W, 1, 33); g.vide(ronge(W), 1, 33); g.pose("sol", W, 0)
    g.pose("base", bord(W), 1, 3)
    for a, b in V4:
        for d in (-4, -2, 0, 2, 4):
            x, z = (ex + d, ez + 4 * b) if b else (ex + 4 * a, ez + d)
            g.fill("colonne", x, 1, z, x, 33, z)
        for d in (-3, -1, 1, 3):
            x, z = (ex + d, ez + 4 * b) if b else (ex + 4 * a, ez + d)
            for y in range(5, 32, 7):
                g.fill("vitre", x, y, z, x, y + 3, z)
    for y in (10, 17, 24, 31):
        g.pose("accent", bord(W), y)
    for a in (-5, 5):
        for b in (-5, 5):
            g.fill("colonne", ex + a, 1, ez + b, ex + a, 33, ez + b)
            g.fill("colonne", ex + a // 5 * 4, 1, ez + b, ex + a // 5 * 4, 33, ez + b); g.fill("colonne", ex + a, 1, ez + b // 5 * 4, ex + a, 33, ez + b // 5 * 4)
    C = rect(ex - 5, ez - 5, ex + 5, ez + 5)
    g.pose("corniche", dilate(C) - C, 33, half="top"); g.pose("accent", C, 33)
    g.murs(C, 34, 44); g.vide(ronge(C), 34, 44)
    for a, b in V4:
        for u in range(-5, 6):
            for v in range(-5, 6):
                r = math.hypot(u, v)
                x, z = (ex + u, ez + 5 * b) if b else (ex + 5 * a, ez + u)
                k = "gold_block" if 3.6 < r <= 4.6 else "white_concrete" if r <= 3.6 else "mur"
                if r <= 3.6 and ((u == 0 and 0 <= v <= 3) or (v == 0 and 0 <= u * (b or -a) <= 2)):
                    k = "black_concrete"          # aiguilles : trois heures
                if abs(u) == 5 or abs(v) == 5:
                    k = "gold_block" if abs(v) == 5 and u % 2 == 0 else "colonne"
                g.put(k, x, 39 + v, z)
    g.pose("accent", C, 45); g.pose("sandstone_slab", dilate(C) - C, 45)
    for a in (-5, 5):
        for b in (-5, 5):
            g.pinacle(ex + a, ez + b, 46, 3, pointe="gold_block")
    N = ronge(C)
    g.murs(N, 46, 49, "colonne"); g.vide(ronge(N), 46, 49)
    for a, b in V4:  # beffroi ouvert
        for d in (-3, -1, 1, 3):
            x, z = (ex + d, ez + 4 * b) if b else (ex + 4 * a, ez + d)
            g.fill("air", x, 46, z, x, 48, z)
    g.put("bell", ex, 49, ez, attachment="ceiling")
    g.fill("dark_oak_log", ex - 3, 50, ez, ex + 3, 50, ez, axis="x")
    y = g.toit(dilate(N), 50, 2, n=3, pignon=None, creux=False)
    M = ronge(dilate(N), 3)
    g.pose("gold_block", bord(M), y); g.pose("dark_oak_log", M, y)
    for x, z in bord(M):
        g.put("iron_bars" if (x + z) % 2 else "gold_block", x, y + 1, z)
    g.pose("gold_block", M, y + 2)
    y = g.toit(M, y + 3, 2, pignon=None)
    g.put("gold_block", ex, y, ez); g.put("lightning_rod", ex, y + 1, ez)
    for y0, y1 in ((0, 17), (17, 33), (33, 45)):
        g.pose("plafond", ronge(W if y1 < 40 else C), y1)
        g.colimacon(ex + 2, ez - 2, y0, y1, "sandstone")
    g.door(ex - 4, 1, ez + 1, "west"); g.fill("mur", ex - 4, 3, ez + 1, ex - 4, 3, ez + 1)
    # Westminster Hall : grand vaisseau médiéval, charpente à blochets
    W2 = rect(88, 4, 124, 15)
    g.murs(W2, 1, 10, "stone_bricks"); g.vide(ronge(W2), 1, 10); g.pose("stone_bricks", W2, 0)
    for x in range(88, 125, 6):
        for z, b in ((4, -1), (15, 1)):
            g.fill("stone_bricks", x, 1, z + b, x, 9, z + b); g.put("stone_brick_stairs", x, 10, z + b, facing="south" if b < 0 else "north")
    for x in range(91, 124, 6):
        for z in (4, 15):
            g.baie("x", z, x, 4, 8, "vitre", 3, "stone_brick")
    top = g.toit(dilate(rect(70, 4, 140, 15)), 11, 1, clip=rect(88, 3, 124, 16), pignon="stone_bricks")
    g.baie("z", 124, 10, 5, 13, "vitre", 5, "stone_brick"); g.baie("z", 88, 10, 6, 13, "vitre", 5, "stone_brick")
    for z in (3, 16):
        g.pose("stone_bricks", octo(124, z, 1), 1, 16); g.fleche(124, z, 1.4, 17, 4)
    g.fill("air", 124, 1, 9, 124, 4, 10); g.put("oak_door", 124, 1, 9, facing="east", half="lower", hinge="left"); g.put("oak_door", 124, 2, 9, facing="east", half="upper", hinge="left")
    g.put("oak_door", 124, 1, 10, facing="east", half="lower", hinge="right"); g.put("oak_door", 124, 2, 10, facing="east", half="upper", hinge="right")
    g.fill("stone_bricks", 124, 3, 9, 124, 4, 10)
    for x in range(91, 124, 6):
        for z, s, f in ((5, 1, "north"), (14, -1, "south")):
            g.fill("dark_oak_log", x, 8, z, x, 11, z)
            g.fill("dark_oak_log", x, 11, z, x, 11, z + 2 * s, axis="z"); g.fill("dark_oak_log", x, 12, z + 2 * s, x, 14, z + 2 * s)
            g.put("dark_oak_stairs", x, 10, z + s, facing=f, half="top")
        g.fill("dark_oak_log", x, 14, 7, x, 14, 12, axis="z")
        g.hang(x, 13, 9, 3)
    for x in range(88 + 3, 122):
        g.put("red_carpet", x, 1, 9); g.put("red_carpet", x, 1, 10)
    g.vide(rect(93, 15, 95, 18), 1, 4); g.pose("sol", rect(92, 16, 96, 17), 0)
    g.fill("mur", 92, 1, 16, 92, 5, 17); g.fill("mur", 96, 1, 16, 96, 5, 17); g.fill("plafond", 92, 5, 16, 96, 5, 17)
    # salles de l'enfilade (cloisons, doubles baies d'axe) ; plafond haut
    for x in (36, 44, 62, 84, 88, 108):
        g.fill("oak_planks", x, 1, 19, x, H - 1, 27); g.vide(rect(x, 22, x, 24), 1, 4)
        g.fill("gold_block", x, 5, 22, x, 5, 24)
    def gradins(xa, xb, bois, tapis, dossier):
        for r in range(3):
            for s in (-1, 1):
                z = zc + s * (2 + r)
                g.fill("dark_oak_planks", xa, 0, z, xb, r, z)
                g.fill(g.blk(bois, facing="south" if s > 0 else "north"), xa, r + 1, z, xb, r + 1, z)
        g.fill(tapis, xa - 2, 1, zc, xb + 2, 1, zc)
        for z in (19, 27):
            g.fill("dark_oak_planks", xa, 4, z, xb, 6, z) if z == 0 else None
    g.fill("red_carpet", 23, 1, 22, 35, 1, 24)
    for x in range(24, 36, 4):    # galerie royale
        g.put("gold_block", x, 1, 20); g.put("armor_stand" if False else "flower_pot", x, 2, 20)
        g.put("red_wall_banner", x, 6, 19, facing="south"); g.hang(x, H - 1, zc, 4)
    # Lords : rouge et or, trône à l'ouest (sud réel)
    gradins(49, 58, "mangrove_stairs", "red_carpet", "gold_block")
    g.fill("gold_block", 45, 1, 21, 45, 6, 25); g.fill("red_wool", 45, 2, 22, 45, 4, 24)
    g.fill("smooth_quartz_slab", 46, 1, 21, 47, 1, 25)
    g.put("mangrove_stairs", 46, 2, zc, facing="west")
    g.fill("raw_gold_block", 45, 7, 22, 45, 7, 24)
    g.vide(rect(44, 20, 45, 20), 1, 2); g.vide({(44, 20), (45, 20)}, 1, 3)
    g.fill("oak_planks", 44, 1, 22, 44, 5, 24)
    g.put("red_wool", 48, 1, zc)                # le « sac de laine »
    # Communes : vert, fauteuil du Speaker à l'est
    gradins(92, 101, "dark_prismarine_stairs", "green_carpet", None)
    g.put("oak_planks", 105, 1, zc); g.put("dark_prismarine_stairs", 105, 2, zc, facing="east"); g.fill("oak_planks", 106, 1, 22, 106, 4, 24); g.put("dark_oak_slab", 105, 5, zc)
    g.fill("oak_planks", 103, 1, 22, 103, 1, 24); g.put("gold_block", 103, 2, zc)
    for x in (48, 53, 58, 92, 97, 102, 66, 80, 114, 120):
        g.hang(x, H - 1, zc, 4)
    g.hang(cx, 29, zc, 12)
    for a, b in ((-4, -3), (4, -3), (-4, 3), (4, 3)):   # statues du lobby central
        g.put("chiseled_sandstone", cx + a, 1, zc + b); g.put("sandstone_wall", cx + a, 2, zc + b); g.put("sandstone_wall", cx + a, 3, zc + b)
    # aile du fleuve : rez = bureaux et réfectoire, étage = bibliothèques
    g.pose("plafond", ronge(quai) - rect(cx - 5, 38, cx + 5, zr), 7)
    for x in range(18, 130, 4):
        if abs(x - cx) < 7 or any(a - 1 <= x <= b + 1 for a, b in ((cx - 20, cx - 10), (cx + 10, cx + 20))):
            continue
        g.fill("bookshelf", x, 8, 39, x + 1, 10, 39); g.put("dark_oak_stairs", x, 8, 46, facing="south"); g.put("dark_oak_slab", x, 8, 45, type="top")
        g.put("dark_oak_stairs", x, 1, 41, facing="north"); g.put("dark_oak_slab", x, 1, 42, type="top"); g.put("candle", x, 2, 42, candles="2", lit="true")
        g.hang(x, 13, 43, 2); g.hang(x, 6, 43, 1)
    g.fill("red_carpet", 18, 8, 43, cx - 8, 8, 43); g.fill("green_carpet", cx + 8, 8, 43, 128, 8, 43)
    # vestibule central du fleuve au lobby, portes sur la terrasse, escaliers
    g.vide(rect(cx - 4, 28, cx + 4, 38), 1, 6); g.fill("red_carpet", cx, 1, 31, cx, 1, zr - 1)
    g.vide(rect(cx - 1, 28, cx + 1, 31), 1, 5)
    g.fill("mur", cx - 2, 1, zr, cx + 2, 6, zr)
    for d in (-1, 1):
        g.door(cx + d, 1, zr)
    g.fill("accent", cx, 1, zr, cx, 5, zr)
    for x in (40, 106):
        g.vide(rect(x - 1, 27, x + 1, 39), 1, 4)
    for x in (10, 136):
        g.vide(rect(x - 3, 27, x + 3, 39), 1, 5)
        g.colimacon(x, 34, 0, 7, "sandstone"); g.vide(rect(x - 1, 36, x + 1, 39), 8, 10)
        g.pose("plafond", rect(x - 4, 19, x + 4, 38) - rect(x - 1, 33, x + 1, 35), 7)
    for z in (28,):
        for x in (20, 126):
            pass
    g.patine("mur", [("sandstone", .12), ("cut_sandstone", .12)], 5)
    return g.v


DEDIEES = {"cologne": cologne, "borgund": borgund, "kiyomizu": kiyomizu, "westminster": westminster,
            "neuschwanstein": forts.neuschwanstein, "eltz": forts.eltz}
