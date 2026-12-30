"""Formes par emprise : un bâtiment = des ensembles de cases (x, z) que l'on élève, creuse et couvre.

Tout part d'une emprise E (set) : murs(E) = son contour, toit(E) = E rongée couche après couche.
Une croix, une abside ou un octogone se couvrent donc sans cas particulier.
"""
import math
import random

from . import blocks as B
from .gen import Gen
from .styles import slab, stairs

V4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
SENS = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
DIR = {v: k for k, v in SENS.items()}


def rect(x0, z0, x1, z1):
    return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}


def disque(cx, cz, r):
    n = math.ceil(r)
    return {(x, z) for x in range(int(cx) - n - 1, int(cx) + n + 2) for z in range(int(cz) - n - 1, int(cz) + n + 2)
            if math.hypot(x - cx, z - cz) <= r + .35}


def octo(cx, cz, r):
    return {(cx + a, cz + b) for a in range(-r, r + 1) for b in range(-r, r + 1) if abs(a) + abs(b) <= r * 1.42 + .3}


def bord(E):
    return {(x, z) for x, z in E if (x + 1, z) not in E or (x - 1, z) not in E or (x, z + 1) not in E or (x, z - 1) not in E}


def dilate(E, n=1):
    for _ in range(n):
        E = E | {(x + a, z + b) for x, z in E for a in (-1, 0, 1) for b in (-1, 0, 1)}
    return E


def ronge(E, n=1):
    for _ in range(n):
        E = E - bord(E)
    return E


