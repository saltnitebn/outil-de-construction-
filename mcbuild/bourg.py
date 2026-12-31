"""Bâtiments de la place : mairie, guilde des aventuriers et guilde des marchands (13×13), et la grande halle des marchands.

Les petits : façade au sud, porte au milieu, rez-de-chaussée et étage reliés par un escalier tournant.
"""
import random

from . import entites
from .formes import Bat, bord, dilate, rect, ronge
from .logis import COL, QUETES, _lit, _style
from .styles import slab, stairs

VERSIONS = {"aventuriers": {"id": "aventuriers", "nom": "Guilde des aventuriers", "lieu": "quêtes, taverne, dortoir"},
            "marchands": {"id": "marchands", "nom": "Guilde des marchands", "lieu": "arcade, comptoir, entrepôt"}}
NOMS = {"mairie": "Mairie", "aventuriers": "Guilde des aventuriers", "marchands": "Guilde des marchands"}
AVIS = [("Marché", "tous les jeudis", "sur la place", ""), ("Conseil", "du village", "ce soir", "à l'étage"),
        ("Perdu : chat", "roux, répond", "au nom de", "Creeper"), ("Impôts", "à payer avant", "la moisson", ""),
        ("Bal", "de la moisson", "venez nombreux", "")]
H1, H2 = 5, 9            # planchers de l'étage et du grenier
X0, Z0, X1, CX = 1, 1, 11, 6


def gen(quel, style, rng=None):
    rng = rng or random.Random(0)
    return {"mairie": mairie, "aventuriers": aventuriers, "marchands": marchands}[quel](style, rng)


def _coque(style, l, prof, rue=True, retrait=0):
    """Murs, planchers, toit et escalier d'un bâtiment de 11×l ; rue : pignon sur rue ; retrait : loggia au rez-de-chaussée."""
    st = _style(style)
    plat = st.get("maisons") == "plat"
    z1 = Z0 + l - 1
    g = Bat((13, 24, prof), st)
    E = rect(X0, Z0, X1, z1)
    bas = rect(X0, Z0, X1, z1 - retrait)
    g.pose("chemin", rect(CX - 1, z1, CX + 1, prof - 1), 0)
    g.pose("base", E, 0); g.pose("sol", ronge(bas), 0)
    g.murs(bas, 1, 1, "base"); g.murs(bas, 2, H1 - 1)
    g.pose("sol", E, H1); g.murs(E, H1 + 1, H2 - 1); g.pose("plafond", E, H2)
    bois = st["cadre"].endswith(("log", "wood"))
    for y in (H1, H2):
        g.pose("cadre", bord(E), y, **({"axis": "x"} if bois else {}))
    for C, y0, y1 in ((bas, 1, H1 - 1), (E, H1 + 1, H2 - 1)):
        zs = max(z for _, z in C)
        for x, z in bord(C):
            u = x - X0 if z in (Z0, zs) else z - Z0
            if x in (X0, X1) and z in (Z0, zs) or z == Z0 and u == 5:
                g.fill("cadre", x, y0, z, x, y1, z)
            elif u % 2 == 0 and z != Z0 and not (z == zs and abs(x - CX) < 2):
                g.fill("vitre", x, y0 + 1, z, x, y0 + 2, z)
    if plat:
        g.murs(E, H2 + 1, H2 + 1)
        for x, z in bord(E):
            if (x + z) % 2 == 0:
                g.put("mur", x, H2 + 2, z)
        haut = H2 + 1
    else:
        R = rect(X0, Z0 - 20, X1, z1 + 20) if rue else rect(X0 - 20, Z0, X1 + 20, z1)
        haut = g.toit(dilate(R), H2 + 1, 1, clip=dilate(E), murs=E)
    zp = z1 - retrait
    g.fill("accent", CX - 1, 1, zp, CX + 1, 3, zp); g.vide({(CX, zp)}, 1, 2)
    g.door(CX, 1, zp)
    g.colimacon(X1 - 2, Z0 + 2, 0, H1, "spruce", "stripped_spruce_log")
    g.hang(CX, H1 - 1, zp - 3, 0); g.hang(CX, H2 - 1, Z0 + 5, 0)
    g.v.info = {"entree": CX}
    return g, z1, haut, plat


