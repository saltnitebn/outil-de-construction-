"""Place de marché : pavés, fontaine, bancs, arbres, lampadaires, emplacements vides de 5×4 pour des échoppes.

Chaque emplacement a un comptoir : sa rangée de 5 blocs côté clients. Entre deux comptoirs, au moins ECART blocs.
"""
import math

from .formes import Bat, bord, dilate, disque, rect
from .styles import STYLES, slab, stairs

ECART = 7
FACES = {"sud": (0, 1), "nord": (0, -1), "est": (1, 0), "ouest": (-1, 0)}
SENS = {(0, 1): "south", (0, -1): "north", (1, 0): "east", (-1, 0): "west"}
PAVES = {"packed_mud": ("packed_mud", "mud_bricks", "coarse_dirt", "brown_terracotta"),
         "polished_diorite": ("polished_diorite", "calcite", "diorite", "smooth_quartz"),
         "sand": ("cut_sandstone", "smooth_sandstone", "sandstone", "chiseled_sandstone")}
PAVES_PIERRE = ("cobblestone", "andesite", "stone_bricks", "polished_andesite")
MINI = 15


class Emplacement:
    def __init__(self, x, z, face):
        self.x, self.z, self.face = x, z, face
        w, l = (5, 4) if face in ("sud", "nord") else (4, 5)
        x1, z1 = x + w - 1, z + l - 1
        self.boite = (x, z, x1, z1)
        self.comptoir = {"sud": (x, z1, x1, z1), "nord": (x, z, x1, z), "est": (x1, z, x1, z1), "ouest": (x, z, x, z1)}[face]
        dx, dz = FACES[face]
        a, b, c, d = self.comptoir
        self.devant = (min(a, a + 2 * dx), min(b, b + 2 * dz), max(c, c + 2 * dx), max(d, d + 2 * dz))

    def info(self):
        x0, z0, x1, z1 = self.boite
        a, b, c, d = self.comptoir
        return {"x": x0, "z": z0, "largeur": x1 - x0 + 1, "profondeur": z1 - z0 + 1, "face": self.face,
                "comptoir": [(a + c) // 2, (b + d) // 2]}


def ecart(a, b):
    """Nombre de blocs libres entre deux boîtes (x0, z0, x1, z1) ; négatif si elles se touchent ou se recouvrent."""
    return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3]) - 1


def _va(e, pris):
    return all(ecart(e.comptoir, o.comptoir) >= ECART and ecart(e.boite, o.boite) >= 1
               and ecart(e.boite, o.devant) >= 0 and ecart(e.devant, o.boite) >= 0 for o in pris)


def _repartir(W, Z, r, n, rng):
    """n emplacements bien répartis autour de la fontaine ; à défaut, le remplissage le plus serré trouvé."""
    cx, cz = W // 2, Z // 2
    font = (cx - r - 2, cz - r - 2, cx + r + 2, cz + r + 2)
    tous = []
    for face in FACES:
        w, l = (5, 4) if face in ("sud", "nord") else (4, 5)
        tous += [Emplacement(x, z, face) for x in range(1, W - w) for z in range(1, Z - l)]
    tous = [e for e in tous if ecart(e.boite, font) >= 0 and e.devant[0] >= 0 and e.devant[1] >= 0
            and e.devant[2] < W and e.devant[3] < Z]
    # près du bord, tournés vers le centre
    dos = {"sud": lambda e: e.boite[1], "nord": lambda e: Z - 1 - e.boite[3],
           "est": lambda e: e.boite[0], "ouest": lambda e: W - 1 - e.boite[2]}
    tour = [e for e in tous if dos[e.face](e) <= 3]
    contre = {"sud": "nord", "nord": "sud", "est": "ouest", "ouest": "est"}
    tous = [e for e in tous if dos[contre[e.face]](e) >= 6]   # jamais un comptoir le nez au bord
    best = []
    for essai in range(8):
        pris, reste = [], list(tour)
        while len(pris) < (n or 99) and reste:
            if pris:
                e = max(reste, key=lambda e: min(ecart(e.comptoir, o.comptoir) for o in pris) + rng.random())
            else:
                e = rng.choice(reste)
            pris.append(e)
            reste = [q for q in reste if _va(q, [e])]
        if len(pris) > len(best):
            best = pris
        if n and len(best) >= n:
            return best
    for essai in range(8):   # serré : on part d'un coin et on colle au plus près
        pris, reste = [], list(tour if essai < 4 else tous)
        ax, az = rng.choice([0, W]), rng.choice([0, Z])
        while reste:
            e = min(reste, key=lambda e: (abs(e.x - ax) + abs(e.z - az)) + 3 * dos[e.face](e) * (essai % 2) + rng.random())
            pris.append(e)
            reste = [q for q in reste if _va(q, [e])]
        if len(pris) > len(best):
            best = pris
        if n and len(best) >= n:
            break
    while n and len(best) > n:   # trop serré d'un côté : on retire celui qui a le voisin le plus proche
        best.remove(min(best, key=lambda e: sorted(ecart(e.comptoir, o.comptoir) for o in best if o is not e)[:2]))
    return best


