"""Demande en français -> programme de construction. Aucune IA nécessaire : instantané.

  « une cathédrale baroque »                         -> bâtiment seul : cathédrale baroque
  « village de 15 maisons nordique »                  -> village, 15 maisons
  « ville de 50 maisons avec une cathédrale, un château
    et des remparts en cercle »                       -> ville + monuments + enceinte ronde
  « château comme Neuschwanstein »                    -> château inspiré de la référence validée
On peut forcer un paramètre : « cathedrale style=gothique taille=immense graine=4 ».
Le programme (dict) est aussi ce que remplit l'écran « Que veux-tu bâtir ? » de l'atelier.
"""
import random
import re
import unicodedata

from . import batisses, blocks, gen, logis, references, ville
from .styles import ALIAS, STYLES

ECHELLES = ["batiment", "village", "ville", "pays", "empire", "continent"]
BATIMENTS = ["maison", "guilde", "tour", "cathedrale", "chateau"]
MONUMENTS = ["cathedrale", "chateau", "guilde", "tour"]

TYPE_MOTS = {
    "cathedrale": "cathedrale", "basilique": "cathedrale", "eglise": "cathedrale",
    "chapelle": "cathedrale", "abbaye": "cathedrale", "temple": "cathedrale", "mosquee": "cathedrale",
    "chateau": "chateau", "forteresse": "chateau", "palais": "chateau", "citadelle": "chateau",
    "village": "village", "hameau": "village",
    "ville": "ville", "cite": "ville", "bourg": "ville", "capitale": "ville",
    "guilde": "guilde", "taverne": "guilde", "auberge": "guilde",
    "tour": "tour", "donjon": "tour", "phare": "tour", "beffroi": "tour", "minaret": "tour",
    "maison": "maison", "chaumiere": "maison", "cabane": "maison", "chalet": "maison",
    "manoir": "maison", "ferme": "maison",
    "pays": "pays", "royaume": "pays", "empire": "empire", "continent": "continent",
}
TAILLE_MOTS = {"petit": "petit", "petite": "petit", "mini": "petit", "chapelle": "petit",
               "eglise": "moyen", "moyen": "moyen", "moyenne": "moyen", "grand": "grand",
               "grande": "grand", "manoir": "grand", "immense": "immense", "enorme": "immense",
               "gigantesque": "immense", "geant": "immense", "geante": "immense", "basilique": "immense"}
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
           "huit": 8, "neuf": 9, "dix": 10, "douze": 12, "quinze": 15, "vingt": 20, "trente": 30,
           "quarante": 40, "cinquante": 50, "soixante": 60, "cent": 100, "des": 1, "plusieurs": 3}
STYLE_DEFAUT = {"cathedrale": "gothique"}
TAILLE_DEFAUT = {"cathedrale": "grand", "chateau": "grand"}


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _slug(t):
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:40] or "construction"


def _compte(mots, i):
    """Nombre juste avant mots[i] (« 3 tours », « deux châteaux », « une cathédrale »)."""
    for j in (i - 1, i - 2):
        if j >= 0:
            m = mots[j]
            if m.isdigit():
                return int(m)
            if m in NOMBRES:
                return NOMBRES[m]
    return 1


