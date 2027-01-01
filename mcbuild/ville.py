"""Villes et villages : tracé, monuments, remparts, maisons, alentours.

Deux tracés : « naturel » (rues sinueuses qui se ramifient depuis les portes, comme une ville qui a poussé)
et « quadrillage » (avec des remparts carrés). Les monuments sont posés avant les ruelles : rien ne se chevauche.
"""
import functools
import math
import random
from collections import deque

from . import batisses, bourg, chateau, gen, logis, maisons, nature, pyramide, references
from .formes import Bat, V4, dilate, disque, rect, ronge
from .plan import _ROT, Volume
from .styles import STYLES, stairs, slab


# --- châteaux ------------------------------------------------------------------------------
def gen_chateau(style="medieval", taille="grand", rng=None, ref=None):
    rng = rng or random.Random(0)
    ref = ref or references.choisir("chateau", style, rng)
    if ref and ref["id"] in batisses.DEDIEES:
        return batisses.DEDIEES[ref["id"]](rng)
    st = references.palette(ref) if ref else dict(STYLES[style])
    if ref and ref.get("plan") == "japonais":
        return gen_tenshu(st, taille, ref)
    if style in ("grec", "marocain") and not (ref and ref.get("base") == style):  # palais du pays, pas un burg repeint
        ref = {"id": None, "tours": "carrees", "coiffe": "creneaux"}
        st = dict(STYLES[style])
    return chateau.gen(st, taille, rng, ref)