def _rayon(W, Z):
    m = min(W, Z)
    return 1 if m < 19 else 2 if m < 26 else 3 if m < 44 else 4


def dimensions(n, W, Z, rng):
    """Taille et emplacements : exacts si W et Z sont donnés, sinon la plus petite place où tout tient."""
    for nom, v in (("largeur", W), ("profondeur", Z)):
        if v is not None and not MINI <= v <= 200:
            raise ValueError(f"place : {nom}={v} impossible (entre {MINI} et 200 blocs)")
    if W and Z:
        e = _repartir(W, Z, _rayon(W, Z), n, rng)
        if n and len(e) < n:
            raise ValueError(f"place de {W}×{Z} : {n} emplacements de 5×4 ne tiennent pas avec {ECART} blocs entre deux "
                             f"comptoirs, il y en a {len(e)} au plus. Agrandis la place ou demande moins d'emplacements.")
        return W, Z, e
    n = n or 6
    marge = 0
    for k in range(MINI, 201, 2):
        w, z = W or max(MINI, round(k * 1.3)), Z or k
        if w * z < n * 45:
            continue
        e = _repartir(w, z, _rayon(w, z), n, rng)
        if len(e) >= n and (marge or W and Z):
            return w, z, e
        marge += len(e) >= n   # un cran de plus pour les arbres et les bancs
    raise ValueError(f"place : {n} emplacements, c'est trop pour cette largeur ou cette profondeur")