def _comptoir(g, x0, x1, z):
    """Comptoir face à l'entrée ; on passe derrière par la droite."""
    for x in range(x0, x1 + 1):
        g.put("spruce_stairs", x, 1, z, facing="north", half="top")


def _enseigne(g, x, y, z, *lignes, face="south"):
    g.put("oak_wall_sign", x, y, z, facing=face)
    g.v.entites[x, y, z] = entites.panneau(*lignes)


def mairie(style, rng):
    """Accueil et registres, avis à la population ; à l'étage bureau du maire et conseil, balcon ; clocheton."""
    g, z1, haut, plat = _coque(style, 9, 13, rue=False)
    banc = stairs(g.st["banc"])
    # balcon sur colonnes, drapeaux, nom au-dessus de la porte
    for x in (CX - 2, CX + 2):
        g.fill("colonne", x, 0, z1 + 2, x, H1 - 1, z1 + 2)
        g.put("lumiere", x, H1 - 1, z1 + 1, hanging="true")
    B = rect(CX - 2, z1 + 1, CX + 2, z1 + 2)
    g.pose("sol", B, H1)
    g.pose("spruce_fence", bord(B | rect(CX - 2, z1, CX + 2, z1)) - rect(CX - 1, z1, CX + 1, z1 + 1) - rect(0, z1, 12, z1), H1 + 1)
    g.fill("mur", CX - 1, H1 + 1, z1, CX + 1, H2 - 1, z1); g.vide({(CX, z1)}, H1 + 1, H1 + 2); g.door(CX, H1 + 1, z1)
    _enseigne(g, CX, 3, z1 + 1, "", "MAIRIE", "", "")
    for x, c in ((CX - 2, "blue"), (CX + 2, "red")):
        g.put(c + "_wall_banner", x, H2 - 1, z1 + 1, facing="south")
    # clocheton au milieu du faîte
    zc = Z0 + 4
    T = rect(CX - 1, zc - 1, CX + 1, zc + 1)
    y = haut if plat else haut - 1
    g.pose("mur", T, H2 + 2 if not plat else H2 + 1, y + 1)
    for x in (CX - 1, CX + 1):
        for z in (zc - 1, zc + 1):
            g.fill("cadre", x, H2 + 1, z, x, y + 4, z)
    g.put("bell", CX, y + 4, zc, attachment="ceiling")
    g.pose("toit_plein", T, y + 5)
    g.pose(slab(g.st["toit"]), dilate(T) - T, y + 5); g.pose(slab(g.st["toit"]), T, y + 6)
    g.put("toit_plein", CX, y + 6, zc); g.put("lightning_rod", CX, y + 7, zc)
    # rez-de-chaussée : accueil, registres, avis
    _comptoir(g, 2, 5, 4)
    g.put("lectern", 4, 1, 4, facing="south"); g.put("candle", 3, 2, 4, candles="2", lit="true"); g.put("bell", 5, 2, 4)
    for x in range(2, 6):
        g.fill("bookshelf" if x % 2 else "chiseled_bookshelf", x, 1, 2, x, 2, 2, **({} if x % 2 else {"facing": "south"}))
    g.put("chest", 6, 1, 2, facing="south")
    for z in (6, 7):
        g.put(banc, 2, 1, z, facing="west")
    avis = rng.sample(AVIS, 4)
    g.fill("spruce_planks", X1, 2, 6, X1, 3, 7)
    for z in (6, 7):
        for y in (2, 3):
            _enseigne(g, X1 - 1, y, z, *avis.pop(), face="west")
    g.fill("tapis", CX, 1, 5, CX, 1, z1 - 1)
    # étage : bureau du maire au fond, table du conseil devant le balcon
    y = H1 + 1
    g.fill("dark_oak_slab", 3, y, 4, 5, y, 4, type="top"); g.put(banc, 4, y, 3, facing="north")
    g.put("candle", 3, y + 1, 4, candles="3", lit="true")
    g.fill("bookshelf", 2, y, 2, 3, y + 1, 2); g.put("chest", 6, y, 2, facing="south")
    g.put("red_wall_banner", 4, y + 2, 2, facing="south")
    for x in (3, 4, 8, 9):
        g.put("dark_oak_slab", x, y, 7, type="top"); g.put(banc, x, y, 6, facing="north"); g.put(banc, x, y, 8, facing="south")
    entites.garnir(g.v, "mairie", rng.randrange(1 << 30))
    return g.v