def gen_tenshu(st, taille="grand", ref=None):
    """Château japonais (Himeji, Matsumoto) : socle de pierre en talus, donjon à toits étagés."""
    t = {"nain": -2, "mini": -1, "petit": 0, "moyen": 1, "grand": 2, "immense": 3}[taille]
    k = (ref or {}).get("haut", 1.0)
    B = 19 + 4 * t                       # socle
    n = 4 + (t >= 2)                     # étages
    m = 8
    X = Z = B + 2 * m
    Y = 8 + n * 6 + 14
    g = Bat((X, Y, Z), st)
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
    niv = []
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
        niv.append((y - 1, xa, w))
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
        zi = z0 + B - 1 + hs - i
        g.fill("base", cx - 2, 1, zi, cx + 2, i + 1, zi); g.fill("air", cx - 1, i + 2, zi, cx + 1, i + 4, zi)
        g.fill(g.blk(stairs(st["toit"]), facing="north"), cx - 1, i + 1, zi, cx + 1, i + 1, zi)
    g.door(cx, hs + 1, x0 + B - 2)
    # salle du trône au rez-de-chaussée, puis un escalier tournant du bas jusqu'au dernier étage
    y0, xa, w = niv[0]
    chateau.salle_du_trone(g, xa + 1, xa + 1, xa + w - 2, xa + w - 2, y0 + 1, 4)
    for i, (a, b) in enumerate(zip(niv, niv[1:])):
        xb, wb = b[1], b[2]
        g.colimacon(niv[-1][1] + 2, x0 + B // 2, a[0], b[0], "dark_oak", "dark_oak_log")
        E = rect(xb + 1, xb + 1, xb + wb - 2, xb + wb - 2)
        if i + 2 < len(niv):
            chateau.chambres(g, E, b[0] + 1, random.Random(i), i)
    return g.v


# --- lieux de culte ------------------------------------------------------------------------
CULTE_PROPRE = ("grec", "marocain", "desert", "japonais", "nordique")   # styles qui ont leur propre lieu de culte


def gen_culte(style, taille="grand", rng=None, ref=None):
    """Cathédrale, temple ou mosquée selon la référence choisie ou le pays."""
    if ref and ref["id"] in batisses.DEDIEES:
        return batisses.DEDIEES[ref["id"]](rng)
    if ref is None and style == "grec":
        return logis.temple_grec(style, rng, taille)
    if ref and ref["id"] == "kinkakuji" or ref is None and style == "japonais":
        return logis.temple_japonais("japonais", rng, taille, bool(ref))
    if ref is None and style == "nordique":
        return batisses.DEDIEES["borgund"](rng)
    if ref is None and style in ("marocain", "desert"):
        return logis.mosquee(style, rng, taille)
    st = references.palette(ref) if ref else style
    if ref:
        st["coiffe"] = ref.get("coiffe", st.get("coiffe"))
    return gen.gen_cathedrale(st, taille, rng)


# --- outils --------------------------------------------------------------------------------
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
        if st.get("maisons") == "plat":
            st["cadre"] = st["mur"]
    if ref and ref.get("toits"):
        t = rng.choice(ref["toits"])
        st["toit"], st["toit_plein"] = t, toit_plein(t)
    return st


def _sans_air(v):
    """Retire l'air de dégagement au-dessus du toit (lent à tourner), garde celui des pièces."""
    haut = {}
    for (x, y, z), b in v.cells.items():
        if b.name != "air" and y > haut.get((x, z), -1):
            haut[x, z] = y
    r = Volume(v.size)
    r.cells = {p: b for p, b in v.cells.items() if b.name != "air" or p[1] < haut.get((p[0], p[2]), -1)}
    r.info = getattr(v, "info", {})
    r.entites = dict(v.entites)
    return r


FACES = {"sud": (0, 1), "nord": (0, -1), "est": (1, 0), "ouest": (-1, 0)}


def _face(dx, dz):
    return ("est" if dx > 0 else "ouest") if abs(dx) > abs(dz) else ("sud" if dz > 0 else "nord")


class Plan:
    """Carte au sol : rues, cases occupées, enceinte."""

    def __init__(self, R, forme, rng):
        self.buts, self.sentiers = set(), set()   # arrivées des chemins sur la rue ; chemins de porte
        self.R, self.forme, self.rng = R, forme, rng
        self.D = 2 * R + 44
        self.c = self.D // 2
        self.rues, self.occ, self.troncons = set(), set(), []
        self.reserve = set()      # passages à garder libres : on y marche, on n'y bâtit pas
        self.ondes = [(k, rng.uniform(.02, .07) / (k - 1) * 1.6, rng.random() * 6.28) for k in (2, 3, 5)] if forme == "naturel" else []

    def rayon(self, a):
        """Rayon de l'enceinte dans la direction a."""
        if self.forme == "carre":
            return self.R / max(abs(math.cos(a)), abs(math.sin(a)))
        return self.R * (1 + sum(q * math.sin(k * a + p) for k, q, p in self.ondes))

    def marge(self, x, z):
        """Distance (approchée) jusqu'à l'enceinte, positive à l'intérieur."""
        dx, dz = x - self.c, z - self.c
        if self.forme == "carre":
            return self.R - max(abs(dx), abs(dz))
        return self.rayon(math.atan2(dz, dx)) - math.hypot(dx, dz)

    def tracer(self, x, z, a, n, larg, courbe, soi=None, dehors=False):
        """Trace une rue qui serpente ; s'arrête en rejoignant une autre rue, un monument ou le rempart."""
        pts, d, av = [], 0.0, soi or set()
        for i in range(n):
            x, z = x + math.cos(a), z + math.sin(a)
            d = d * .85 + self.rng.gauss(0, courbe)
            a += d
            p = (round(x), round(z))
            if not dehors and self.marge(x, z) < 7:
                break
            if any(q in self.occ for q in disque(p[0], p[1], larg // 2 + 1)):
                break
            pts.append((p[0], p[1], a))
            if i > 7 and p in self.rues and p not in av:
                break
        return pts

    def poser(self, pts, larg, niveau):
        for x, z, _ in pts:
            self.rues |= disque(x, z, larg / 2 - .3)
        self.troncons.append((pts, larg, niveau))


def _naturel(P, portes, larg):
    """Rues principales portes -> place, puis ramifications de plus en plus fines."""
    rng, c = P.rng, P.c
    for a in portes:
        # de la porte vers la place, en serpentant : cap corrigé vers le centre
        r = P.rayon(a) + 2
        x, z = c + r * math.cos(a), c + r * math.sin(a)
        ph, amp = rng.random() * 6.28, rng.uniform(.35, .75)
        pts, i = [], 0
        while math.hypot(x - c, z - c) > 5 and i < 4 * P.R:
            cap = math.atan2(c - z, c - x)
            loin = min(1, max(0, (math.hypot(x - c, z - c) - 8) / 20)) * min(1, i / 12)
            a2 = cap + amp * math.sin(i / 11 + ph) * loin
            x, z = x + math.cos(a2), z + math.sin(a2)
            pts.append((round(x), round(z), a2)); i += 1
        P.poser(pts, larg, 0)


def _ramifier(P, larg, ecart=12):
    """Ruelles en branches ; ecart : place laissée entre deux rues, de quoi loger des maisons et leurs jardins."""
    rng = P.rng
    file = deque(P.troncons)
    while file:
        pts, _, niv = file.popleft()
        if niv >= 3:
            continue
        i = rng.randint(8, 14)
        cote = rng.choice((-1, 1))
        while i < len(pts) - 5:
            x, z, a = pts[i]
            if P.marge(x, z) > 12 and math.hypot(x - P.c, z - P.c) > 13:
                soi = disque(x, z, ecart + 1) & P.rues
                b = P.tracer(x, z, a + cote * rng.uniform(1.05, 1.9), rng.randint(22, 58) - 6 * niv, larg - 1, .035, soi)
                # une ruelle collée à une autre ne sert à rien
                libre = sum(1 for q in b[6:] if (disque(q[0], q[1], ecart) & P.rues).issubset(soi))
                if len(b) > 12 and libre > .6 * len(b[6:]):
                    P.poser(b, max(2, larg - 1 - (niv > 0)), niv + 1)
                    file.append(P.troncons[-1])
            i += rng.randint(ecart, ecart + 8)
            cote = -cote if rng.random() < .75 else cote


def _quadrillage(P, larg):
    """Remparts carrés : deux grands axes, rues parallèles à intervalles un peu inégaux."""
    c, R, rng = P.c, P.R, P.rng
    P.troncons = [t for t in P.troncons if t[2] == 0]
    for axe in (0, 1):
        for s in (-1, 1):
            d = s * rng.randint(23, 27)
            while abs(d) < R - 14:
                x, z = (c + d, c - R + 9) if axe == 0 else (c - R + 9, c + d)
                n = 2 * R - 18
                seg = []
                for i in range(n):
                    p = (x, z + i) if axe == 0 else (x + i, z)
                    if any(q in P.occ for q in disque(p[0], p[1], 2)):
                        if len(seg) > 10:
                            P.poser(seg, larg - 1, 1)
                        seg = []
                    else:
                        seg.append((p[0], p[1], math.pi / 2 if axe == 0 else 0))
                if len(seg) > 10:
                    P.poser(seg, larg - 1, 1)
                d += s * rng.randint(23, 28)


def _elaguer(P, garder):
    """Coupe les bouts de ruelles qui ne mènent à aucune porte."""
    P.rues = garder | P.sentiers
    utiles, gardes = set(P.buts), []
    for pts, larg, niv in reversed(P.troncons):   # les branches avant le tronc
        fin = len(pts) - 1 if niv == 0 else max((i for i, (x, z, _) in enumerate(pts) if utiles & disque(x, z, 3.2)), default=-1)
        if fin < 0:
            continue
        pts = pts[:fin + 2]
        utiles.add((pts[0][0], pts[0][1]))
        gardes.append((pts, larg, niv))
    P.troncons = []
    for t in reversed(gardes):
        P.poser(*t)


def _relier(P, x, z, larg=1, portee=60):
    """Chemin le plus court d'une porte à la rue, en contournant ce qui est bâti."""
    vus, file = {(x, z): None}, deque([(x, z)])
    while file:
        p = file.popleft()
        if p in P.rues:
            chem = []
            P.buts.add(p)
            while p is not None:
                chem.append(p); p = vus[p]
            for q in chem:
                P.sentiers |= {q} if larg < 3 else {r for r in disque(q[0], q[1], larg / 2 - .3) if r not in P.occ}
            P.rues |= P.sentiers
            return True
        for a, b in V4:
            q = (p[0] + a, p[1] + b)
            if q not in vus and q not in P.occ and 0 < q[0] < P.D and 0 < q[1] < P.D and abs(q[0] - x) + abs(q[1] - z) < portee:
                vus[q] = p; file.append(q)
    return False


def _coller(g, v, px, pz):
    for (x, y, z), b in v.cells.items():
        if y > 0 or b.name != "air":
            g.put(b, px + x, y, pz + z)
    for (x, y, z), e in v.entites.items():
        g.v.entites[px + x, y, pz + z] = e


def _placer(P, g, v, ideal, essais=500):
    """Pose un monument à l'intérieur de l'enceinte, sans toucher rues, voisins ni remparts."""
    best = None
    for _ in range(essais):
        a = P.rng.random() * 2 * math.pi
        d = math.sqrt(P.rng.random()) * P.R
        mx, mz = P.c + d * math.cos(a), P.c + d * math.sin(a)
        face = _face(P.c - mx, P.c - mz)
        w, l = (v.size[0], v.size[2]) if face in ("sud", "nord") else (v.size[2], v.size[0])
        x0, z0 = round(mx - w / 2), round(mz - l / 2)
        coins = [(x0, z0), (x0 + w, z0), (x0, z0 + l), (x0 + w, z0 + l)]
        if any(P.marge(x, z) < 8 for x, z in coins):
            continue
        score = abs(d - ideal)
        if best and score >= best[0]:
            continue
        E = rect(x0 - 2, z0 - 2, x0 + w + 1, z0 + l + 1)
        if E & P.occ or E & P.rues:
            continue
        best = (score, x0, z0, w, l, face, E)
    if not best:
        return False
    _, x0, z0, w, l, face, E = best
    _coller(g, v.rotated(_ROT[face]), x0, z0)
    P.occ |= rect(x0, z0, x0 + w - 1, z0 + l - 1)
    dx, dz = FACES[face]
    q = getattr(v, "info", {}).get("entree", v.size[0] // 2)
    if face in ("sud", "nord"):
        px, pz = (x0 + q if face == "sud" else x0 + w - 1 - q), (z0 + l if dz > 0 else z0 - 1)
    else:
        px, pz = (x0 + w if dx > 0 else x0 - 1), (z0 + (l - 1 - q if face == "est" else q))
    _relier(P, px, pz, 3, 90)
    return True


# --- ville / village ------------------------------------------------------------------------
def gen_ville(prog, rng=None):
    """Recommence avec une enceinte plus large tant que tout n'a pas trouvé sa place."""
    graine = (rng or random.Random(0)).random()
    mons = _monuments(prog, random.Random(graine))
    # mairie et deux petites guildes : toujours dans un bourg ou une ville, jamais dans un village
    quels = [] if prog.get("echelle") == "village" else [b for b in bourg.NOMS if b not in (prog.get("sans") or [])]
    services = [(b, _sans_air(bourg.gen(b, prog.get("style_guilde") or _style_ville(prog) if b != "mairie" else _style_ville(prog),
                                        random.Random(graine + i)))) for i, b in enumerate(quels)]
    ech = 1.0
    for k in range(9):    # un autre tracé à chaque essai : certains tirages n'ont pas assez de rues
        v, ok = _gen_ville(prog, random.Random(graine + k), ech, mons, services)
        if ok:
            break
        ech *= 1.1
    return v


def _style_ville(prog):
    r = references.tout().get(prog.get("reference") or "")
    return r.get("base", "medieval") if r else prog.get("style", "medieval")


def _services(P, g, services, rp):
    """Mairie et petites guildes : au bord de la place ou d'une rue toute proche, la porte sur la rue."""
    c, out = P.c, []
    bords = [(round(c + d * math.cos(a)), round(c + d * math.sin(a)), a + math.pi, 1)
             for a in (i * math.pi / 36 for i in range(72)) for d in (rp, rp + 1.5)]
    for pts, lg, _ in P.troncons:
        bords += [(x, z, a + s * math.pi / 2, lg) for x, z, a in pts[1:-1] for s in (-1, 1) if math.hypot(x - c, z - c) < rp + 25]
    for quel, v in services:
        best = None
        for x, z, a, lg in bords:
            face = _face(math.cos(a), math.sin(a))     # vers où regarde la façade
            fx, fz = FACES[face]
            W, L = (v.size[0], v.size[2]) if fz else (v.size[2], v.size[0])
            for recul in (0, 1, 2):
                x0, z0, x1, z1 = _boite(x, z, -fx, -fz, lg, recul, W, L)
                d = math.hypot((x0 + x1) / 2 - c, (z0 + z1) / 2 - c) + recul
                if best and d >= best[0]:
                    continue
                E = rect(x0, z0, x1, z1)
                if E & P.occ or E & P.rues or any(P.marge(q, t) < 6 for q in (x0, x1) for t in (z0, z1)):
                    continue
                best = (d, x0, z0, x1, z1, face, E)
        if not best or best[0] > rp + 25:
            return None
        d, x0, z0, x1, z1, face, E = best
        fx, fz = FACES[face]
        vr = v.rotated(_ROT[face])
        _coller(g, vr, x0, z0)
        P.occ |= E
        q = v.info["entree"]
        px = x1 + 1 if fx > 0 else x0 - 1 if fx else (x0 + q if fz > 0 else x1 - q)
        pz = z1 + 1 if fz > 0 else z0 - 1 if fz else (z1 - q if fx > 0 else z0 + q)
        if not _relier(P, px, pz, 1, 20):
            return None
        out.append({"type": quel, "seuil": [px, pz], "face": face, "distance": round(d)})
    return out


def _monuments(prog, rng):
    style, village, out = prog.get("style", "medieval"), prog.get("echelle") in ("village", "bourg"), []   # monuments de taille modeste
    if prog.get("reference") in references.tout():
        style = references.tout()[prog["reference"]].get("base", style)
    for typ in ("chateau", "cathedrale", "guilde", "pyramide"):
        for _ in range(prog.get(typ, 0)):
            r = None
            if typ == "pyramide":
                r = pyramide.GENRES[pyramide.genre({"ref_pyramide": prog.get("ref_pyramide")})]
                v = pyramide.gen(r["id"], "petit" if village else "moyen", rng, complexe=False)
            elif typ == "guilde":
                v = logis.guilde(prog.get("style_guilde") or style, rng)
            else:
                nom = prog.get("ref_" + typ)
                if nom and nom in STYLES:      # style choisi pour ce monument
                    s2 = nom
                else:
                    s2 = style
                    r = references.tout().get(nom or "")
                    r = r if r and r["type"] == typ else None
                if r and r["id"] in batisses.DEDIEES:   # la vraie bâtisse, au milieu de la ville
                    v = batisses.DEDIEES[r["id"]](rng)
                elif typ == "chateau":
                    if r is None and s2 not in ("grec", "marocain"):
                        r = references.choisir("chateau", s2, rng)
                    v = gen_chateau(s2, "petit" if village else "moyen", rng, r)
                else:
                    if r is None and s2 not in CULTE_PROPRE and not nom:
                        r = references.choisir("cathedrale", s2, rng)
                    v = gen_culte(s2, "moyen" if village else (r or {}).get("taille", "grand"), rng, r)
            out.append((typ, _sans_air(v), r))
    return out


def _gen_ville(prog, rng, ech, monuments, services=()):
    """prog : {echelle: village|bourg|ville, style, maisons, cathedrale, chateau, guilde, tour, remparts: naturel|cercle|carre|aucun,
               reference, ref_cathedrale, ref_chateau, style_guilde}."""
    style = prog.get("style", "medieval")
    ref = references.choisir("ville", style, rng, prog.get("reference"))
    base = references.palette(ref) if ref and (prog.get("reference") or ref.get("base") == style) else dict(STYLES[style])
    if prog.get("reference") and ref:
        style = ref.get("base", style)
    village = prog.get("echelle") == "village"
    bourg_ = prog.get("echelle") == "bourg"
    n = prog.get("maisons", 12 if village else 25 if bourg_ else 40)
    remparts = prog.get("remparts") or ("aucun" if village else "naturel")
    etmax = (ref or {}).get("etages", 2)
    aire = n * (330 if village else 215 if base.get("maisons") != "plat" else 190) + sum((v.size[0] + 10) * (v.size[2] + 10) * 1.35 for _, v, _ in monuments) + 400 * len(services) + 900
    R = int(math.sqrt(aire / math.pi) * ech * (.89 if remparts == "carre" else 1)) + 6
    R = max(R, max([0] + [int(math.hypot(v.size[0], v.size[2]) * .72) + 12 for _, v, _ in monuments]))
    P = Plan(R, {"carre": "carre", "cercle": "cercle"}.get(remparts, "naturel"), rng)
    D, c = P.D, P.c
    hmax = max([v.size[1] for _, v, _ in monuments] + [46])
    g = Bat((D, hmax + 2, D), base, clear=False)  # grande carte : pas d'air partout (trop lourd)
    larg = 4 if village or bourg_ else 5
    if P.forme == "carre":
        portes = [0, math.pi / 2, math.pi, 3 * math.pi / 2]
        for a in portes:
            P.poser([(round(c + d * math.cos(a)), round(c + d * math.sin(a)), a) for d in range(R + 2, 5, -1)], larg, 0)
    else:
        k = 3 if n < 25 else 4 if n < 60 else 5
        a0 = rng.random() * 6.28
        portes = [a0 + (i + rng.uniform(-.22, .22)) * 2 * math.pi / k for i in range(k)]
        _naturel(P, portes, larg)
    # chemins hors les murs, jusqu'au bord de la carte
    dehors = []
    for a in portes:
        r = P.rayon(a) + 2
        dehors += P.tracer(c + r * math.cos(a), c + r * math.sin(a), a, 70, 3, .0 if P.forme == "carre" else .009, dehors=True)
    # place centrale, un peu irrégulière
    rp = 7 if village else 9
    place = {(x, z) for x, z in disque(c, c, rp + 2) if math.hypot(x - c, z - c) <= rp + 1.5 * math.sin(3 * math.atan2(z - c, x - c) + rng.random())}
    if P.forme == "carre":
        place = rect(c - rp, c - rp, c + rp, c + rp)
    P.rues |= place
    pres = _services(P, g, services, rp)
    if pres is None:
        return g.v, False
    poses = []
    for typ, v, r in sorted(monuments, key=lambda m: -m[1].size[0] * m[1].size[2]):
        ideal = {"chateau": R * .62, "cathedrale": rp + v.size[2] / 2 + 3, "guilde": rp + 24, "pyramide": R * .62}[typ]
        if not _placer(P, g, v, ideal):
            return g.v, False
        poses.append((typ, r))
    (_quadrillage if P.forme == "carre" else _ramifier)(P, larg)
    # maisons : le long des rues, le centre d'abord ; serrées et riches au milieu, éparses et pauvres vers l'enceinte
    def le_long(trs):
        out = []
        for pts, lg, _ in trs:
            for i in range(3, len(pts) - 1):
                x, z, a = pts[i]
                for s in (-1, 1):
                    out.append((math.hypot(x - c, z - c) + rng.random() * 22, x, z, a + s * math.pi / 2, lg))
        return sorted(out)
    cand = le_long(P.troncons)
    plat = base.get("maisons") == "plat"
    modeles = [] if plat or style == "japonais" else sorted(maisons.MODELES)
    places, arrets, plans, lots = 0, [], [], []
    voeu, refus = None, 99
    # d'abord les modèles voulus, puis des maisons à colombages, puis on perce de nouvelles ruelles ; à la fin, de petites dans les creux
    for tour in (0, 1, 0, 1, 0, 1, 2):
        serre = tour == 2
        if places >= n:
            break
        if tour == 0 and plans or serre:
            avant = len(P.troncons)
            if not serre and P.forme != "carre":
                _ramifier(P, larg, 6)
            cand = le_long(P.troncons if serre else P.troncons[avant:])
        for d, x, z, a, lg in cand:
            if places >= n:
                break
            if P.marge(x, z) < 8:
                continue
            nx, nz = math.cos(a), math.sin(a)
            face = _face(-nx, -nz)
            fx, fz = FACES[face]
            q = 1.0 if village else min(1.0, max(.12, (d - 11) / (.8 * R)))     # 0 : la place, 1 : l'enceinte
            recul = 0 if serre else rng.choice([0, 0, 0, 1] if q < .4 else [0, 1, 1, 2, 3] if q < .7 else [1, 2, 2, 3, 4, 5, 6])
            if tour == 0 and (x - fx * (lg // 2 + 4 + recul), z - fz * (lg // 2 + 4 + recul)) in P.occ:     # déjà bâti ici
                continue
            if tour == 0 and refus > 25:
                voeu, refus = _modele(rng, q, village, modeles), 0
            refus += 1
            for essai in (voeu if tour == 0 else None,):
                g1 = rng.randrange(1 << 30)
                if essai:
                    W, L = (t - 2 for t in _dims(essai))
                    m = (essai,)
                else:
                    w, l = (7, 7) if serre or rng.random() < .35 else (rng.choice([7, 9, 9, 11]), rng.choice([7, 9, 9, 11]))
                    et = 1 + (rng.random() < (.35 if q > .7 else .75)) + (etmax >= 3 and q < .55 and rng.random() < .5)
                    W, L = (t - 2 for t in logis.emprise(base, w, l, g1))   # une case de débord de toit tolérée de chaque côté
                    m = (None, w, l, et, rng.random() < (.08 if village else .2))
                for r in range(recul, recul + (20 if tour else 8)):      # rue en biais : on recule jusqu'à ce que la maison tienne
                    x0, z0, x1, z1 = _boite(x, z, -fx, -fz, lg, r, *((W, L) if fz else (L, W)))
                    E = rect(x0, z0, x1, z1)
                    if any(P.marge(u, t) < 6 for u in (x0, x1) for t in (z0, z1)):
                        E = None; break
                    if E.isdisjoint(P.rues) and (not tour or E.isdisjoint(P.occ) and E.isdisjoint(P.reserve)):      # ou au fond d'une venelle
                        break
                else:
                    E = None
                if E is None or not E.isdisjoint(P.occ) or not E.isdisjoint(P.reserve):
                    continue
                devant = {(u + fx, t + fz) for u, t in E} - E
                if not devant.isdisjoint(P.occ):
                    continue
                P.occ |= E
                if not _relier(P, *(((x0 + x1) // 2, z1 + 1 if fz > 0 else z0 - 1) if fz else (x1 + 1 if fx > 0 else x0 - 1, (z0 + z1) // 2)), 1, 40):
                    P.occ -= E      # enclavée
                    continue
                P.reserve |= devant
                places += 1; refus = 99
                plans.append((_style_maison(base, ref, rng), m, g1, face, x0, z0, E))
                rang = maisons.MODELES[essai][1] if essai else 0 if q > .7 else 1
                if not serre and rng.random() < (.3 if q < .4 else .75 if q < .7 else .95):
                    lot = _parcelle(P, (x0, z0, x1, z1), fx, fz, q, rng)
                    if lot:
                        P.occ |= lot; lots.append((lot, rang))
                if not serre and q > .4:        # un passage entre voisins
                    P.reserve |= rect(x0 - 1, z0 - 1, x1 + 1, z1 + 1)
                break
    if places < .95 * n and ech < 2.1:
        return g.v, False   # inutile de bâtir : on recommence plus large
    compte = {}
    for st1, m, g1, face, x0, z0, E in plans:
        compte[m[0] or "colombages"] = compte.get(m[0] or "colombages", 0) + 1
        vr = maisons.gen(m[0], st1, random.Random(g1)) if m[0] else logis.maison(st1, *m[1:4], random.Random(g1), m[4])
        vr = _sans_air(vr).rotated(_ROT[face])
        fx, fz = FACES[face]
        _coller(g, vr, x0 - 1, z0 - 1)
        porte = next(((p[0] + x0 - 1, p[2] + z0 - 1) for p, b in vr.cells.items()
                      if p[1] == 1 and b.name.endswith("_door") and FACES[face] == _sens(b)), None)
        if porte:
            arrets.append((porte[0] + fx, porte[1] + fz, fx, fz, E))
    for x, z, fx, fz, E in arrets:  # sentier de chaque porte à la rue
        while (x, z) in E:   # marge ou cour devant la façade
            P.sentiers.add((x, z)); x += fx; z += fz
        _relier(P, x, z, 1, 40)
    if P.forme != "carre":
        _elaguer(P, place)
    puits = nature.puits_publics(g, P, 1 + n // 14, rng)
    for _ in range(40 + 3 * n):      # potagers et vergers communs dans les grands vides, le long de l'enceinte surtout
        if len(lots) >= n:
            break
        x, z = rng.randrange(8, D - 22), rng.randrange(8, D - 22)
        E = rect(x, z, x + rng.randint(7, 13), z + rng.randint(6, 10))
        if all(P.marge(*q) > 8 for q in (min(E), max(E), (max(E)[0], z), (x, max(E)[1]))) and not dilate(E, 2) & (P.occ | P.rues) and not E & P.reserve:
            P.occ |= E; lots.append((E, 0))
    pave = _sols(g, P, base, village, place, dehors)
    if remparts != "aucun":
        _remparts(g, P, portes, base, ref, prog.get("tour", 0), larg, pave)
    elif prog.get("tour", 0):   # sans enceinte : tours de guet aux entrées
        for i in range(min(prog["tour"], len(portes))):
            a = portes[i] + 7 / P.rayon(portes[i])
            x, z = round(c + P.rayon(a) * math.cos(a)), round(c + P.rayon(a) * math.sin(a))
            _tour_guet(g, P, x, z, base, 22, ref)
    _place(g, P, c, rp, base, rng)
    nature.poser_puits(g, puits, base, pave)
    jardins = [nature.jardin(g, P, E, rang, rng, base) for E, rang in lots]
    bosquets = nature.verdure(g, P, rng, base, [(x, z) for x, z, _ in dehors], village or bourg_)
    v = g.v
    v.info = {"maisons": places, "reference": (ref or {}).get("nom"),
              "monuments": [(t, (r or {}).get("nom")) for t, r in poses], "trace": P.forme, "services": pres,
              "modeles": compte, "jardins": len(jardins), "puits": len(puits), "bosquets": bosquets}
    return v, places >= .95 * n


CENTRE = {"etroite": 4, "boutique": 4, "tourelle": 3, None: 2, "pierre": 1}
MILIEU = {"pierre": 3, "en_l": 3, "boutique": 1, "etroite": 1, None: 3}
PAUVRE = {"chaumiere": 5, "longere": 3, "ferme": 1, None: 1}
HAMEAU = {"chaumiere": 3, "longere": 3, "ferme": 2, "pierre": 2, "en_l": 1, None: 2}


def _modele(rng, q, village, connus):
    """Modèle de maison selon la distance à la place (q de 0 à 1) ; None : maison à colombages de taille variable."""
    t = HAMEAU if village else CENTRE if q < .38 else MILIEU if q < .68 else PAUVRE
    t = {k: p for k, p in t.items() if k is None or k in connus}
    return rng.choices(list(t), list(t.values()))[0]


@functools.lru_cache(None)
def _dims(modele):
    v = maisons.gen(modele, "medieval", random.Random(0))
    return v.size[0], v.size[2]


def _parcelle(P, boite, fx, fz, q, rng):
    """Terrain libre derrière la maison (ou sur un côté), à clore en jardin ; None s'il n'y a pas la place."""
    x0, z0, x1, z1 = boite
    ax, az = -fx, -fz
    essais = []
    for prof in range(rng.randint(5, 8 if q < .7 else 10), 3, -1):
        if ax:
            essais.append((x1 + 2, z0, x1 + 1 + prof, z1) if ax > 0 else (x0 - 1 - prof, z0, x0 - 2, z1))
        else:
            essais.append((x0, z1 + 2, x1, z1 + 1 + prof) if az > 0 else (x0, z0 - 1 - prof, x1, z0 - 2))
    for prof in (7, 6, 5, 4):
        for s in rng.sample((-1, 1), 2):
            if ax:
                essais.append((x0, z1 + 2, x1, z1 + 1 + prof) if s > 0 else (x0, z0 - 1 - prof, x1, z0 - 2))
            else:
                essais.append((x1 + 2, z0, x1 + 1 + prof, z1) if s > 0 else (x0 - 1 - prof, z0, x0 - 2, z1))
    for a, b, c, d in essais:
        E = rect(a, b, c, d)
        if not E & P.occ and not E & P.reserve and not dilate(E) & P.rues and all(P.marge(u, t) > 5 for u in (a, c) for t in (b, d)):
            return E
    return None


def _sens(b):
    return {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}[b.props["facing"]]


def _boite(x, z, ax, az, larg, recul, W, L):
    """Emprise W×L d'une maison dont la façade regarde la rue passant en (x, z) ; (ax, az) s'éloigne de la rue."""
    d = larg // 2 + 1 + recul
    if ax:
        x0 = x + d if ax > 0 else x - d - W + 1
        return x0, z - L // 2, x0 + W - 1, z - L // 2 + L - 1
    z0 = z + d if az > 0 else z - d - L + 1
    return x - W // 2, z0, x - W // 2 + W - 1, z0 + L - 1


PAVES = {"medieval": ("cobblestone", "gravel", "mossy_cobblestone", "andesite"), "chemin": ("dirt_path", "dirt_path", "coarse_dirt", "gravel")}


def _sols(g, P, base, village, place, dehors):
    rng = P.rng
    ch = base["chemin"]
    var = {"packed_mud": ("packed_mud", "packed_mud", "coarse_dirt", "mud_bricks"), "polished_diorite": ("polished_diorite", "calcite", "diorite", "polished_diorite"),
           "sand": ("sandstone", "smooth_sandstone", "sand", "cut_sandstone")}.get(ch, PAVES["medieval"])
    if village and ch not in ("packed_mud", "polished_diorite", "sand"):
        var = PAVES["chemin"]
    herbe = {"sand": "sand", "packed_mud": "sand"}.get(ch, "grass_block")
    routes = P.rues | {q for x, z, _ in dehors for q in disque(x, z, 1.2)}
    for x in range(P.D):
        for z in range(P.D):
            if g.get(x, 0, z) is None or ((x, z) in P.rues and (x, z) not in P.occ):
                k = var[min(3, int(rng.random() ** 1.6 * 4))] if (x, z) in routes else herbe
                g.put(k, x, 0, z)
    return var[0]


def _place(g, P, c, rp, st, rng):
    """Fontaine, étals du marché, lampadaires."""
    g.disc("base", c, c, 2.6, 1, ring=True); g.disc("water", c, c, 1.8, 1)
    g.fill("base", c, 1, c, c, 3, c); g.put("water", c, 4, c)
    a0 = rng.random()
    for i in range(3 if rp < 8 else 5):  # étals
        a = a0 + i * 2 * math.pi / (3 if rp < 8 else 5)
        x, z = round(c + (rp - 2.5) * math.cos(a)), round(c + (rp - 2.5) * math.sin(a))
        col = rng.choice(["red", "yellow", "blue", "green", "orange"])
        for p in (-1, 1):
            for q in (-1, 1):
                g.fill("oak_fence", x + p, 1, z + q, x + p, 2, z + q)
        for p in (-1, 0, 1):
            g.fill((col if p % 2 else "white") + "_wool", x + p, 3, z - 1, x + p, 3, z + 1)
        g.put(rng.choice(["barrel", "melon", "pumpkin", "hay_block", "composter"]), x, 1, z)
    for pts, lg, niv in P.troncons:   # lampadaires le long des rues
        for i in range(6, len(pts) - 3, 15 if niv == 0 else 19):
            x, z, a = pts[i]
            for s in (1, -1):
                q = (round(x + s * (lg / 2 + 1) * math.cos(a + math.pi / 2)), round(z + s * (lg / 2 + 1) * math.sin(a + math.pi / 2)))
                if q not in P.occ and q not in P.rues and g.get(q[0], 1, q[1]) is None and P.marge(*q) > 5:
                    g.fill("oak_fence", q[0], 1, q[1], q[0], 3, q[1]); g.put("lumiere", q[0], 4, q[1])
                    P.occ.add(q)
                    break


def _remparts(g, P, portes, st, ref, tours, larg, pave):
    """Enceinte épaisse de 3 avec chemin de ronde ; tours seulement SUR le mur, escaliers praticables."""
    H, c = 9, P.c
    coiffe = (ref or {}).get("tours_coiffe") or ("creneaux" if st.get("maisons") == "plat" else st["coiffe"])
    coiffe = {"oignon": "pyramide"}.get(coiffe, coiffe)
    st.setdefault("pierre", "mud_brick" if "mud" in st["base"] else "quartz" if "quartz" in st["base"] else "stone_brick")
    if st.get("maisons") != "plat" and not st["mur"].endswith(("bricks", "sandstone")):
        g.st = st = dict(st, mur="stone_bricks", base="cobblestone")   # on ne crépit pas un rempart
    mur = "mur"
    r2 = P.R * 1.3 * (1.45 if P.forme == "carre" else 1) + 6
    bande, ext = set(), set()
    for x in range(P.D):
        for z in range(P.D):
            if math.hypot(x - c, z - c) < r2:
                m = P.marge(x, z)
                if -1.6 < m < 1.6:
                    bande.add((x, z))
                    if m < -.6:
                        ext.add((x, z))
    per = [i * math.pi / 720 for i in range(1440)]
    bord_ = lambda a: (round(c + P.rayon(a) * math.cos(a)), round(c + P.rayon(a) * math.sin(a)))
    pp = [bord_(a) for a in portes]
    loin = lambda p, q, d: math.hypot(p[0] - q[0], p[1] - q[1]) >= d
    g.pose("base", bande, 0, 2); g.pose(mur, bande, 3, H); g.pose("sol", bande - ext, H)
    for x, z in ext:
        g.put("base", x, H + 1, z)
        if (x + z) % 3:
            g.put("base", x, H + 2, z)
    # tours régulièrement espacées, tenues à distance des portes
    sites = [(c + a * P.R, c + b * P.R) for a in (-1, 1) for b in (-1, 1)] if P.forme == "carre" else []
    for a in per:
        p = bord_(a)
        if all(loin(p, q, 30) for q in sites) and all(loin(p, q, 13) for q in pp):
            sites.append(p)
    hautes = set(range(0, len(sites), max(1, len(sites) // tours))) if tours else set()
    hautes = set(sorted(hautes)[:tours])
    for i, (x, z) in enumerate(sites):
        _tour_mur(g, P, x, z, st, H, H + (17 if i in hautes else 8), coiffe, bande)
    # portes : passage voûté, herse levée, deux tourelles
    for a, (x, z) in zip(portes, pp):
        ux, uz = math.cos(a), math.sin(a)
        for s in (-1, 1):
            tx, tz = round(x - s * uz * 6), round(z + s * ux * 6)
            E = disque(tx, tz, 2)
            g.pose(mur, E, 1, H + 5); g.pose("base", E, 0, 2)
            g.fleche(tx, tz, 3.2, H + 6, 8 if coiffe == "fleche" else 5) if coiffe != "creneaux" else g.pose("base", ronge(dilate(E)) - ronge(E), H + 6)
            g.vide({(q, t) for q, t in E if (q, t) in bande and (q, t) not in ext and abs((q - tx) * ux + (t - tz) * uz) < 1}, H + 1, H + 2)
        for q in range(-4, 5):
            for t in range(-larg // 2, larg // 2 + 1):
                for k in (0, .5):
                    px, pz = round(x + (q + k) * ux - (t + k) * uz), round(z + (q + k) * uz + (t + k) * ux)
                    g.vide({(px, pz)}, 1, 5); g.put(pave, px, 0, pz)
        for t in range(-larg // 2, larg // 2 + 1):
            px, pz = round(x + ux - t * uz), round(z + uz + t * ux)
            if (px, pz) in bande:
                g.put("iron_bars", px, 6, pz)
        for s in (-1, 1):
            g.put("lantern", round(x - s * uz * (larg // 2 + 1) - 5 * ux), 1, round(z + s * ux * (larg // 2 + 1) - 5 * uz))
    P.occ |= dilate(bande, 3)


def _tour_mur(g, P, x, z, st, H, h, coiffe, bande):
    ux, uz = P.c - x, P.c - z
    dx, dz = FACES[_face(ux, uz)]
    chateau.tour_etages(g, x, z, 4, h, coiffe, True, [0, H], [(dx, dz, 0)])
    # ouvre la tour sur le chemin de ronde, des deux côtés
    for q, t in bande & disque(x, z, 5):
        d = math.hypot(q - x, t - z)
        if 2.2 < d and abs(P.marge(q, t)) < .9:
            g.vide({(q, t)}, H + 1, H + 2)
            g.put("sol", q, H, t)
    for k in range(3, 8):   # seuil côté ville
        g.vide({(x + dx * k, z + dz * k)}, 1, 2)
        P.rues.add((x + dx * k, z + dz * k)) if k > 4 else None


def _tour_guet(g, P, x, z, st, h, ref):
    st.setdefault("pierre", "stone_brick")
    dx, dz = FACES[_face(P.c - x, P.c - z)]
    coiffe = "creneaux" if st.get("maisons") == "plat" else "pyramide"
    chateau.tour_etages(g, x, z, 4, h, coiffe, False, [0], [(dx, dz, 0)])
    P.occ |= rect(x - 5, z - 5, x + 5, z + 5)
