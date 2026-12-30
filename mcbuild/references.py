"""Bâtisses de référence validées par Nathan -> paramètres des générateurs.

references/batisses.yaml : la liste triée (seules les entrées « valide » comptent).
references/gabarits.yaml : pour chacune, type de générateur, palette et proportions.
"""
import functools
import os
import unicodedata

import yaml

from .plan import ROOT
from .styles import STYLES

DOSSIER = os.path.join(ROOT, "references")
FICHIER = os.path.join(DOSSIER, "batisses.yaml")


def charger(statut=None, famille=None, region=None):
    with open(FICHIER, encoding="utf-8") as f:
        liste = yaml.safe_load(f)["batisses"]
    return [b for b in liste
            if (statut is None or b["statut"] == statut)
            and (famille is None or b["famille"] == famille)
            and (region is None or b["region"] == region)]


def valides(**filtres):
    return charger(statut="valide", **filtres)


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


@functools.lru_cache(maxsize=None)
def tout():
    """id -> {nom, lieu, famille, type, base, palette, ...} pour les seules bâtisses validées."""
    bat = {b["id"]: b for b in valides()}
    with open(os.path.join(DOSSIER, "gabarits.yaml"), encoding="utf-8") as f:
        gab = yaml.safe_load(f) or {}
    return {i: {**bat[i], **g, "id": i} for i, g in gab.items() if i in bat}


def palette(ref):
    """Palette complète d'une référence : style de base + blocs remplacés."""
    st = dict(STYLES[ref.get("base", "medieval")])
    st.update(ref.get("palette") or {})
    return st


def cherche_nom(texte):
    """Une référence nommée dans la demande (« comme Carcassonne », « style Neuschwanstein »)."""
    t = _norm(texte)
    for i, r in tout().items():
        mots = [i] + [m for m in _norm(r["nom"]).replace("-", " ").split() if len(m) > 4
                      and m not in ("chateau", "cathedrale", "palais", "eglise", "ville", "vieille", "petite",
                                    "venise", "maison", "grande", "mosquee", "fermes")]
        if any(m in t for m in mots + r.get("mots", [])):
            return r
    return None


# styles voisins, dans l'ordre de préférence, quand aucune référence n'a exactement ce style
PROCHES = {"medieval": ["medieval", "gothique"], "gothique": ["gothique", "medieval"],
           "baroque": ["baroque", "gothique"], "nordique": ["nordique", "medieval"],
           "japonais": ["japonais"], "desert": ["desert"]}


def choisir(typ, style=None, rng=None, nom=None):
    """Référence validée pour un type (chateau, cathedrale, ville), proche du style si possible."""
    if nom:
        r = tout().get(nom)
        if r and r["type"] == typ:
            return r
    refs = [r for r in tout().values() if r["type"] == typ and not r.get("seule")]
    if not refs:
        return None
    for b in PROCHES.get(style, [style]):
        proches = [r for r in refs if r.get("base") == b]
        if proches:
            break
    else:
        proches = refs
    return (rng.choice(proches) if rng else proches[0])
