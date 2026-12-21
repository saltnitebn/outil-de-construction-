"""Vrais blocs Minecraft pour l'atelier : modèles 3D et textures lus sur le PC du joueur.

Rien n'est copié dans le dépôt (les textures appartiennent à Mojang) : au lancement on
cherche le .jar du jeu installé (dossier .minecraft) ou un resource pack choisi, on lit
  assets/minecraft/blockstates/<bloc>.json  -> quel(s) modèle(s) pour quel état
  assets/minecraft/models/block/*.json      -> boîtes (elements), faces, textures, parents
  assets/minecraft/textures/block/*.png     -> rangées dans un atlas unique
et on envoie à l'interface la géométrie exacte de chaque état de bloc.
Sans jeu trouvé, l'atelier garde ses couleurs approchées.
"""
import glob
import io
import json
import os
import re
import zipfile

from PIL import Image

NS = "assets/minecraft/"
PREFERE = "1.21.1"  # version visée par les exports (voir export.py)

# Teintes de biome (plaines) appliquées aux faces « tintindex »
HERBE, FEUILLAGE, EAU = "#91bd59", "#77ab2f", "#3f76e4"
TEINTES = {"spruce_leaves": "#619961", "birch_leaves": "#80a755", "water": EAU, "bubble_column": EAU,
           "lily_pad": "#208030", "melon_stem": "#8ac040", "pumpkin_stem": "#8ac040",
           "attached_melon_stem": "#e0c71c", "attached_pumpkin_stem": "#e0c71c", "redstone_wire": "#b00000"}
_A_HERBE = ("grass_block", "short_grass", "tall_grass", "fern", "large_fern", "potted_fern", "sugar_cane")
_A_FEUILLAGE = ("oak_leaves", "jungle_leaves", "acacia_leaves", "dark_oak_leaves", "mangrove_leaves", "vine")
TRANSLUCIDE = ("stained_glass", "water", "ice", "slime_block", "honey_block", "nether_portal", "bubble_column")


def teinte(nom):
    if nom in TEINTES:
        return TEINTES[nom]
    if nom in _A_HERBE:
        return HERBE
    if nom in _A_FEUILLAGE:
        return FEUILLAGE
    return None


def _cle_version(v):
    return [int(n) for n in re.findall(r"\d+", v)[:3]]


def dossiers_minecraft():
    h = os.path.expanduser("~")
    return [os.path.join(os.environ.get("APPDATA", ""), ".minecraft"),
            os.path.join(h, "AppData", "Roaming", ".minecraft"),
            os.path.join(h, "Library", "Application Support", "minecraft"),
            os.path.join(h, ".minecraft"),
            os.path.join(h, ".var", "app", "com.mojang.Minecraft", ".minecraft")]


def _jar_valide(p):
    try:
        with zipfile.ZipFile(p) as z:
            z.getinfo(NS + "blockstates/stone.json")
        return True
    except (OSError, KeyError, zipfile.BadZipFile):
        return False


def trouver_jar(dossiers=None):
    """Le .jar du jeu installé : 1.21.1 si présent, sinon la version la plus récente."""
    jars = []
    for d in dossiers or dossiers_minecraft():
        for p in glob.glob(os.path.join(d, "versions", "*", "*.jar")):
            v = os.path.basename(os.path.dirname(p))
            if os.path.basename(p) == v + ".jar" and re.fullmatch(r"\d+\.\d+(\.\d+)?", v) and _jar_valide(p):
                jars.append((v, p))
    if not jars:
        return None
    for v, p in jars:
        if v == PREFERE:
            return p
    return max(jars, key=lambda vp: _cle_version(vp[0]))[1]


class Source:
    """Un .jar, un resource pack .zip ou un dossier (contenant assets/)."""

    def __init__(self, chemin):
        self.chemin = chemin
        self.zip = None
        if os.path.isfile(chemin):
            self.zip = zipfile.ZipFile(chemin)
            self.noms = set(self.zip.namelist())
            pref = [n[: n.index(NS)] for n in self.noms if NS + "textures/" in n][:1]
            self.racine = pref[0] if pref else ""  # pack zippé dans un sous-dossier
        elif os.path.isdir(chemin):
            self.racine = chemin
        else:
            raise FileNotFoundError(chemin)

    def lire(self, rel):
        if self.zip:
            n = self.racine + NS + rel
            return self.zip.read(n) if n in self.noms else None
        p = os.path.join(self.racine, NS, rel)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                return f.read()
        return None

    def lister(self, prefixe):
        if self.zip:
            d = self.racine + NS + prefixe
            return {n[len(d):] for n in self.noms if n.startswith(d) and not n.endswith("/")}
        base = os.path.join(self.racine, NS, prefixe)
        return {os.path.relpath(p, base).replace(os.sep, "/")
                for p in glob.glob(os.path.join(base, "**", "*"), recursive=True) if os.path.isfile(p)}