def aventuriers(style, rng):
    """Comptoir d'inscription, tableau des quêtes, table de taverne ; à l'étage dortoir et bureau du maître."""
    g, z1, haut, plat = _coque(style, 10, 13)
    banc = stairs(g.st["banc"])
    # auvent, bannières rouges, cible et mannequin d'entraînement devant
    for x in (CX - 2, CX + 2):
        g.fill("cadre", x, 1, z1 + 2, x, 3, z1 + 2)
        g.put("red_wall_banner", x, H2 - 1, z1 + 1, facing="south")
    g.pose(slab(g.st["toit"]), rect(CX - 3, z1 + 1, CX + 3, z1 + 2), 4)
    _enseigne(g, CX, 3, z1 + 1, "Guilde", "des", "aventuriers", "")
    g.put("hay_block", 1, 1, z1 + 1); g.put("target", 1, 2, z1 + 1)
    g.put("spruce_fence", 11, 1, z1 + 1); g.put("hay_block", 11, 2, z1 + 1); g.put("carved_pumpkin", 11, 3, z1 + 1, facing="south")
    # rez-de-chaussée
    _comptoir(g, 2, 5, 4)
    g.put("lectern", 3, 1, 4, facing="south"); g.put("bell", 5, 2, 4); g.put("candle", 2, 2, 4, candles="2", lit="true")
    for x, k in ((2, "barrel"), (3, "chiseled_bookshelf"), (4, "barrel"), (5, "bookshelf")):
        g.fill(k, x, 1, 2, x, 2, 2, **({"facing": "south"} if k != "bookshelf" else {}))
    g.put("chest", 6, 1, 2, facing="south")
    quetes = rng.sample(QUETES, 6)              # tableau des quêtes, mur ouest
    g.fill("spruce_planks", X0, 2, 6, X0, 3, 8)
    for z in (6, 7, 8):
        for y in (2, 3):
            _enseigne(g, X0 + 1, y, z, *quetes.pop(), face="east")
    for x in (9, 10):                            # taverne
        g.put("dark_oak_slab", x, 1, 7, type="top"); g.put(banc, x, 1, 6, facing="north"); g.put(banc, x, 1, 8, facing="south")
    g.put("candle", 10, 2, 7, candles="3", lit="true"); g.put("barrel", 10, 1, 9, facing="up")
    g.fill("tapis", CX, 1, 5, CX, 1, z1 - 1)
    # étage
    y = H1 + 1
    for x in (2, 4):
        _lit(g, rng.choice(COL), x, y, 2)
    g.put("chest", 3, y, 2, facing="south"); g.put("chest", 5, y, 2, facing="south")
    g.fill("dark_oak_slab", 3, y, 7, 5, y, 7, type="top"); g.put(banc, 4, y, 8, facing="south"); g.put("lantern", 3, y + 1, 7)
    g.put("cartography_table", 2, y, 9); g.fill("bookshelf", 10, y, 9, 10, y + 1, 9)
    g.put("smithing_table", 10, y, 6); g.put("grindstone", 10, y, 7, face="floor")
    entites.garnir(g.v, "guilde", rng.randrange(1 << 30))
    return g.v