class Bat(Gen):
    """Gen + opérations par emprise."""

    def pose(self, k, E, y0, y1=None, **kw):
        b = k if isinstance(k, B.Block) else self.blk(k, **kw)
        for x, z in E:
            for y in range(y0, (y0 if y1 is None else y1) + 1):
                self.put(b, x, y, z)

    def murs(self, E, y0, y1, k="mur"):
        self.pose(k, bord(E), y0, y1)

    def vide(self, E, y0, y1):
        self.pose("air", E, y0, y1)

    def toit(self, E, y, pente=2, clip=None, pignon="mur", fam=None, plein=None, n=99, creux=True, murs=None):
        """Couvre E à partir de y. pente = blocs montés par bloc rongé (2, 1 ou 0.5).

        clip : emprise réelle quand E a été prolongée au-delà des pignons (toit à deux pans).
        n : nombre de rangs (toit en appentis autour d'un corps plus haut)."""
        fam, plein = fam or self.st["toit"], plein or self.st["toit_plein"]
        es, dl = stairs(fam), slab(fam)
        clip = clip or E
        bouts = bord(murs or clip)  # murs : emprise des murs quand le toit déborde
        i = 0
        while E and i < n:
            bo = bord(E)
            for x, z in bo & clip:
                dehors = [(a, b) for a, b in V4 if (x + a, z + b) not in E]
                sens = SENS[(-dehors[0][0], -dehors[0][1])]
                if len(dehors) > 1 and (-dehors[0][0], -dehors[0][1]) in dehors:
                    sens = None  # faîtage : largeur 1
                if pente == .5:
                    self.put(dl, x, y + i // 2, z, type="bottom" if i % 2 == 0 else "top")
                    continue
                for j in range(int(pente) - 1):
                    self.put(plein, x, y + i * int(pente) + j, z)
                yy = y + (i + 1) * int(pente) - 1
                if sens:
                    self.put(es, x, yy, z, facing=sens)
                else:
                    self.put(dl, x, yy, z)
            dedans = (E - bo) & clip
            h = (i // 2, i // 2) if pente == .5 else (i * int(pente), (i + 1) * int(pente) - 1)
            if pignon:
                self.pose(pignon, dedans & bouts, y + h[0], y + h[1])
            if creux:
                self.vide(dedans - bouts, y + h[0], y + h[1])
            E = E - bo
            i += 1
        return y + math.ceil(i * pente)

    def baie(self, axe, c, m, y0, y1, k, larg=3, arc=None, prof=1):
        """Baie en arc brisé. axe 'x' : mur parallèle à x en z=c, centrée sur x=m (et inversement).
        k : bloc, ou fonction(d, y) -> bloc ; arc : famille d'escaliers posée dans les coins du haut."""
        r = larg // 2
        for d in range(-r, larg - r):
            sommet = y1 - abs(d) + (1 if larg > 5 and abs(d) == r else 0)
            for p in range(prof):
                for y in range(y0, sommet + 1):
                    x, z = (m + d, c - p) if axe == "x" else (c - p, m + d)
                    self.put(k(d, y) if callable(k) else k, x, y, z)
                if arc and d:
                    x, z = (m + d, c - p) if axe == "x" else (c - p, m + d)
                    f = ("east" if d > 0 else "west") if axe == "x" else ("south" if d > 0 else "north")
                    self.put(stairs(arc), x, sommet + 1, z, facing=f, half="top")

    def pinacle(self, x, z, y, h=3, k="pinacle", pointe="lightning_rod"):
        for i in range(h):
            self.put(k, x, y + i, z)
        self.put(pointe, x, y + h, z)

    def fleche(self, cx, cz, r, y, h, k="toit_plein", ajour=False):
        """Flèche octogonale de hauteur h ; ajour : seulement arêtes et anneaux (pierre à claire-voie)."""
        for i in range(h):
            rr = r * (1 - i / h)
            if ajour:
                for q in range(8):
                    a = math.radians(45 * q + 22.5)
                    self.put(k, round(cx + rr * math.cos(a)), y + i, round(cz + rr * math.sin(a)))
                if i % 5 == 0 or rr < 1.3:
                    self.pose(k, bord(disque(cx, cz, rr)) if rr > .8 else {(round(cx), round(cz))}, y + i)
                elif i % 5 == 2 and rr > 2:  # fleurons sur les arêtes
                    for a, b in V4:
                        self.put("pinacle", round(cx + (rr + .6) * a), y + i, round(cz + (rr + .6) * b))
            else:
                E = disque(cx, cz, rr) if rr > .7 else {(round(cx), round(cz))}
                self.pose(k, bord(E) if rr > 2 else E, y + i)
        return y + h

    def colimacon(self, cx, cz, y0, y1, fam="stone_brick", mur=None, repart=False):
        """Escalier tournant 3×3 (praticable) du sol y0 au plancher y1 ; ouvre les planchers traversés."""
        tour = [(-1, 1, "west"), (-1, 0, "north"), (-1, -1, "north"), (0, -1, "east"), (1, -1, "east"),
                (1, 0, "south"), (1, 1, "south"), (0, 1, "west")]
        self.pose("air", rect(cx - 1, cz - 1, cx + 1, cz + 1), y0 + 1, y1 + 2)
        for y in range(y0 + 1, y1 + 3):
            self.put(mur or "base", cx, y, cz)
        # un étage de plus reprend la vis là où le précédent s'est arrêté
        vis = self.__dict__.setdefault("vis", {})
        d0 = 4 if repart else vis.get((cx, cz, y0), 1)  # repart : petite volée le long du mur est, palier rebouché
        for i in range(y1 - y0):
            dx, dz, f = tour[(d0 + i) % 8]
            self.put(stairs(fam), cx + dx, y0 + 1 + i, cz + dz, facing=f)
        for i in range(y1 - y0, 8 if repart else y1 - y0 + 1):  # palier au niveau du plancher
            dx, dz, _ = tour[(d0 + i) % 8]
            self.put(mur or "base", cx + dx, y1, cz + dz)
        vis[cx, cz, y1] = (d0 + y1 - y0 + 1) % 8

    def patine(self, bloc, melange, graine=1):
        """Vieillit un mur : remplace `bloc` par taches (bruit basse fréquence) selon [(bloc, part)]."""
        rng = random.Random(graine)
        bruit = {}
        src = self.blk(bloc)
        opts = [(self.blk(k), p) for k, p in melange]
        for pos, b in list(self.v.cells.items()):
            if b == src:
                key = (pos[0] // 4, pos[1] // 3, pos[2] // 4)
                n = bruit.setdefault(key, rng.random())
                r = n * .7 + rng.random() * .3
                for o, p in opts:
                    if r < p:
                        self.v.cells[pos] = o
                        break
                    r -= p

    def lit(self, col, x, y, z, vers="north"):
        a, b = DIR[vers]
        self.put(col + "_bed", x, y, z, facing=vers, part="foot")
        self.put(col + "_bed", x + a, y, z + b, facing=vers, part="head")

    def arbre(self, x, y, z, bois="cherry_log", feuilles="cherry_leaves", h=5, r=2.6):
        self.fill(bois, x, y, z, x, y + h, z)
        for i, q in enumerate((r * .8, r, r, r * .6)):
            for a, b in disque(x, z, q):
                if self.get(a, y + h - 1 + i, b) in (None, B.AIR):
                    self.put(feuilles, a, y + h - 1 + i, b, persistent="true")
