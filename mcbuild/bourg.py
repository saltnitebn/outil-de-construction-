"""Petits bâtiments de la place : mairie (13×13), guilde des aventuriers et guilde des marchands (13×13).

Tous : façade au sud, porte au milieu, rez-de-chaussée et étage reliés par un escalier tournant.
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