class Ressources:
    """Sources par priorité (resource pack d'abord, puis le jeu)."""

    def __init__(self, chemins):
        self.sources = [Source(c) for c in chemins]
        self._json = {}
        self._modeles = {}
        self.atlas_png, self.tuiles, self.tuile, self.cols = self._atlas()

    @classmethod
    def auto(cls, choix=None):
        """choix = jar ou resource pack donné par l'utilisateur (sinon le jeu installé)."""
        jar = trouver_jar()
        chemins = []
        if choix:
            chemins.append(choix)
        if jar and jar not in chemins:
            chemins.append(jar)
        return cls(chemins) if chemins else None

    def description(self):
        return " + ".join(os.path.basename(s.chemin) for s in self.sources)

    def lire(self, rel):
        for s in self.sources:
            d = s.lire(rel)
            if d is not None:
                return d
        return None

    def json(self, rel):
        if rel not in self._json:
            d = self.lire(rel)
            self._json[rel] = json.loads(d) if d else None
        return self._json[rel]

    # --- atlas ------------------------------------------------------------------
    def _atlas(self):
        noms = set()
        for s in self.sources:
            noms |= {n[:-4] for n in s.lister("textures/block/") if n.endswith(".png") and "/" not in n}
        noms = sorted(noms)
        imgs = {}
        tuile = 16
        for n in noms:
            try:
                im = Image.open(io.BytesIO(self.lire(f"textures/block/{n}.png"))).convert("RGBA")
            except Exception:  # noqa: BLE001 — texture illisible : ignorée
                continue
            w = im.width
            im = im.crop((0, 0, w, w))  # textures animées : 1re image
            imgs[n] = im
            if n == "stone":
                tuile = w
        cols = 64
        lignes = (len(imgs) + 1 + cols - 1) // cols
        atlas = Image.new("RGBA", (cols * tuile, lignes * tuile), (0, 0, 0, 0))
        # tuile 0 : grain gris pour les blocs sans modèle (coffres, lits, panneaux…)
        grain = Image.effect_noise((tuile, tuile), 18).convert("L").point(lambda v: 200 + v // 5)
        atlas.paste(Image.merge("RGBA", (grain, grain, grain, Image.new("L", (tuile, tuile), 255))), (0, 0))
        tuiles = {}
        for i, (n, im) in enumerate(imgs.items(), 1):
            if im.width != tuile:
                im = im.resize((tuile, tuile), Image.NEAREST)
            atlas.paste(im, ((i % cols) * tuile, (i // cols) * tuile))
            tuiles[n] = i
        b = io.BytesIO()
        atlas.save(b, "PNG")
        return b.getvalue(), tuiles, tuile, cols

    def info_atlas(self):
        return {"tuile": self.tuile, "cols": self.cols,
                "lignes": (max(self.tuiles.values(), default=0) + self.cols) // self.cols}

    # --- modèles ----------------------------------------------------------------
    def modele(self, ref):
        """Modèle résolu : {textures, elements} avec l'héritage des parents."""
        ref = ref.split(":")[-1]
        if "/" not in ref:
            ref = "block/" + ref
        if ref in self._modeles:
            return self._modeles[ref]
        self._modeles[ref] = None  # garde contre les boucles
        m = self.json(f"models/{ref}.json")
        if m is None:
            return None
        par = self.modele(m["parent"]) if "parent" in m and not m["parent"].endswith("builtin/generated") else None
        tex = dict(par["textures"]) if par else {}
        tex.update(m.get("textures") or {})
        el = m.get("elements") if "elements" in m else (par["elements"] if par else [])
        res = {"textures": tex, "elements": el}
        self._modeles[ref] = res
        return res

    def _texture(self, tex, cle, prof=0):
        while cle and cle.startswith("#") and prof < 10:
            cle, prof = tex.get(cle[1:]), prof + 1
        if not cle:
            return 0
        nom = cle.split(":")[-1]
        nom = nom[6:] if nom.startswith("block/") else nom
        return self.tuiles.get(nom, 0)

    def _choisir(self, etat, props):
        """Liste des (modèle, x, y) pour un état de bloc."""
        def un(a):
            return a[0] if isinstance(a, list) else a

        def vrai(cond):
            if "OR" in cond:
                return any(vrai(c) for c in cond["OR"])
            if "AND" in cond:
                return all(vrai(c) for c in cond["AND"])
            return all(props.get(k) in str(v).split("|") for k, v in cond.items())

        if "variants" in etat:
            for cle, a in etat["variants"].items():
                paires = [kv.split("=") for kv in cle.split(",") if kv]
                if all(props.get(k) == v for k, v in paires):
                    return [un(a)]
            return [un(next(iter(etat["variants"].values())))]
        return [un(p["apply"]) for p in etat.get("multipart", []) if vrai(p.get("when") or {})]

    def bloc(self, nom, props):
        """Géométrie pour l'interface : [{x, y, el:[{de, a, rot, faces:{dir:[tuile, uv, cull, teinte, rot]}}]}]."""
        etat = self.json(f"blockstates/{nom}.json")
        if not etat:
            return None
        parties = []
        for a in self._choisir(etat, props):
            m = self.modele(a.get("model", ""))
            if not m:
                continue
            tex, els = m["textures"], []
            for e in m["elements"] or []:
                faces = {}
                for d, f in (e.get("faces") or {}).items():
                    faces[d] = [self._texture(tex, f.get("texture")), f.get("uv"), f.get("cullface"),
                                1 if "tintindex" in f else 0, f.get("rotation", 0)]
                els.append({"de": e["from"], "a": e["to"], "rot": e.get("rotation"),
                            "ombre": e.get("shade", True), "faces": faces})
            if els:
                parties.append({"x": a.get("x", 0), "y": a.get("y", 0), "el": els})
        if not parties and nom in ("water", "lava", "bubble_column"):  # fluides : cube texturé
            t = self.tuiles.get("lava_still" if nom == "lava" else "water_still", 0)
            faces = {d: [t, None, d, 0 if nom == "lava" else 1, 0]
                     for d in ("down", "up", "north", "south", "west", "east")}
            parties = [{"x": 0, "y": 0, "el": [{"de": [0, 0, 0], "a": [16, 14.5, 16], "faces": faces}]}]
        return parties or None


def plein(parties):
    """Contient un cube entier à 6 faces (herbe : cube + calque) : on peut cacher les faces voisines."""
    if not parties or len(parties) != 1:
        return False
    return any(e["de"] == [0, 0, 0] and e["a"] == [16, 16, 16] and not e.get("rot") and len(e["faces"]) == 6
               for e in parties[0]["el"])
