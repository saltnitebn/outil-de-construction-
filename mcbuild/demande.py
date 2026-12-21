"""Demande en français -> (type, style, taille, nombre). Aucune IA nécessaire : instantané.

  « une cathédrale baroque »          -> cathedrale, baroque, grand
  « village de 15 maisons nordique »  -> village, nordique, n=15
  « petite tour gothique »            -> tour, gothique, petit
On peut forcer un paramètre : « cathedrale style=gothique taille=immense graine=4 ».
"""
import random
import re
import unicodedata

from . import gen
from .styles import ALIAS, STYLES

TYPE_MOTS = {
    "cathedrale": "cathedrale", "basilique": "cathedrale", "eglise": "cathedrale",
    "chapelle": "cathedrale", "abbaye": "cathedrale", "temple": "cathedrale",
    "village": "village", "hameau": "village", "ville": "village", "bourg": "village",
    "guilde": "guilde", "taverne": "guilde", "auberge": "guilde", "hall": "guilde",
    "tour": "tour", "donjon": "tour", "phare": "tour", "beffroi": "tour", "minaret": "tour",
    "maison": "maison", "chaumiere": "maison", "cabane": "maison", "chalet": "maison",
    "manoir": "maison", "ferme": "maison",
}
TAILLE_MOTS = {"petit": "petit", "petite": "petit", "mini": "petit", "chapelle": "petit",
               "eglise": "moyen", "moyen": "moyen", "moyenne": "moyen", "grand": "grand",
               "grande": "grand", "manoir": "grand", "immense": "immense", "enorme": "immense",
               "gigantesque": "immense", "geant": "immense", "geante": "immense", "basilique": "immense"}
STYLE_DEFAUT = {"cathedrale": "gothique"}
TAILLE_DEFAUT = {"cathedrale": "grand"}


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _slug(t):
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:40] or "construction"


def comprendre(texte):
    t = _norm(texte)
    forced = dict(re.findall(r"(\w+)=(\w+)", t))
    t_libre = re.sub(r"\w+=\w+", " ", t)
    mots = re.findall(r"[a-z]+", t_libre)
    typ = forced.get("type") or next((TYPE_MOTS[m] for m in mots if m in TYPE_MOTS), "maison")
    style = forced.get("style")
    if not style:
        for m in mots:
            if m in STYLES:
                style = m; break
        for k, v in ALIAS.items():
            if not style and k in t_libre:
                style = v
    style = ALIAS.get(style, style) or STYLE_DEFAUT.get(typ, "medieval")
    if style not in STYLES:
        raise ValueError(f"style inconnu {style!r} (connus : {', '.join(STYLES)})")
    taille = forced.get("taille") or next((TAILLE_MOTS[m] for m in reversed(mots) if m in TAILLE_MOTS), None) \
        or TAILLE_DEFAUT.get(typ, "moyen")
    nums = [int(n) for n in re.findall(r"\b(\d+)\b", t_libre)]
    n = int(forced.get("n") or forced.get("maisons") or (nums[0] if nums else 10))
    graine = int(forced.get("graine", 0)) if forced.get("graine", "").isdigit() else sum(map(ord, t))
    nom = forced.get("nom") or _slug(f"{typ}_{style}" + (f"_{n}" if typ == "village" else f"_{taille}"))
    return dict(type=typ, style=style, taille=taille, n=max(1, min(n, 60)), graine=graine, nom=nom)


def generer(texte):
    d = comprendre(texte)
    rng = random.Random(d["graine"])
    f = gen.TYPES[d["type"]]
    if d["type"] == "village":
        v = f(d["style"], n=d["n"], taille=d["taille"], rng=rng)
    else:
        v = f(d["style"], taille=d["taille"], rng=rng)
    v.meta = {"nom": d["nom"], "description": f"« {texte} » -> {d['type']} {d['style']} {d['taille']}",
              "style": d["style"], "tags": [d["type"]], "sol": True}
    return v, d