def marchands(style, rng):
    """Arcade aux auvents rayés et marchandises, comptoir de change ; à l'étage salle des négociants et entrepôt, treuil."""
    g, z1, haut, plat = _coque(style, 10, 13, rue=False, retrait=2)
    banc = stairs(g.st["banc"])
    a, b = rng.sample(["red", "yellow", "blue", "green", "orange"], 2)
    # arcade : piliers sous l'étage, auvents rayés, étals
    for x in (X0, CX - 2, CX + 2, X1):
        g.fill("colonne", x, 1, z1, x, H1 - 1, z1)
    for x in range(X0, X1 + 1):
        g.put((a if x % 2 else "white") + "_wool", x, 4, z1 + 1)
    for x, k in ((1, "barrel"), (2, "melon"), (3, "composter"), (9, "pumpkin"), (10, "hay_block"), (11, "barrel")):
        g.put(k, x, 1, z1 - 1, **({"facing": "up"} if k == "barrel" else {}))
    g.put("barrel", 10, 2, z1 - 1, facing="up"); g.put("decorated_pot", 2, 2, z1 - 1)
    g.hang(CX, H1 - 1, z1 - 1, 0)
    _enseigne(g, CX - 1, 3, z1 - 1, "Guilde", "des", "marchands", "")
    for x in (CX - 3, CX + 3):
        g.put(b + "_wall_banner", x, H2 - 1, z1 + 1, facing="south")
    # treuil : poutre, chaîne et ballot devant la porte de l'entrepôt
    g.put("stripped_spruce_log", CX, H2, z1 + 1, axis="z"); g.put("stripped_spruce_log", CX, H2, z1 + 2, axis="z")
    g.put("chain", CX, H2 - 1, z1 + 2); g.put("chain", CX, H2 - 2, z1 + 2); g.put("hay_block", CX, H2 - 3, z1 + 2)
    # comptoir
    _comptoir(g, 2, 5, 4)
    g.put("lectern", 3, 1, 4, facing="south"); g.put("gold_block", 2, 2, 4); g.put("candle", 5, 2, 4, candles="2", lit="true")
    for x in range(2, 6):
        g.fill("barrel", x, 1, 2, x, 2, 2, facing="south")
    g.put("chest", 6, 1, 2, facing="south")
    _enseigne(g, X1 - 1, 2, 6, "Blé 16 = 1 é.", "Pain 6 = 1 é.", "Fer 4 = 1 é.", "Or : demander", face="west")
    # étage : table des négociants, cartes, réserve
    y = H1 + 1
    g.fill("dark_oak_slab", 3, y, 6, 5, y, 6, type="top")
    for x in (3, 5):
        g.put(banc, x, y, 5, facing="north"); g.put(banc, x, y, 7, facing="south")
    g.put("candle", 4, y + 1, 6, candles="3", lit="true"); g.put("cartography_table", 2, y, 9)
    g.put("chest", 2, y, 2, facing="south"); g.put("gold_block", 3, y, 2); g.fill("bookshelf", 4, y, 2, 5, y + 1, 2)
    for x, z, h in ((10, 9, 2), (9, 9, 1), (10, 8, 1), (10, 7, 1)):
        g.fill("barrel", x, y, z, x, y + h - 1, z, facing="up")
    g.put("hay_block", 9, y, 8); g.put(a + "_wool", 10, y + 1, 8)
    entites.garnir(g.v, "marchands", rng.randrange(1 << 30))
    return g.v


