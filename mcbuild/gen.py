"""Générateurs paramétriques : une demande courte -> un bâtiment complet en < 1 s.

Repère : x = est, y = haut, z = sud ; façade au sud. y = 0 = couche du sol
(fondations, chemins) : la fonction du datapack pose le modèle à ~ ~-1 ~.
"""
import itertools
import math
import random
from functools import lru_cache

from . import blocks as B
from .plan import Volume
from .styles import STYLES, slab, stairs

SIZES = {"mini": -1, "petit": 0, "moyen": 1, "grand": 2, "immense": 3}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}


@lru_cache(maxsize=None)
def _parse(txt):
    return B.parse(txt)


class Gen:
    def __init__(self, size, style, clear=True):
        self.v = Volume(size)
        self.st = STYLES[style] if isinstance(style, str) else style
        if clear:  # dégage le terrain au-dessus du sol (arbres, herbes)
            self.v.cells = dict.fromkeys(itertools.product(range(size[0]), range(1, size[1]), range(size[2])), B.AIR)

    def blk(self, k, **kw):
        b = _parse(self.st.get(k, k))
        if k in self.st:   # poteau en bois ou en pierre selon le style : l'orientation n'existe pas toujours
            kw = {a: c for a, c in kw.items() if a in b.props}
        return b.with_props(**kw) if kw else b

    def put(self, k, x, y, z, **kw):
        w, h, l = self.v.size
        if 0 <= x < w and 0 <= y < h and 0 <= z < l:
            self.v.cells[(x, y, z)] = k if isinstance(k, B.Block) else self.blk(k, **kw)

    def fill(self, k, x0, y0, z0, x1, y1, z1, hollow=False, **kw):
        b = k if isinstance(k, B.Block) else self.blk(k, **kw)
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                if hollow and x not in (x0, x1) and z not in (z0, z1):
                    continue
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    self.put(b, x, y, z)

    def get(self, x, y, z):
        return self.v.get(x, y, z)

    # --- formes -------------------------------------------------------------
    def roof(self, x0, z0, x1, z1, y, axis="z", over=1, gable="mur"):
        """Toit à deux pans, faîtage selon axis ; pignons remplis avec `gable`."""
        st, sl = stairs(self.st["toit"]), slab(self.st["toit"])
        if axis == "z":
            a0, a1, t0, t1, up = x0 - over, x1 + over, z0 - over, z1 + over, ("east", "west")
            P = lambda a, yy, t: (a, yy, t)
            ends, inner = (z0, z1), (x0, x1)
        else:
            a0, a1, t0, t1, up = z0 - over, z1 + over, x0 - over, x1 + over, ("south", "north")
            P = lambda a, yy, t: (t, yy, a)
            ends, inner = (x0, x1), (z0, z1)
        span = a1 - a0 + 1
        for i in range(span // 2):
            lo, hi, yy = a0 + i, a1 - i, y + i
            for t in range(t0, t1 + 1):
                self.put(st, *P(lo, yy, t), facing=up[0])
                self.put(st, *P(hi, yy, t), facing=up[1])
            for a in range(max(lo + 1, inner[0]), min(hi - 1, inner[1]) + 1):
                for t in ends:
                    self.put(gable, *P(a, yy, t))
        if span % 2:
            for t in range(t0, t1 + 1):
                self.put(sl, *P(a0 + span // 2, y + span // 2, t))
        return y + span // 2  # hauteur du faîtage

    def disc(self, k, cx, cz, r, y, ring=False, **kw):
        """Disque (ou anneau) de rayon r centré sur (cx+.5, cz+.5) ; cx,cz peuvent être x.5."""
        for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
            for z in range(math.floor(cz - r), math.ceil(cz + r) + 1):
                d = math.hypot(x - cx, z - cz)
                if d <= r + .35 and (not ring or d > r - .75):
                    self.put(k, x, y, z, **kw)

    def dome(self, cx, cz, r, y):
        rad = [math.sqrt(max(r * r - dy * dy, 0)) for dy in range(r + 2)]
        for dy in range(r + 1):
            th = max(.75, rad[dy] - rad[dy + 1] + .6)
            for x in range(math.floor(cx - r) - 1, math.ceil(cx + r) + 2):
                for z in range(math.floor(cz - r) - 1, math.ceil(cz + r) + 2):
                    d = math.hypot(x - cx, z - cz)
                    if rad[dy] - th < d <= rad[dy] + .35:
                        self.put("dome", x, y + dy, z)
        return y + r

    def cap(self, kind, x0, z0, size, y):
        """Coiffe de tour carrée size×size posée à y : oignon, fleche, pyramide. Renvoie le sommet."""
        cx, cz = x0 + (size - 1) / 2, z0 + (size - 1) / 2
        if kind == "oignon":
            h = size / 2
            prof = [h * k for k in (.8, 1.1, 1.2, 1.1, .9, .6, .35, .2, 0)]
            for i, r in enumerate(prof):
                self.disc("dome", cx, cz, max(r, 0), y + i)
            top = y + len(prof)
            self.put("lightning_rod", round(cx), top, round(cz))
            return top + 1
        st = stairs(self.st["dome_esc"] if kind == "oignon" else self.st["toit"])
        steep = 2 if kind == "fleche" else 1
        yy, lo, hi = y, 0, size - 1
        while lo < hi:
            for _ in range(steep):
                for a in range(lo, hi + 1):
                    self.put(st, x0 + a, yy, z0 + lo, facing="south")
                    self.put(st, x0 + a, yy, z0 + hi, facing="north")
                    self.put(st, x0 + lo, yy, z0 + a, facing="east")
                    self.put(st, x0 + hi, yy, z0 + a, facing="west")
                self.fill("toit_plein", x0 + lo + 1, yy, z0 + lo + 1, x0 + hi - 1, yy, z0 + hi - 1)
                yy += 1
            lo, hi = lo + 1, hi - 1
        if lo == hi:
            self.put("toit_plein", x0 + lo, yy, z0 + lo)
            yy += 1
        self.put("lightning_rod" if kind == "fleche" else "accent", round(cx), yy, round(cz))
        return yy + 1

    def door(self, x, y, z, facing="south"):
        self.put("porte", x, y, z, facing=facing, half="lower")
        self.put("porte", x, y + 1, z, facing=facing, half="upper")

    def hang(self, x, ytop, z, n=1):
        """Lustre : n chaînes sous le plafond puis une lanterne suspendue."""
        for i in range(n):
            self.put("chain", x, ytop - i, z)
        self.put("lumiere", x, ytop - n, z, hanging="true")


# --- archétypes ---------------------------------------------------------------
def gen_tour(style, taille="moyen", rng=None):
    t = SIZES[taille]
    s, et = [5, 7, 9, 11, 5][t], [3, 4, 5, 7, 2][t]
    H = et * 5
    g = Gen((s + 2, H + s * 2 + 6, s + 2), style)
    x0, x1 = 1, s
    g.fill("base", x0, 0, x0, x1, 0, x1)
    g.fill("base", x0, 1, x0, x1, 3, x1, hollow=True)
    g.fill("mur", x0, 4, x0, x1, H, x1, hollow=True)
    for c in (x0, x1):
        for d in (x0, x1):
            g.fill("cadre", c, 1, d, c, H, d)
    for f in range(et):
        yb = f * 5
        if f:
            g.fill("sol", x0 + 1, yb, x0 + 1, x1 - 1, yb, x1 - 1)
        for y in (yb + 2, yb + 3):
            for m in (x0, x1):
                g.put("vitre", s // 2 + 1, y, m); g.put("vitre", m, y, s // 2 + 1)
        g.hang(s // 2 + 1, yb + 4, s // 2 + 1)
        g.put("barrel", x1 - 1, yb + 1, x1 - 1, facing="up")
    for y in range(1, H):
        g.put("ladder", x0 + 1, y, x0 + 1, facing="south")
    g.fill("corniche", x0 - 1, H, x0 - 1, x1 + 1, H, x1 + 1, hollow=True, half="top")
    for a in range(x0 - 1, x1 + 2):  # créneaux tournés vers l'extérieur
        g.put("corniche", a, H, x0 - 1, facing="south", half="top"); g.put("corniche", a, H, x1 + 1, facing="north", half="top")
        g.put("corniche", x0 - 1, H, a, facing="east", half="top"); g.put("corniche", x1 + 1, H, a, facing="west", half="top")
    g.fill("plafond", x0, H, x0, x1, H, x1)
    g.door(s // 2 + 1, 1, x1)
    g.cap(g.st["coiffe"], x0, x0, s, H + 1)
    return g.v


def gen_cathedrale(style, taille="grand", rng=None):
    t = SIZES[taille]
    W = [9, 11, 13, 17, 7][t]            # largeur de nef (impaire)
    H = [8, 10, 12, 15, 7][t]            # hauteur des murs
    N = [13, 17, 21, 29, 9][t]           # longueur de nef
    r, T, C, m = W // 2, (W + 1) // 2, W // 2, 2
    tw = 5 if W <= 11 else 7          # tours de façade
    st = g_st = STYLES[style] if isinstance(style, str) else style  # palette d'une référence
    if not isinstance(style, str):
        style = "gothique" if "purple" in st.get("vitre2", "") else st.get("nom", "ref")
    coiffe = st["coiffe"]
    X = m + T + W + T + m
    za = m + r                         # centre de l'abside
    zx0 = za + C                       # croisée
    zf = zx0 + W + N - 1               # façade
    Z = zf + 1 + m + 2
    x0, x1 = m + T, m + T + W - 1
    cx, czx = x0 + r, zx0 + r
    Ht = H + r + 3                     # tour de croisée
    R = (W + 2) // 2
    Hk = H + r + 5                     # tours de façade
    Y = max(Ht + max(R + 7, W + 6), Hk + tw + 10)
    g = Gen((X, Y, Z), g_st)
    # fondations + sol en damier
    g.fill("base", x0 - T, 0, zx0, x1 + T, 0, zx0 + W - 1)
    g.fill("base", x0, 0, za, x1, 0, zf)
    g.disc("base", cx, za, r, 0)
    for x in range(x0 - T + 1, x1 + T):
        for z in range(za - r + 1, zf):
            if g.get(x, 0, z) is not None and g.get(x, 0, z).name != "air":
                g.put("sol" if (x + z) % 2 else "sol2", x, 0, z)
    # murs : nef+chœur, transept, abside
    g.fill("mur", x0, 1, za, x1, H, zf, hollow=True)
    g.fill("mur", x0 - T, 1, zx0, x1 + T, H, zx0 + W - 1, hollow=True)
    for y in range(1, H + 1):
        g.disc("mur", cx, za, r, y, ring=True)
    g.fill("air", x0 + 1, 1, za, x1 - 1, H - 1, zf - 1)
    g.fill("air", x0 - T + 1, 1, zx0 + 1, x1 + T - 1, H - 1, zx0 + W - 2)
    for y in range(1, H):
        g.disc("air", cx, za, r - 1, y)
    g.fill("base", x0, 1, za, x1, 1, zf, hollow=True)  # plinthe
    g.fill("base", x0 - T, 1, zx0, x1 + T, 1, zx0 + W - 1, hollow=True)
    g.fill("air", x0 + 1, 1, za, x1 - 1, 1, zf - 1); g.fill("air", x0 - T + 1, 1, zx0 + 1, x1 + T - 1, 1, zx0 + W - 2)
    for y in range(1, H):
        g.disc("air", cx, za, r - 1, y)
    # plafonds
    g.fill("plafond", x0 + 1, H, za, x1 - 1, H, zf - 1)
    g.fill("plafond", x0 - T + 1, H, zx0 + 1, x1 + T - 1, H, zx0 + W - 2)
    g.disc("plafond", cx, za, r - 1, H)
    # toits (nef/chœur selon z, transept selon x, demi-cône sur l'abside)
    g.roof(x0, za, x1, zf, H, "z")
    g.roof(x0 - T, zx0, x1 + T, zx0 + W - 1, H, "x")
    for i in range(r + 1):
        for x in range(x0 - 1, x1 + 2):
            for z in range(za - r - 1, za):
                d = math.hypot(x - cx, z - za)
                if r - i - .5 <= d < r - i + 1.5 and g.get(x, H + i, z) in (None, g.blk("air")):
                    g.put("toit_plein", x, H + i, z)
    # contreforts / pilastres le long de la nef
    for z in list(range(zx0 + W + 2, zf - tw, 4)) + list(range(za + 1, zx0 - 1, 4)):
        for x, f in ((x0 - 1, "west"), (x1 + 1, "east")):
            g.fill("colonne", x, 1, z, x, H - 1, z)
            g.put("corniche", x, H, z, facing=OPP[f], half="bottom")
        for x in (x0, x1):  # fenêtres hautes entre les contreforts
            g.fill("vitre2" if style == "gothique" else "vitre", x, 3, z + 2, x, H - 2, z + 2)
            g.put("accent", x, H - 1, z + 2)
    for z in range(zx0 + 2, zx0 + W - 2, 2):  # pignons du transept
        for x in (x0 - T, x1 + T):
            g.fill("vitre2", x, 3, z, x, H - 2, z)
    for a in range(0, 360, 30):  # fenêtres de l'abside
        if 0 < a < 180:
            continue
        x, z = round(cx + r * math.cos(math.radians(a))), round(za + r * math.sin(math.radians(a)))
        g.fill("vitre2", x, 3, z, x, H - 3, z)
    # tour de croisée + dôme ou flèche
    g.fill("mur", x0 - 1, H, zx0 - 1, x1 + 1, Ht, zx0 + W, hollow=True)
    g.fill("air", x0, H, zx0, x1, Ht - 1, zx0 + W - 1)
    g.fill("corniche", x0 - 2, Ht, zx0 - 2, x1 + 2, Ht, zx0 + W + 1, hollow=True, half="top")
    for x in range(x0 + 1, x1, 2):
        for y in (Ht - 2, Ht - 1):
            g.put("vitre", x, y, zx0 - 1); g.put("vitre", x, y, zx0 + W)
            g.put("vitre", x0 - 1, y, zx0 + (x - x0)); g.put("vitre", x1 + 1, y, zx0 + (x - x0))
    if coiffe == "oignon":
        for x in range(x0 - 1, x1 + 2):  # couronne autour du dôme (laisse le dôme ouvert dessous)
            for z in range(zx0 - 1, zx0 + W + 1):
                if math.hypot(x - cx, z - czx) > R - 1:
                    g.put("plafond", x, Ht, z)
        top = g.dome(cx, czx, R, Ht)
        g.fill("colonne", cx - 1, top, czx - 1, cx + 1, top + 2, czx + 1, hollow=True)
        g.fill("air", cx, top, czx, cx, top + 2, czx)
        g.fill("dome", cx - 1, top + 3, czx - 1, cx + 1, top + 3, czx + 1)
        g.put("accent", cx, top + 4, czx); g.put("lightning_rod", cx, top + 5, czx)
    else:
        g.fill("plafond", x0 - 1, Ht, zx0 - 1, x1 + 1, Ht, zx0 + W)
        g.cap(coiffe, x0 - 1, zx0 - 1, W + 2, Ht + 1)
    g.hang(cx, Ht - 1, czx, n=Ht - H - 2)
    # façade : tours jumelles, portail, rosace, corniche, pilastres
    for tx in (x0 - tw + 1, x1):
        tz = zf - tw + 1
        g.fill("mur", tx, 1, tz, tx + tw - 1, Hk, tz + tw - 1, hollow=True)
        g.fill("base", tx, 1, tz, tx + tw - 1, 2, tz + tw - 1, hollow=True)
        for c in (tx, tx + tw - 1):
            for d in (tz, tz + tw - 1):
                g.fill("colonne", c, 1, d, c, Hk, d)
        mid = tw // 2
        for y in range(Hk - 4, Hk):  # baies du beffroi
            g.put("air", tx + mid, y, tz); g.put("air", tx + mid, y, tz + tw - 1)
            g.put("air", tx, y, tz + mid); g.put("air", tx + tw - 1, y, tz + mid)
        g.put("bell", tx + mid, Hk - 2, tz + mid, attachment="ceiling")
        g.fill("plafond", tx + 1, Hk - 5, tz + 1, tx + tw - 2, Hk - 5, tz + tw - 2)
        g.fill("corniche", tx - 1, Hk, tz - 1, tx + tw, Hk, tz + tw, hollow=True, half="top")
        g.fill("plafond", tx, Hk, tz, tx + tw - 1, Hk, tz + tw - 1)
        g.cap(coiffe, tx, tz, tw, Hk + 1)
    # portail
    g.fill("air", cx - 1, 1, zf, cx + 1, 4, zf)
    for x in (cx - 1, cx + 1):
        g.door(x, 1, zf)
    g.fill("accent", cx - 2, 1, zf + 1, cx - 2, 5, zf + 1); g.fill("accent", cx + 2, 1, zf + 1, cx + 2, 5, zf + 1)
    g.fill("accent", cx - 2, 5, zf + 1, cx + 2, 5, zf + 1)
    g.fill("vitre2", cx - 1, 3, zf, cx + 1, 4, zf)
    rose = H - 2
    g_r = min(2, r - 2)
    for x in range(cx - g_r, cx + g_r + 1):
        for y in range(rose - g_r + 1, rose + g_r + 2):
            if math.hypot(x - cx, y - rose - .5) <= g_r + .3:
                g.put("vitre2", x, y + 1, zf)
    for x in range(x0 + 1, x1):
        if abs(x - cx) > 2 and (x - x0) % 2 == 1:
            g.fill("colonne", x, 1, zf + 1, x, H - 1, zf + 1)
    for x in range(x0, x1 + 1):
        g.put("corniche", x, H, zf + 1, facing="north", half="top")
    g.fill("chemin", x0 - tw + 1, 0, zf + 1, x1 + tw - 1, 0, Z - 1)
    # intérieur : bancs, allée, colonnes, lustres, autel
    banc = stairs(st["banc"])
    for z in range(zx0 + W + 1, zf - 2, 2):
        for x in list(range(x0 + 2, cx - 1)) + list(range(cx + 2, x1 - 1)):
            g.put(banc, x, 1, z, facing="south")
    g.fill("tapis", cx, 1, zx0, cx, 1, zf - 1)
    for z in range(zx0 + W + 1, zf - 1, 4):
        g.fill("colonne", x0 + 1, 1, z, x0 + 1, H - 1, z); g.fill("colonne", x1 - 1, 1, z, x1 - 1, H - 1, z)
        g.hang(cx, H - 1, z + 2, n=2)
    g.fill("autel", cx - 1, 1, za, cx + 1, 1, za)
    g.put("accent", cx, 1, za)
    for x in (cx - 1, cx + 1):
        g.put("white_candle", x, 2, za, candles="3", lit="true")
    g.fill("tapis", cx - 2, 1, za + 1, cx + 2, 1, za + 3)
    g.put("lectern", cx, 1, za + 3, facing="south")
    return g.v


# types proposés (maison, guilde, village : logis.py et ville.py)
TYPES = {"tour": gen_tour, "cathedrale": gen_cathedrale}
NOMS = ["maison", "mairie", "guilde", "tour", "cathedrale", "chateau", "place", "pyramide", "village"]
