"""Grands ensembles : château et ville/village complets, nourris par les références validées.

gen_chateau(ref) : enceinte, tours rondes ou carrées coiffées, porte fortifiée, logis meublé
                   (grande salle, chambres, bibliothèque), donjon, cour ; ou tenshu japonais étagé.
gen_ville(prog)  : place centrale, rues rayonnantes + rue circulaire, maisons variées tournées vers
                   la rue, monuments (cathédrale, château, guilde, tours), remparts en cercle ou carré.
"""
import math
import random

from . import batisses, gen, references
from .gen import Gen, OPP, maison
from .plan import _ROT, Volume
from .styles import STYLES, slab, stairs

TAILLE = {"petit": 0, "moyen": 1, "grand": 2, "immense": 3}


# --- formes communes -------------------------------------------------------------------
def cone(g, cx, cz, r, y, pente=2):
    """Toit conique de tour ronde (rayon r au bas, débord d'un bloc). Renvoie le sommet."""
    rr, yy = r + 1.2, y
    while rr > 0.3:
        g.disc("toit_plein", cx, cz, rr, yy, ring=rr > 1.2)
        yy += 1
        rr -= 1 / pente
    g.put("lightning_rod", round(cx), yy, round(cz))
    return yy + 1


def creneaux(g, pts, y):
    """Merlons un bloc sur deux sur une liste de cases (x, z)."""
    for i, (x, z) in enumerate(sorted(pts)):
        if (x + z) % 2 == 0:
            g.put("base", x, y, z)


def tour_ronde(g, cx, cz, r, h, coiffe, etages=True):
    for y in range(1, h + 1):
        g.disc("mur", cx, cz, r, y, ring=True)
    g.disc("base", cx, cz, r, 0)
    for y in range(1, 3):
        g.disc("base", cx, cz, r, y, ring=True)
    if etages:
        for y in range(5, h, 5):
            g.disc("sol", cx, cz, r - 1, y)
            g.hang(round(cx), y + 4 if y + 4 < h else h - 1, round(cz))
    for a in range(0, 360, 90):  # meurtrières
        x, z = round(cx + r * math.cos(math.radians(a + 45))), round(cz + r * math.sin(math.radians(a + 45)))
        for y in range(4, h - 1, 5):
            g.put("vitre", x, y, z)
    g.disc("plafond", cx, cz, r, h)
    if coiffe == "creneaux":
        pts = [(x, z) for x in range(math.floor(cx - r - 1), math.ceil(cx + r + 2))
               for z in range(math.floor(cz - r - 1), math.ceil(cz + r + 2))
               if r - .2 < math.hypot(x - cx, z - cz) <= r + 1.1]
        for x, z in pts:
            g.put("base", x, h, z)
        creneaux(g, pts, h + 1)
        return h + 2
    return cone(g, cx, cz, r, h + 1, 2 if coiffe == "fleche" else 1)