def gen(style, rng, n=None, largeur=None, profondeur=None):
    st = STYLES[style] if isinstance(style, str) else style
    W, Z, places = dimensions(n, largeur, profondeur, rng)
    r = _rayon(W, Z)
    cx, cz = W // 2, Z // 2
    g = Bat((W, 14, Z), st)
    var = PAVES.get(st["chemin"], PAVES_PIERRE)
    # pavage : fond irrégulier, allées et couronne autour de la fontaine
    for x in range(W):
        for z in range(Z):
            d = math.hypot(x - cx, z - cz)
            allee = abs(x - cx) <= 1 or abs(z - cz) <= 1 or r + 2.6 < d < r + 4.2
            g.put(var[3] if allee and rng.random() < .85 else var[min(2, int(rng.random() ** 1.5 * 3))], x, 0, z)
    for e in places:
        g.pose("sol", rect(*e.boite), 0)
    # fontaine à vasque
    F = disque(cx, cz, r)
    g.pose("base", F, 0); g.murs(F, 1, 1, "base"); g.pose("water", F - bord(F), 1)
    g.fill("base", cx, 1, cz, cx, 2 + (r > 1), cz)
    if r > 2:
        for x, z in bord(disque(cx, cz, 1)):
            g.put("base", x, 3, z)
    g.put("water", cx, 3 + (r > 1), cz)
    occ = dilate(F)
    for e in places:
        occ |= rect(*e.boite) | rect(*e.devant)
    libre = lambda E: all(0 <= x < W and 0 <= z < Z for x, z in E) and not E & occ
    # bancs tournés vers la fontaine
    banc = stairs(st["banc"])
    for (dx, dz), s in SENS.items():
        for k in (-1, 1) if r > 1 else (0,):
            a, b = cx + dx * (r + 3) + dz * k * 3, cz + dz * (r + 3) + dx * k * 3
            E = {(a, b), (a + dz * k, b + dx * k)}
            if libre(E):
                for x, z in E:
                    g.put(banc, x, 1, z, facing=s)
                occ |= E
    occ |= disque(cx, cz, r + 4)
    # arbres dans leur carré de terre, bordés de pierre ; feuillage à l'écart des échoppes
    from .nature import planter
    arbres = []
    cand = [(x, z) for x in range(3, W - 3) for z in range(3, Z - 3)
            if all(ecart((x, z, x, z), e.boite) >= 3 for e in places) and libre(rect(x - 1, z - 1, x + 1, z + 1))]
    if not cand:   # place serrée : arbre plus près, tronc hors des passages
        cand = [(x, z) for x in range(2, W - 2) for z in range(2, Z - 2)
                if all(ecart((x, z, x, z), e.boite) >= 2 for e in places) and libre(rect(x - 1, z - 1, x + 1, z + 1))]
    rng.shuffle(cand)
    while cand and len(arbres) < max(2, W * Z // 170):
        x, z = max(cand, key=lambda p: min([math.dist(p, q) for q in arbres] + [math.dist(p, (cx, cz))])) if arbres else cand[0]
        arbres.append((x, z))
        E = rect(x - 1, z - 1, x + 1, z + 1)
        occ |= E
        g.pose(slab("stone_brick" if var is PAVES_PIERRE else var[1].replace("mud_bricks", "mud_brick").replace("calcite", "smooth_quartz")), E, 1)
        g.put("grass_block", x, 0, z)
        planter(g, x, z, rng, st)
        dx, dz = max(SENS, key=lambda s: s[0] * (cx - x) + s[1] * (cz - z))   # banc au pied, dos à l'arbre
        B = {(x + 2 * dx + k * dz, z + 2 * dz + k * dx) for k in (0, 1)}
        if libre(B):
            for a, b in B:
                g.put(banc, a, 1, b, facing=SENS[-dx, -dz])
            occ |= B
        cand = [p for p in cand if math.dist(p, (x, z)) >= 7 and libre(rect(p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1))]
    # lampadaires
    lampes = []
    cand = [(x, z) for x in range(1, W - 1) for z in range(1, Z - 1)
            if libre({(x, z)}) and abs(x - cx) > 1 and abs(z - cz) > 1 and all(math.dist((x, z), a) > 3.5 for a in arbres)
            and all(ecart((x, z, x, z), e.boite) >= 1 for e in places)]
    rng.shuffle(cand)
    while cand and len(lampes) < max(4, W * Z // 95):
        p = max(cand, key=lambda p: min(math.dist(p, q) for q in lampes)) if lampes else cand[0]
        lampes.append(p)
        g.put("cobblestone_wall" if var is PAVES_PIERRE else "mud_brick_wall" if "mud" in var[0] else "sandstone_wall" if var[0] == "cut_sandstone" else "diorite_wall", p[0], 1, p[1])
        g.fill("spruce_fence", p[0], 2, p[1], p[0], 3, p[1]); g.put("lumiere", p[0], 4, p[1])
        cand = [q for q in cand if math.dist(p, q) >= 6]
    for e in places:   # l'emplacement reste vide sur toute sa hauteur
        g.vide(rect(*e.boite), 1, 13)
    g.v.info = {"emplacements": [e.info() for e in sorted(places, key=lambda e: (e.z, e.x))], "taille_exacte": [W, Z]}
    return g.v