def comprendre(texte):
    t = _norm(texte)
    forced = dict(re.findall(r"(\w+)=(\w+)", t))
    t_libre = re.sub(r"\w+=\w+", " ", t)
    mots = re.findall(r"[a-z]+|\d+", t_libre)
    trouves = [(i, TYPE_MOTS[m.rstrip("sx")] if m not in TYPE_MOTS and m.rstrip("sx") in TYPE_MOTS
                else TYPE_MOTS[m]) for i, m in enumerate(mots) if m in TYPE_MOTS or m.rstrip("sx") in TYPE_MOTS]
    types = [ty for _, ty in trouves]
    # échelle : le plus grand ensemble nommé ; sinon un bâtiment seul (le premier nommé)
    echelle = forced.get("echelle") or next((e for e in reversed(ECHELLES[1:]) if e in types), "batiment")
    typ = forced.get("type") or (echelle if echelle != "batiment" else (types[0] if types else "maison"))
    ref = references.cherche_nom(texte)
    if ref and not types:  # « Westminster », « Carcassonne » tout court : le nom dit déjà quoi bâtir
        typ = forced.get("type") or ref["type"]
        echelle = "ville" if typ == "ville" else echelle
    style = forced.get("style")
    if not style:
        for m in mots:
            if m in STYLES:
                style = m; break
        for k, v in ALIAS.items():
            if not style and re.search(r"\b" + k, t_libre):
                style = v
    style = ALIAS.get(style, style) or (ref or {}).get("base") or STYLE_DEFAUT.get(typ, "medieval")
    if style not in STYLES:
        raise ValueError(f"style inconnu {style!r} (connus : {', '.join(STYLES)})")
    taille = forced.get("taille") or next((TAILLE_MOTS[m] for m in reversed(mots) if m in TAILLE_MOTS), None) \
        or TAILLE_DEFAUT.get(typ, "moyen")
    # nombre de maisons : « 50 maisons », « village de 15 »
    n = forced.get("n") or forced.get("maisons")
    if n is None:
        for i, m in enumerate(mots):
            if m.startswith(("maison", "habitation", "foyer", "batiment")):
                n = _compte(mots, i) if (i and (mots[i - 1].isdigit() or mots[i - 1] in NOMBRES)) else None
                if n:
                    break
    if n is None:
        nums = [int(m) for m in mots if m.isdigit()]
        n = nums[0] if nums else (12 if typ == "village" else 40)
    prog = dict(echelle=echelle, type=typ, style=style, taille=taille, n=max(1, min(int(n), 300)),
                maisons=max(1, min(int(n), 300)), reference=(ref or {}).get("id"))
    if echelle in ("village", "ville", "pays", "empire", "continent"):
        for m in MONUMENTS:
            prog[m] = 0
        for i, ty in trouves:
            if ty in MONUMENTS:
                prog[ty] += _compte(mots, i)
        if ref and ref["type"] in ("chateau", "cathedrale"):
            prog["ref_" + ref["type"]] = ref["id"]
            prog["reference"] = None
        if any(m.startswith(("rempart", "muraille", "enceinte", "fortif")) for m in mots):
            prog["remparts"] = "aucun" if re.search(r"(sans|pas de) (rempart|muraille|enceinte)", t_libre) else \
                "carre" if re.search(r"carre|rectang", t_libre) else \
                "cercle" if re.search(r"cercle|rond|circul", t_libre) else "naturel"
        else:
            prog["remparts"] = None  # défaut : ville = naturel, village = aucun
    graine = int(forced["graine"]) if forced.get("graine", "").isdigit() else sum(map(ord, t))
    prog["graine"] = graine
    if forced.get("nom"):
        nom = forced["nom"]
    elif echelle in ("village", "ville"):
        nom = _slug(f"{echelle}_{style}_{prog['maisons']}")
    else:
        nom = _slug(f"{typ}_{(ref or {}).get('id') or style}_{taille}")
    prog["nom"] = nom
    return prog


def generer(demande):
    """Texte libre ou programme (dict) -> (Volume, programme complété)."""
    d = comprendre(demande) if isinstance(demande, str) else dict(demande)
    d.setdefault("graine", 0)
    d.setdefault("taille", "moyen")
    d.setdefault("style", "medieval")
    rng = random.Random(d["graine"])
    ech = d.get("echelle", "batiment")
    if ech in ("pays", "empire", "continent"):
        raise ValueError(f"« {ech} » arrive bientôt : pour l'instant, choisis un village ou une ville.")
    info = {}
    if ech in ("village", "ville"):
        v = ville.gen_ville(d, rng)
        info = v.info
        quoi = f"{ech} {d['style']}"
    else:
        typ = d.get("type", "maison")
        ref = references.tout().get(d.get("reference") or "")
        if ref and ref["id"] in batisses.DEDIEES:  # bâtisse reconstruite pour elle-même
            typ = d["type"] = ref["type"]
            v = batisses.DEDIEES[ref["id"]](rng)
            d["taille"] = "unique"
            if not isinstance(demande, str) or "nom=" not in demande:
                d["nom"] = ref["id"]
        elif typ == "chateau":
            ref = ref if ref and ref["type"] == "chateau" else references.choisir("chateau", d["style"], rng)
            v = ville.gen_chateau(d["style"], d["taille"], rng, ref)
        elif typ == "cathedrale":
            if not (ref and ref["type"] == "cathedrale"):
                # variété : le style seul, ou une cathédrale validée de la même famille
                ref = None if d["style"] in ville.CULTE_PROPRE else rng.choice([None] + [r for r in references.tout().values() if r["type"] == "cathedrale"
                                           and r.get("base") == d["style"] and not r.get("seule")])
            v = ville.gen_culte(d["style"], d["taille"], rng, ref)
        elif typ == "guilde":
            v = logis.guilde(d["style"], rng, d["taille"])
        elif typ == "maison":
            t = {"petit": (7, 7, 1), "moyen": (9, 9, 2), "grand": (11, 11, 2), "immense": (13, 13, 3)}[d["taille"]]
            v = logis.maison(d["style"], *t, rng)
            for x in range(v.size[0]):  # posée seule : un peu de terrain autour
                for z in range(v.size[2]):
                    if v.get(x, 0, z) is None:
                        v.cells[x, 0, z] = blocks.parse("grass_block")
        else:
            v = gen.TYPES[typ](d["style"], taille=d["taille"], rng=rng)
        info = {"reference": (ref or {}).get("nom")}
        quoi = f"{typ} {d['style']} {d['taille']}"
    d["inspire"] = info.get("reference")
    d["details"] = info
    v.meta = {"nom": d["nom"], "description": quoi + (f", inspiré de {d['inspire']}" if d.get("inspire") else ""),
              "style": d["style"], "tags": [d.get("type", ech)], "sol": True}
    return v, d