# --- grande guilde des marchands ---------------------------------------------------------------
def halle(style, rng=None, cour=True):
    """Halle marchande (37×38) : arcade ouverte sur la rue, bourse et ses quatre comptoirs, change, chambre forte ;
    à l'étage conseil, cartes et dortoir des voyageurs ; beffroi à horloge où l'on monte ; cour aux chariots."""
    rng = rng or random.Random(0)
    st = _style(style)
    plat = st.get("maisons") == "plat"
    X, Z, x0, x1, z0, z1, cx = 37, 38, 4, 32, 13, 32, 18
    g = Bat((X, 40, Z), st)
    a, b = rng.sample(["red", "yellow", "blue", "green", "orange"], 2)
    banc = stairs(st["banc"])
    axe = {"axis": "x"} if st["cadre"].endswith(("log", "wood")) else {}
    E, bas = rect(x0, z0, x1, z1), rect(x0, z0, x1, z1 - 4)
    h1, h2 = 6, 11
    g.pose("grass_block", rect(0, 0, X - 1, Z - 1), 0); g.pose("chemin", dilate(E) | rect(cx - 2, z1, cx + 2, Z - 1), 0)
    g.pose("base", E, 0); g.pose("sol", ronge(bas), 0); g.pose("sol2", rect(cx - 2, z0 + 1, cx + 2, z1 - 5), 0)
    g.vide(E, 1, h2); g.murs(bas, 1, 2, "base"); g.murs(bas, 3, h1)
    g.murs(E, h1 + 1, h2); g.pose("sol", E, h1); g.pose("plafond", ronge(E), h2)
    for C, y0, y1, zs in ((bas, 1, h1, z1 - 4), (E, h1 + 1, h2, z1)):
        for x, z in bord(C):
            u = x - x0 if z in (z0, zs) else z - z0
            if x in (x0, x1) and z in (z0, zs) or u % 4 == 0:
                g.fill("cadre", x, y0, z, x, y1, z)
            else:
                g.fill("vitre", x, y0 + 1, z, x, y0 + 2 + (u % 4 == 2), z)
    for y in (h1, h2):
        g.pose("cadre", bord(E), y, **axe)
    # arcade : piliers, arcs, auvents rayés, étals devant
    for x in range(x0, x1 + 1, 4):
        g.fill("colonne", x, 1, z1, x, h1 - 1, z1)
        for d, f in ((1, "west"), (-1, "east")):
            if x0 <= x + d <= x1:
                g.put("corniche", x + d, h1 - 1, z1, facing=f, half="top")
    for x in range(x0, x1 + 1):
        if abs(x - cx) > 2:
            g.put((a if x % 2 else "white") + "_wool", x, h1 - 1, z1 + 1); g.put((a if x % 2 else "white") + "_carpet", x, h1 - 1, z1 + 2)
    for z in range(z1 - 3, z1):
        g.fill("colonne", x0, 1, z, x0, 1, z); g.fill("colonne", x1, 1, z, x1, 1, z)
    for x, k in zip((6, 7, 9, 11, 13, 23, 25, 27, 29, 30), ("barrel", "hay_block", "melon", "barrel", "composter", "pumpkin", "barrel", "hay_block", "melon", "barrel")):
        g.put(k, x, 1, z1 - 3, **({"facing": "up"} if k == "barrel" else {}))
        if k in ("hay_block", "composter"):
            g.put("decorated_pot", x, 2, z1 - 3)
    for x in (8, 14, 22, 28):
        g.hang(x, h1 - 1, z1 - 2, 1)
    # toit et pignons à redents
    if plat:
        g.murs(E, h2 + 1, h2 + 2)
        for x, z in bord(E):
            if (x + z) % 3 == 0:
                g.put("mur", x, h2 + 3, z)
    else:
        g.toit(rect(x0 - 40, z0 - 1, x1 + 40, z1 + 1), h2 + 1, 1, clip=rect(x0, z0 - 1, x1, z1 + 1), murs=E)
        for x in (x0, x1):
            for i in range(0, 11, 2):
                for z in (z0 - 1 + i, z1 + 1 - i):
                    g.fill("base", x, h2 + 1, z, x, h2 + 3 + i, z); g.fill("base", x, h2 + 1, z + (1 if z < 22 else -1), x, h2 + 3 + i, z + (1 if z < 22 else -1))
            g.fill("vitre", x, h2 + 3, 21, x, h2 + 4, 21); g.fill("vitre", x, h2 + 3, 24, x, h2 + 4, 24)
            g.fill("vitre", x, h2 + 7, 22, x, h2 + 8, 23)
        for x in (9, 27):                       # lucarnes de levage et leur treuil
            g.fill("mur", x - 1, h2 + 2, z1 - 2, x + 1, h2 + 4, z1 - 1); g.fill("vitre", x, h2 + 2, z1 - 1, x, h2 + 3, z1 - 1)
            g.toit(rect(x - 2, z1 - 6, x + 2, z1 + 20), h2 + 5, 1, clip=rect(x - 2, z1 - 7, x + 2, z1), murs=rect(x - 1, z1 - 7, x + 1, z1 - 1))
            g.put("stripped_spruce_log", x, h2 + 4, z1, axis="z"); g.put("stripped_spruce_log", x, h2 + 4, z1 + 1, axis="z")
            g.put("stripped_spruce_log", x, h2 + 4, z1 + 2, axis="z")
            g.fill("chain", x, h1 + 3, z1 + 2, x, h2 + 3, z1 + 2); g.put(b + "_wool", x, h1 + 2, z1 + 2)
    # beffroi : porche en bas, escalier depuis l'étage, horloge, cloche
    T, ht = rect(cx - 3, z1 - 4, cx + 3, z1 + 2), h2 + 13
    g.vide(ronge(T), h2, ht); g.murs(T, h1 + 1, ht); g.pose("sol", ronge(T), h1); g.pose("cadre", bord(T), h1, **axe)
    for x in (cx - 3, cx + 3):
        for z in (z1 - 4, z1 + 2):
            g.fill("cadre", x, 1 if z > z1 else h1 + 1, z, x, ht, z)
    for y in (h2, h2 + 6, ht):
        g.pose("cadre", bord(T), y, **axe)
    g.pose("sol", ronge(T), h2 + 7)
    g.vide(rect(cx - 1, z1 - 4, cx + 1, z1 - 4), h1 + 1, h1 + 3)
    g.fill("vitre", cx - 1, h1 + 2, z1 + 2, cx + 1, h1 + 4, z1 + 2)
    for f, (px, pz, dx, dz) in enumerate(((cx, z1 + 2, 1, 0), (cx - 3, z1 - 1, 0, 1), (cx + 3, z1 - 1, 0, 1))):
        for q in (-1, 0, 1):                     # cadrans
            g.fill("smooth_quartz", px + q * dx, h2 + 3, pz + q * dz, px + q * dx, h2 + 5, pz + q * dz)
        g.fill("blackstone", px, h2 + 4, pz, px, h2 + 5, pz); g.put("blackstone", px + dx, h2 + 4, pz + dz)
    for q in (-1, 0, 1):                          # chambre des cloches, ouverte
        for px, pz in ((cx + q, z1 + 2), (cx + q, z1 - 4), (cx - 3, z1 - 1 + q), (cx + 3, z1 - 1 + q)):
            g.fill("air", px, h2 + 9, pz, px, h2 + 11, pz); g.put("oak_fence", px, h2 + 8, pz)
    g.colimacon(cx, z1 - 1, h1, h2 + 7, "spruce", "stripped_spruce_log")
    g.put("stripped_spruce_log", cx, ht, z1 - 1); g.put("bell", cx - 2, h2 + 8, z1 + 1, attachment="floor")
    if plat:
        g.pose("mur", bord(dilate(T)), ht + 1)
        g.pose("sol", T, ht + 1)
    else:
        t = g.toit(dilate(T), ht + 1, 2, creux=False); g.put("lightning_rod", cx, t, z1 - 1)
    for s in (-1, 1):
        g.put(b + "_wall_banner", cx + 2 * s, h1 + 4, z1 + 3, facing="south")
    # entrée : double porte sous l'arcade
    zp = z1 - 4
    g.fill("accent", cx - 2, 1, zp, cx + 2, 4, zp); g.vide(rect(cx - 1, zp, cx + 1, zp), 1, 3)
    for d in (-1, 1):
        g.door(cx + d, 1, zp); g.put("accent", cx + d, 3, zp)
    g.put("accent", cx, 3, zp); g.put("porte", cx, 1, zp, facing="south", half="lower"); g.put("porte", cx, 2, zp, facing="south", half="upper")
    _enseigne(g, cx, 3, zp + 1, "Guilde", "des", "marchands", "")
    for s in (-1, 1):
        g.hang(cx + 2 * s, h1 - 1, z1 - 2, 0)
    # bourse : quatre comptoirs sous dais, bancs, tapis
    g.fill("tapis", cx, 1, z0 + 7, cx, 1, zp - 1)
    prix = [("Blé 16 = 1 é.", "Pain 6 = 1 é.", "", ""), ("Laine 18 = 1 é.", "Lin 20 = 1 é.", "", ""), ("Fer 4 = 1 é.", "Or 3 = 1 é.", "", ""),
            ("Cuir 6 = 1 é.", "Selle = 6 é.", "", "")]
    rng.shuffle(prix)
    for i, (z, s) in enumerate(((z0 + 8, -1), (z0 + 12, -1), (z0 + 8, 1), (z0 + 12, 1))):
        xc, mur_x = cx + 6 * s, (x0 + 1 if s < 0 else x1 - 1)
        c = ("red", "blue", "green", "yellow")[i]
        for q in (-1, 0, 1):
            g.put("spruce_stairs", xc, 1, z + q, facing="west" if s > 0 else "east", half="top") if q < 1 else None
            g.put((c if q else "white") + "_wool", xc, 4, z + q)
        g.fill("oak_fence", xc, 2, z - 1, xc, 3, z - 1) if i % 2 == 0 else g.put("candle", xc, 2, z - 1, candles="3", lit="true")
        g.put("barrel", xc + 3 * s, 1, z, facing="up"); g.put(("hay_block", "white_wool", "iron_block", "decorated_pot")[i], xc + 3 * s, 1, z - 1)
        g.put("chest", mur_x, 1, z, facing="east" if s < 0 else "west")
        _enseigne(g, xc - s, 1, z, *prix[i], face="west" if s > 0 else "east")
    # chambre forte au fond, grille et lingots ; bureau de change à côté
    g.fill("stone_bricks", cx - 4, 1, z0 + 5, cx + 4, 4, z0 + 5); g.fill("stone_bricks", cx - 4, 1, z0 + 1, cx - 4, 4, z0 + 5)
    g.fill("stone_bricks", cx + 4, 1, z0 + 1, cx + 4, 4, z0 + 5); g.fill("stone_bricks", cx - 4, 5, z0 + 1, cx + 4, 5, z0 + 5)
    g.fill("iron_bars", cx - 3, 2, z0 + 5, cx - 1, 3, z0 + 5); g.fill("iron_bars", cx + 1, 2, z0 + 5, cx + 3, 3, z0 + 5)
    g.vide({(cx, z0 + 5)}, 1, 2); g.door(cx, 1, z0 + 5)
    for x, h in ((cx - 3, 2), (cx - 2, 1), (cx + 2, 1), (cx + 3, 3)):
        g.fill("gold_block", x, 1, z0 + 1, x, h, z0 + 1)
    for x in (cx - 1, cx, cx + 1):
        g.put("chest", x, 1, z0 + 1, facing="south")
    g.put("emerald_block", cx + 3, 1, z0 + 2); g.put("lantern", cx - 3, 3, z0 + 1); g.fill("stone_bricks", cx - 3, 1, z0, cx + 3, 4, z0)
    for x in range(x0 + 1, cx - 5, 2):            # réserve et balance
        g.fill("barrel", x, 1, z0 + 1, x, 1 + (x % 3 > 0), z0 + 1, facing="south")
    g.put("cauldron", x0 + 2, 1, z0 + 4); g.put("grindstone", x0 + 4, 1, z0 + 4, face="floor")
    g.colimacon(x1 - 3, z0 + 3, 0, h1, "spruce", "stripped_spruce_log")
    for x in (10, 26):
        for z in (z0 + 4, z0 + 11):
            g.hang(x, h1 - 1, z, 1)
    g.hang(cx, h1 - 1, z0 + 10, 1)
    # étage : salle du conseil au milieu, cartes à l'ouest, dortoir à l'est
    y = h1 + 1
    zc = z1 - 5
    for x in (12, 24):
        g.fill("mur", x, y, z0 + 1, x, h2 - 1, zc)
        g.vide({(x, zc - 2)}, y, y + 1); g.put("porte", x, y, zc - 2, facing="east", half="lower"); g.put("porte", x, y + 1, zc - 2, facing="east", half="upper")
    g.pose("sol2", rect(14, z0 + 3, 22, z0 + 10), h1); g.fill(a + "_carpet", 14, y, z0 + 9, 22, y, z0 + 10)
    for x in range(15, 22):
        g.put("dark_oak_slab", x, y, z0 + 6, type="top")
        if x % 2:
            g.put(banc, x, y, z0 + 5, facing="north"); g.put(banc, x, y, z0 + 7, facing="south")
    for x in (16, 20):
        g.put("candle", x, y + 1, z0 + 6, candles="4", lit="true")
    g.put("gold_block", 18, y, z0 + 1); g.put(b + "_wall_banner", 16, y + 2, z0 + 1, facing="south"); g.put(b + "_wall_banner", 20, y + 2, z0 + 1, facing="south")
    g.put("chest", 14, y, z0 + 1, facing="south"); g.put("chest", 22, y, z0 + 1, facing="south")
    for z in range(z0 + 2, zc - 3, 3):            # cartes et registres
        g.fill("bookshelf", x0 + 1, y, z, x0 + 1, y + 2, z + 1)
    for x, z in ((8, z0 + 4), (8, z0 + 9)):
        g.put("cartography_table", x, y, z); g.put("dark_oak_slab", x + 1, y, z, type="top"); g.put("candle", x + 1, y + 1, z, candles="2", lit="true")
        g.put(banc, x, y, z + 1, facing="south")
    for i, z in enumerate((z0 + 7, z0 + 10)):    # dortoir : lits contre le mur est
        for x in (x1 - 1, x1 - 3):
            if x == x1 - 1 or i:
                _lit(g, COL[(i * 2 + x) % 8], x, y, z)
        g.put("chest", x1 - 2, y, z, facing="south")
    for x, z in ((8, z0 + 7), (18, z0 + 4), (18, z0 + 9), (28, z0 + 9), (8, zc + 3), (28, zc + 3)):
        g.hang(x, h2 - 1, z, 1)
    if cour:                                      # cour : deux chariots, ballots, portail
        K = rect(4, 2, 32, z0 - 1)
        g.pose("coarse_dirt", ronge(K), 0); g.pose("spruce_fence", {p for p in bord(K) if p[1] < z0 - 1}, 1)
        g.vide(rect(23, 2, 26, 2), 1, 1)
        g.vide({(8, z0)}, 1, 3); g.put("accent", 8, 3, z0); g.put("porte", 8, 1, z0, facing="north", half="lower"); g.put("porte", 8, 2, z0, facing="north", half="upper")
        g.vide({(8, z0 + 1), (8, z0 + 2)}, 1, 2)
        for x, c in ((13, a), (19, b)):
            for q in (0, 3):
                for z in (5, 9):
                    g.put("dark_oak_trapdoor", x + q + (0 if q else -1), 1, z, facing="east" if q else "west", open="true")
            g.fill("spruce_slab", x, 1, 5, x + 2, 1, 9, type="top")
            g.fill("barrel", x, 2, 6, x + 1, 2, 7, facing="up"); g.put("hay_block", x + 2, 2, 8)
            for z in (5, 9):
                g.fill("oak_fence", x, 2, z, x, 3, z); g.fill("oak_fence", x + 2, 2, z, x + 2, 3, z)
            g.fill(c + "_wool", x, 4, 5, x + 2, 4, 9)
        for x, h in ((28, 2), (29, 1), (30, 2)):
            g.fill("hay_block", x, 1, 9, x, h, 9)
    g.v.info = {"entree": cx}
    entites.garnir(g.v, "marchands", rng.randrange(1 << 30))
    return g.v