def tour_carree(g, x0, z0, s, h, coiffe):
    x1, z1 = x0 + s - 1, z0 + s - 1
    g.fill("base", x0, 0, z0, x1, 2, z1, hollow=True)
    g.fill("mur", x0, 3, z0, x1, h, z1, hollow=True)
    for c in (x0, x1):
        for d in (z0, z1):
            g.fill("cadre", c, 1, d, c, h, d)
    for y in range(5, h, 5):
        g.fill("sol", x0 + 1, y, z0 + 1, x1 - 1, y, z1 - 1)
        g.put("vitre", x0 + s // 2, y + 2, z0); g.put("vitre", x0 + s // 2, y + 2, z1)
        g.put("vitre", x0, y + 2, z0 + s // 2); g.put("vitre", x1, y + 2, z0 + s // 2)
    g.fill("plafond", x0, h, z0, x1, h, z1)
    if coiffe == "creneaux":
        g.fill("base", x0 - 1, h, z0 - 1, x1 + 1, h, z1 + 1, hollow=True)
        creneaux(g, [(x, z) for x in range(x0 - 1, x1 + 2) for z in range(z0 - 1, z1 + 2)
                     if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1)], h + 1)
        return h + 2
    return g.cap("fleche" if coiffe == "fleche" else "pyramide", x0, z0, s, h + 1)


def mur_crenele(g, pts, h, ep=2):
    """Courtine sur une liste de cases (x, z) : mur plein, chemin de ronde, créneaux."""
    for x, z in pts:
        g.fill("base", x, 0, z, x, 2, z)
        g.fill("mur", x, 3, z, x, h, z)
    creneaux(g, pts, h + 1)


# --- château ---------------------------------------------------------------------------
def gen_chateau(style="medieval", taille="grand", rng=None, ref=None):
    rng = rng or random.Random(0)
    ref = ref or references.choisir("chateau", style, rng)
    if ref and ref["id"] in batisses.DEDIEES:
        return batisses.DEDIEES[ref["id"]](rng)
    st = references.palette(ref) if ref else dict(STYLES[style])
    if ref and ref.get("plan") == "japonais":
        return gen_tenshu(st, taille, ref)
    t = TAILLE[taille]
    k = (ref or {}).get("haut", 1.2)
    rondes = (ref or {}).get("tours", "rondes") == "rondes"
    coiffe = (ref or {}).get("coiffe", "fleche")
    C = (ref or {}).get("cour", 21) + 4 * (t - 2)       # côté de la cour
    C = max(11, C | 1)
    Hw = int(8 * k)                                      # courtines
    Ht = Hw + 6                                          # tours d'angle
    R = 3 if C < 25 else 4
    L = 11                                               # profondeur du logis
    et = max(2, round(2 * k) + (t >= 2))                 # étages du logis
    Hl = et * 5
    m = R + 3
    X, Z = C + 2 * m, C + 2 * m + 6
    Y = int(max(Ht, Hl + 12) * 1.0 + 30 * k)
    g = Gen((X, Y, Z), st)
    x0, z0, x1, z1 = m, m, m + C - 1, m + C - 1
    cx = (x0 + x1) // 2
    # socle + cour pavée
    g.fill("base", x0, 0, z0, x1, 0, z1)
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            g.put("chemin" if (x * 7 + z * 3) % 5 else "base", x, 0, z)
    # courtines
    pts = [(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if x in (x0, x1) or z in (z0, z1)]
    mur_crenele(g, pts, Hw)
    g.fill("plafond", x0 + 1, Hw, z0 + 1, x1 - 1, Hw, z0 + 1)  # chemin de ronde
    g.fill("plafond", x0 + 1, Hw, z1 - 1, x1 - 1, Hw, z1 - 1)
    g.fill("plafond", x0 + 1, Hw, z0 + 1, x0 + 1, Hw, z1 - 1)
    g.fill("plafond", x1 - 1, Hw, z0 + 1, x1 - 1, Hw, z1 - 1)
    # porte fortifiée (sud) : passage, herse, deux tourelles
    g.fill("air", cx - 1, 1, z1, cx + 1, 4, z1)
    g.fill("iron_bars", cx - 1, 4, z1, cx + 1, 4, z1)
    g.fill("accent", cx - 2, 5, z1, cx + 2, 5, z1)
    for dx in (-4, 4):
        if rondes:
            tour_ronde(g, cx + dx, z1, 2, Hw + 3, coiffe, etages=False)
        else:
            tour_carree(g, cx + dx - 2, z1 - 2, 5, Hw + 3, coiffe)
    g.fill("air", cx - 1, 1, z1 - 1, cx + 1, 4, z1 + 1)
    g.fill("chemin", cx - 1, 0, z1 + 1, cx + 1, 0, Z - 1)
    for x in (cx - 2, cx + 2):
        g.put("lumiere", x, 3, z1 + 1)
    # tours d'angle
    for (tx, tz) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        if rondes:
            tour_ronde(g, tx, tz, R, Ht, coiffe)
        else:
            tour_carree(g, tx - R, tz - R, 2 * R + 1, Ht, coiffe)
    # logis contre la courtine nord
    lx0, lz0, lx1, lz1 = x0 + 1, z0 + 1, x1 - 1, z0 + L
    g.fill("mur", lx0, 1, lz0, lx1, Hl, lz1, hollow=True)
    g.fill("base", lx0, 1, lz1, lx1, 2, lz1)
    for f in range(et):
        yb = f * 5
        g.fill("sol", lx0 + 1, yb, lz0 + 1, lx1 - 1, yb, lz1 - 1)
        for x in range(lx0 + 2, lx1 - 1, 3):
            g.fill("vitre2" if f == 0 else "vitre", x, yb + 2, lz1, x, yb + 4 - (f > 0), lz1)
        for z in range(lz0 + 2, lz1 - 1, 3):
            g.fill("vitre", lx0, yb + 2, z, lx0, yb + 3, z); g.fill("vitre", lx1, yb + 2, z, lx1, yb + 3, z)
    g.fill("plafond", lx0 + 1, Hl, lz0 + 1, lx1 - 1, Hl, lz1 - 1)
    g.roof(lx0, lz0, lx1, lz1, Hl, axis="x")
    g.fill("air", cx - 1, 1, lz1, cx + 1, 3, lz1)
    g.door(cx - 1, 1, lz1); g.door(cx + 1, 1, lz1)
    # grande salle (rez) : table du banquet, trône, cheminée, bannières, lustres
    banc = stairs(g.st["banc"])
    g.fill("tapis", lx0 + 2, 1, lz0 + 2, lx1 - 2, 1, lz1 - 1)
    for x in range(lx0 + 4, lx1 - 3):
        g.put("dark_oak_slab", x, 1, lz0 + L // 2, type="top")
        g.put(banc, x, 1, lz0 + L // 2 - 1, facing="north")
        g.put(banc, x, 1, lz0 + L // 2 + 1, facing="south")
        if x % 3 == 0:
            g.put("candle", x, 2, lz0 + L // 2, candles="3", lit="true")
    g.fill("accent", lx0 + 1, 1, lz0 + L // 2 - 1, lx0 + 1, 1, lz0 + L // 2 + 1)
    g.put(g.blk(stairs(g.st["corniche"]) if g.st["corniche"].endswith("_stairs") else "quartz_stairs", facing="west"),
          lx0 + 2, 1, lz0 + L // 2)
    g.put("red_banner", lx0 + 1, 2, lz0 + L // 2 + 2, rotation="4")
    g.fill("base", lx1 - 1, 1, lz0 + L // 2 - 1, lx1 - 1, 3, lz0 + L // 2 + 1)
    g.put("campfire", lx1 - 1, 1, lz0 + L // 2, signal_fire="false")
    for x in range(lx0 + 3, lx1 - 2, 2):
        g.put("red_wall_banner", x, 4, lz0 + 1, facing="south")
    for x in range(lx0 + 5, lx1 - 4, 6):
        g.hang(x, 4, lz0 + L // 2)
    # étages : chambres et bibliothèque
    for f in range(1, et):
        yb = f * 5
        for x in range(lx0 + 2, lx1 - 2, 6):
            col = ["red", "blue", "purple", "green"][(x + f) % 4]
            g.put(f"{col}_bed", x, yb + 1, lz0 + 1, facing="north", part="head")
            g.put(f"{col}_bed", x, yb + 1, lz0 + 2, facing="north", part="foot")
            g.put("chest", x + 1, yb + 1, lz0 + 1, facing="south")
            g.put("lantern", x - 1, yb + 1, lz0 + 1)
            g.fill(f"{col}_carpet", x - 1, yb + 1, lz0 + 3, x + 1, yb + 1, lz0 + 4)
        if f == et - 1:
            g.fill("bookshelf", lx0 + 1, yb + 1, lz1 - 2, lx1 - 1, yb + 3, lz1 - 2)
            g.fill("air", cx - 1, yb + 1, lz1 - 2, cx + 1, yb + 3, lz1 - 2)
            g.put("lectern", cx, yb + 1, lz1 - 4, facing="south")
        for y in range(yb - 4, yb + 1):
            g.put("ladder", lx0 + 1, y, lz1 - 1, facing="north")
        g.hang(cx, yb + 4, lz0 + L // 2)
    # donjon : grande tour carrée qui domine le logis
    s = 7 if C < 25 else 9
    Hd = Hl + 8 + int(8 * k)
    tour_carree(g, cx - s // 2, lz0 + 1, s, Hd, "fleche" if coiffe == "creneaux" else coiffe) \
        if not rondes else tour_ronde(g, cx, lz0 + s // 2, s // 2, Hd, coiffe)
    # tourelles en plus (plan grappe) : plus hautes, plus fines
    if (ref or {}).get("plan") == "grappe":
        for (tx, tz, hh) in ((lx0 + 3, lz1, Hl + 7), (lx1 - 3, lz1, Hl + 9), (x0 + 3, z0 + L + 6, Hw + 9),
                             (x1 - 3, z0 + L + 6, Hw + 11)):
            tour_ronde(g, tx, tz, 2, hh, coiffe if coiffe != "creneaux" else "fleche", etages=False)
    # cour : puits, écurie, réserves
    wx, wz = cx, (lz1 + z1) // 2 + 1
    g.fill("base", wx - 1, 1, wz - 1, wx + 1, 1, wz + 1, hollow=True)
    g.put("water", wx, 1, wz)
    for x, z in ((wx - 1, wz - 1), (wx + 1, wz + 1), (wx - 1, wz + 1), (wx + 1, wz - 1)):
        g.fill("oak_fence", x, 2, z, x, 3, z)
    g.fill(slab(g.st["toit"]), wx - 1, 4, wz - 1, wx + 1, 4, wz + 1)
    for z in range(lz1 + 3, z1 - 2, 2):
        g.put("hay_block", x0 + 2, 1, z); g.put("barrel", x1 - 2, 1, z, facing="up")
        g.put("oak_fence", x0 + 4, 1, z)
    g.fill(slab(g.st["toit"]), x0 + 1, 4, lz1 + 2, x0 + 4, 4, z1 - 2, type="bottom")
    for z in range(lz1 + 2, z1 - 1, 3):
        g.fill("oak_fence", x0 + 4, 1, z, x0 + 4, 3, z)
    return g.v


def gen_tenshu(st, taille="grand", ref=None):
    """Château japonais (Himeji, Matsumoto) : socle de pierre en talus, donjon à toits étagés."""
    t = TAILLE[taille]
    k = (ref or {}).get("haut", 1.0)
    B = 19 + 4 * t                       # socle
    n = 4 + (t >= 2)                     # étages
    m = 6
    X = Z = B + 2 * m
    Y = 8 + n * 6 + 14
    g = Gen((X, Y, Z), st)
    x0 = z0 = m
    # enceinte basse + cour de gravier
    g.fill("chemin", 1, 0, 1, X - 2, 0, Z - 2)
    pts = [(x, z) for x in range(1, X - 1) for z in range(1, Z - 1) if x in (1, X - 2) or z in (1, Z - 2)]
    for x, z in pts:
        g.fill("base", x, 1, z, x, 3, z)
        g.put(slab(st["toit"]), x, 4, z)
    g.fill("air", X // 2 - 1, 1, Z - 2, X // 2 + 1, 3, Z - 2)
    # socle en talus
    hs = 6
    for y in range(1, hs + 1):
        d = (hs - y) // 2
        g.fill("base", x0 - d, y, z0 - d, x0 + B - 1 + d, y, z0 + B - 1 + d)
    # étages qui rétrécissent, toits débordants
    y = hs + 1
    w = B - 2
    xa = x0 + 1
    for f in range(n):
        h = 4 if f < n - 1 else 5
        g.fill("mur", xa, y, xa, xa + w - 1, y + h - 1, xa + w - 1, hollow=True)
        for c in (xa, xa + w - 1):
            for d in (xa, xa + w - 1):
                g.fill("cadre", c, y, d, c, y + h - 1, d)
        for a in range(xa + 2, xa + w - 2, 3):
            for b in (xa, xa + w - 1):
                g.put("vitre", a, y + 2, b); g.put("vitre", b, y + 2, a)
        g.fill("sol", xa + 1, y - 1, xa + 1, xa + w - 2, y - 1, xa + w - 2)
        g.hang(xa + w // 2, y + h - 1, xa + w // 2)
        g.put("ladder", xa + 1, y, xa + 1, facing="south")
        # toit en auvent tout autour (débord 2)
        yr = y + h
        es = stairs(st["toit"])
        for e in range(2):
            lo, hi = xa - 2 + e, xa + w + 1 - e
            for a in range(lo, hi + 1):
                g.put(es, a, yr + e, lo, facing="south"); g.put(es, a, yr + e, hi, facing="north")
                g.put(es, lo, yr + e, a, facing="east"); g.put(es, hi, yr + e, a, facing="west")
        g.fill("toit_plein", xa, yr + 1, xa, xa + w - 1, yr + 1, xa + w - 1)
        y = yr + 2
        w = max(5, w - 4)
        xa = x0 + 1 + (B - 2 - w) // 2
    g.cap("pyramide", xa, xa, w, y)
    g.put("gold_block", x0 + B // 2, y + w // 2 + 1, x0 + B // 2)
    # escalier d'accès sur le talus
    cx = x0 + B // 2
    for i in range(hs):
        g.fill(g.blk(stairs(st["toit"]), facing="north"), cx - 1, i + 1, z0 + B - 1 + (hs - i) // 2 + 1, cx + 1, i + 1,
               z0 + B - 1 + (hs - i) // 2 + 1)
    g.door(cx, hs + 1, x0 + B - 2)
    return g.v


# --- ville / village ---------------------------------------------------------------------
def toit_plein(t):
    if t in ("dark_oak", "spruce", "oak", "birch", "cherry", "bamboo", "acacia", "jungle", "mangrove"):
        return t + "_planks"
    if t in ("deepslate_tile", "mud_brick", "tuff_brick", "stone_brick", "deepslate_brick"):
        return t + "s"
    return t  # granite, smooth_sandstone, quartz… : le bloc porte le même nom


def _style_maison(base, ref, rng):
    st = dict(base)
    if ref and ref.get("murs"):
        st["mur"] = rng.choice(ref["murs"])
    if ref and ref.get("toits"):
        t = rng.choice(ref["toits"])
        st["toit"], st["toit_plein"] = t, toit_plein(t)
    return st


def _coller(g, v, px, pz, occ=None, marge=1):
    for (x, y, z), b in v.cells.items():
        if b.name != "air" or y > 0:
            g.put(b, px + x, y, pz + z)
    if occ is not None:
        w, _, l = v.size
        for x in range(px - marge, px + w + marge):
            for z in range(pz - marge, pz + l + marge):
                occ.add((x, z))


def _vers(face):
    return {"sud": (0, 1), "nord": (0, -1), "est": (1, 0), "ouest": (-1, 0)}[face]


def gen_ville(prog, rng=None):
    """Recommence avec une enceinte plus large tant que toutes les maisons n'ont pas leur place."""
    graine = (rng or random.Random(0)).random()
    for essai in range(4):
        v = _gen_ville(prog, random.Random(graine), 1.1 + 0.2 * essai)
        if v.info["maisons"] >= prog.get("maisons", 0) * 0.95:
            break
    return v


def _gen_ville(prog, rng, ech):
    """prog : {echelle: ville|village, style, maisons, cathedrale, chateau, guilde, tour,
               remparts: cercle|carre|aucun, reference}."""
    rng = rng or random.Random(0)
    style = prog.get("style", "medieval")
    ref = references.choisir("ville", style, rng, prog.get("reference"))
    base = references.palette(ref) if ref else dict(STYLES[style])
    if ref and ref.get("base") != style and not prog.get("reference"):
        base = dict(STYLES[style])  # style demandé prioritaire, variété de murs de la référence
    village = prog.get("echelle") == "village"
    n = prog.get("maisons", 12 if village else 40)
    remparts = prog.get("remparts") or ("aucun" if village else (ref or {}).get("remparts", "cercle"))
    if remparts == "aucun" and not village and prog.get("remparts") is None:
        remparts = "cercle"
    etmax = (ref or {}).get("etages", 2)
    # monuments générés d'abord (on connaît leur emprise)
    monuments = []
    for _ in range(prog.get("cathedrale", 0)):
        r2 = references.choisir("cathedrale", style, rng, prog.get("ref_cathedrale"))
        st2 = references.palette(r2) if r2 else style
        if r2 and r2["id"] in batisses.DEDIEES:
            monuments.append(("cathedrale", _sans_air(batisses.DEDIEES[r2["id"]](rng)), r2))
            continue
        v = gen.gen_cathedrale(st2, (r2 or {}).get("taille", "grand") if not village else "moyen", rng) \
            if isinstance(st2, str) else _cathedrale_ref(r2, village, rng)
        monuments.append(("cathedrale", _sans_air(v), r2))
    for _ in range(prog.get("chateau", 0)):
        r2 = references.choisir("chateau", style, rng, prog.get("ref_chateau"))
        monuments.append(("chateau", _sans_air(gen_chateau(style, "moyen" if village else "grand", rng, r2)), r2))
    for _ in range(prog.get("guilde", 0)):
        monuments.append(("guilde", _sans_air(gen.gen_maison(style, "moyen", rng=rng, kind="guilde")), None))
    for _ in range(prog.get("tour", 0)):
        monuments.append(("tour", _sans_air(gen.gen_tour(style, "moyen", rng)), None))
    aire = n * (230 if village else 170) + sum((v.size[0] + 6) * (v.size[2] + 6) for _, v, _ in monuments) + 700
    R = int(math.sqrt(aire / math.pi) * ech) + 4
    hmax = max([v.size[1] for _, v, _ in monuments] + [30])
    D = 2 * R + 25
    g = Gen((D, hmax + 2, D), base, clear=False)  # grande carte : pas d'air partout (trop lourd)
    c = D // 2
    occ = set()
    g.fill("grass_block", 0, 0, 0, D - 1, 0, D - 1)
    route = "chemin" if not village else "dirt_path"
    # place centrale
    P = 7 if not village else 5
    g.disc("cobblestone" if style in ("medieval", "nordique", "gothique") else "chemin", c, c, P, 0)
    for x in range(c - P - 1, c + P + 2):
        for z in range(c - P - 1, c + P + 2):
            if math.hypot(x - c, z - c) <= P + 1:
                occ.add((x, z))
    _fontaine(g, c, c, base)
    # rues rayonnantes vers les portes + rue circulaire
    nr = 4 if n < 30 else 6
    a0 = rng.random() * math.pi / nr
    angles = [a0 + i * 2 * math.pi / nr for i in range(nr)]
    rues = set()
    for a in angles:
        for d10 in range(P * 10, (R + 12) * 10):
            d = d10 / 10
            x, z = c + d * math.cos(a), c + d * math.sin(a)
            for ox in (-1, 0, 1):
                for oz in (-1, 0, 1):
                    rues.add((round(x) + ox, round(z) + oz))
    anneaux = [int(R * 0.5)] + ([int(R * 0.8)] if R > 45 else [])
    for Ra in anneaux:
        for i in range(int(2 * math.pi * Ra * 2)):
            a = i / (2 * Ra)
            for dd in (-1, 0, 1):
                rues.add((round(c + (Ra + dd) * math.cos(a)), round(c + (Ra + dd) * math.sin(a))))
    for x, z in rues:
        if 0 <= x < D and 0 <= z < D and math.hypot(x - c, z - c) > P:
            g.put(route, x, 0, z)
    # monuments : cathédrale contre la place, château au bord, guilde sur la place
    def placer(v, dist, ang, strict=True):
        w, _, l = v.size
        dx, dz = math.cos(ang), math.sin(ang)
        face = ("ouest" if dx > 0 else "est") if abs(dx) > abs(dz) else ("nord" if dz > 0 else "sud")
        vr = v.rotated(_ROT[face])
        w, _, l = vr.size
        for extra in range(0, R, 2):
            px = round(c + (dist + extra) * dx - w / 2)
            pz = round(c + (dist + extra) * dz - l / 2)
            if all((x, z) not in occ and (not strict or (x, z) not in rues)
                   for x in range(px, px + w) for z in range(pz, pz + l)) \
                    and 0 <= px and 0 <= pz and px + w < D and pz + l < D:
                _coller(g, vr, px, pz, occ, 2)
                return True
        return strict and placer(v, dist, ang, False)
    libres = [a + math.pi / nr for a in angles]  # entre deux rues
    rng.shuffle(libres)
    for i, (typ, v, _) in enumerate(sorted(monuments, key=lambda m: -m[1].size[0] * m[1].size[2])):
        ang = libres[i % len(libres)] + (i // len(libres)) * 0.3
        dist = {"chateau": R * 0.62, "cathedrale": P + max(v.size[0], v.size[2]) / 2 + 2}.get(typ, P + 8)
        placer(v, dist, ang)
    # maisons le long des rues, façade vers la rue
    places = 0
    essais = 0
    cand = []
    for a in angles:
        for d in range(P + 6, R - 2, 2):
            for cote in (-1, 1):
                cand.append(("radiale", a, d, cote))
    for Ra in anneaux:
        for i in range(int(2 * math.pi * Ra / 2)):
            a = i * 2 / Ra
            for cote in (-1, 1):
                cand.append(("cercle", a, Ra, cote))
    rng.shuffle(cand)
    cand.sort(key=lambda k: k[2] + rng.random() * 8)  # le centre d'abord
    for kind, a, d, cote in cand:
        if places >= n or essais > 4000:
            break
        essais += 1
        w, l = rng.choice([5, 7, 7, 9]), rng.choice([7, 9, 9, 11])
        et = 1 + (rng.random() < 0.6) + (etmax >= 3 and d < R * 0.5 and rng.random() < 0.5)
        if village:
            et = 1 + (rng.random() < 0.3)
        if kind == "radiale":
            rx, rz = math.cos(a), math.sin(a)
            nx, nz = -rz * cote, rx * cote                 # normale : de la rue vers la maison
            mx, mz = c + d * rx + nx * (3.5 + l / 2), c + d * rz + nz * (3.5 + l / 2)
        else:
            nx, nz = math.cos(a) * cote, math.sin(a) * cote
            mx, mz = c + d * math.cos(a) + nx * (3.5 + l / 2), c + d * math.sin(a) + nz * (3.5 + l / 2)
        # la façade regarde vers -normale (la rue)
        fx, fz = -nx, -nz
        face = ("est" if fx > 0 else "ouest") if abs(fx) > abs(fz) else ("sud" if fz > 0 else "nord")
        W, L = (l + 2, w + 2) if face in ("est", "ouest") else (w + 2, l + 2)
        px, pz = round(mx - W / 2), round(mz - L / 2)
        if math.hypot(mx - c, mz - c) + max(W, L) / 2 > R - 3:
            continue
        if any((x, z) in occ or (x, z) in rues for x in range(px, px + W) for z in range(pz, pz + L)):
            continue
        h = Gen((w + 2, et * 4 + max(w, l) // 2 + 6, l + 2), _style_maison(base, ref, rng), clear=False)
        maison(h, 1, 1, w, l, et, "maison", rng)
        vr = h.v.rotated(_ROT[face])
        _coller(g, vr, px, pz, occ, 0)
        # petit chemin de la porte à la rue
        ddx, ddz = _vers(face)
        sx, sz = px + W // 2 + ddx * (W // 2 + 1), pz + L // 2 + ddz * (L // 2 + 1)
        for s in range(4):
            if (sx + ddx * s, sz + ddz * s) in rues:
                break
            g.put(route, sx + ddx * s, 0, sz + ddz * s)
        places += 1
    # remparts
    if remparts in ("cercle", "carre"):
        _remparts(g, c, R, remparts, angles, base, ref)
    # alentours : champs (village) ou arbres
    _alentours(g, c, R, D, village, rng, occ)
    v = g.v
    v.info = {"maisons": places, "reference": (ref or {}).get("nom"),
              "monuments": [(t, (r or {}).get("nom")) for t, _, r in monuments]}
    return v


def _sans_air(v):
    """Retire l'air de dégagement (inutile au milieu d'une ville, et lent à tourner)."""
    r = Volume(v.size)
    r.cells = {p: b for p, b in v.cells.items() if b.name != "air"}
    return r


def _cathedrale_ref(r2, village, rng):
    st = references.palette(r2)
    st["coiffe"] = r2.get("coiffe", st.get("coiffe"))
    return gen.gen_cathedrale(st, "moyen" if village else r2.get("taille", "grand"), rng)


def _fontaine(g, cx, cz, st):
    g.disc("base", cx, cz, 2.6, 1, ring=True)
    g.disc("water", cx, cz, 1.8, 1)
    g.fill("base", cx, 1, cz, cx, 3, cz)
    g.put("water", cx, 4, cz)
    for dx, dz in ((-5, -5), (5, 5), (-5, 5), (5, -5)):
        g.fill("oak_fence", cx + dx, 1, cz + dz, cx + dx, 2, cz + dz)
        g.put("lumiere", cx + dx, 3, cz + dz)


def _remparts(g, c, R, forme, angles, st, ref):
    Hw = 8
    coiffe = (ref or {}).get("tours_coiffe", "fleche")
    portes = [(round(c + R * math.cos(a)), round(c + R * math.sin(a))) for a in angles]
    if forme == "cercle":
        pts = set()
        for i in range(int(2 * math.pi * R * 3)):
            a = i / (3 * R)
            for dr in (0, 1):
                pts.add((round(c + (R + dr) * math.cos(a)), round(c + (R + dr) * math.sin(a))))
        tours = [(c + R * math.cos(i * 2 * math.pi / max(6, R // 6)), c + R * math.sin(i * 2 * math.pi / max(6, R // 6)))
                 for i in range(max(6, R // 6))]
    else:
        pts = {(x, z) for x in range(c - R, c + R + 1) for z in range(c - R, c + R + 1)
               if max(abs(x - c), abs(z - c)) in (R, R - 1)}
        tours = [(c + dx, c + dz) for dx in (-R, R) for dz in (-R, R)] + \
                [(c + dx, c) for dx in (-R, R)] + [(c, c + dz) for dz in (-R, R)]
        portes = [(c + round(R * math.cos(a) / max(abs(math.cos(a)), abs(math.sin(a)))),
                   c + round(R * math.sin(a) / max(abs(math.cos(a)), abs(math.sin(a))))) for a in angles]
    trous = set()
    for px, pz in portes:
        for x in range(px - 2, px + 3):
            for z in range(pz - 2, pz + 3):
                trous.add((x, z))
    murs = [p for p in pts if p not in trous]
    for x, z in murs:
        g.fill("base", x, 1, z, x, 2, z)
        g.fill("mur" if st.get("mur") not in ("white_terracotta",) else "base", x, 3, z, x, Hw, z)
    creneaux(g, murs, Hw + 1)
    for x, z in tours:
        tour_ronde(g, x, z, 3, Hw + 5, coiffe, etages=False)
    for px, pz in portes:  # porte : linteau + herse + deux tourelles
        for x in range(px - 2, px + 3):
            for z in range(pz - 2, pz + 3):
                if (x, z) in pts:
                    g.fill("base", x, 6, z, x, Hw, z)
                    g.put("iron_bars", x, 5, z)
        g.put("lumiere", px, 4, pz)


def _alentours(g, c, R, D, village, rng, occ):
    for _ in range(int(D * D / (90 if village else 160))):
        x, z = rng.randrange(2, D - 2), rng.randrange(2, D - 2)
        d = math.hypot(x - c, z - c)
        if d < R + 4 or (x, z) in occ:
            continue
        if village and d < R + 18 and rng.random() < 0.5:
            for i in range(5):
                for j in range(5):
                    if g.get(x + i, 1, z + j) in (None,) or g.get(x + i, 1, z + j).name == "air":
                        g.put("farmland", x + i, 0, z + j, moisture="7")
                        g.put(rng.choice(["wheat", "carrots", "potatoes"]), x + i, 1, z + j, age="7")
            continue
        # arbre
        h = rng.randint(4, 6)
        g.fill("oak_log", x, 1, z, x, h, z)
        for y in range(h - 1, h + 2):
            g.disc("oak_leaves", x, z, 2.2 if y < h + 1 else 1.2, y, persistent="true")
        g.put("oak_log", x, h, z)
