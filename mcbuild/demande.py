"""Demande en français -> programme de construction. Aucune IA nécessaire : instantané.

  « une cathédrale baroque »                         -> bâtiment seul : cathédrale baroque
  « village de 15 maisons nordique »                  -> village, 15 maisons
  « bourg de 25 maisons »                             -> entre village et ville : mairie et deux guildes sur la place
  « ville de 50 maisons avec une cathédrale, un château
    et des remparts en cercle »                       -> ville + monuments + enceinte ronde
  « château comme Neuschwanstein »                    -> château inspiré de la référence validée
  « place de marché avec 6 échoppes »                 -> place, emplacements vides de 5×4 à garnir
  « pyramide maya », « grande pyramide égyptienne »      -> pyramide visitable (mcbuild/pyramide.py)
  « très petite guilde des marchands », « mairie »         -> petits bâtiments de la place (mcbuild/bourg.py)
  « guilde largeur=40 profondeur=30 »                 -> le plus grand qui tient dans ce terrain (taille exacte pour une place)
On peut forcer un paramètre : « cathedrale style=gothique taille=immense graine=4 ».
Le programme (dict) est aussi ce que remplit l'écran « Que veux-tu bâtir ? » de l'atelier.
"""
import difflib
import random
import re
import unicodedata

from . import batisses, blocks, bourg, chateau, entites, gen, logis, maisons, place, pyramide, references, ville
from .plan import Volume
from .styles import ALIAS, STYLES

ECHELLES = ["batiment", "village", "bourg", "ville", "pays", "empire", "continent"]
BATIMENTS = ["maison", "guilde", "tour", "cathedrale", "chateau", "place", "pyramide", "mairie"]
MONUMENTS = ["cathedrale", "chateau", "guilde", "pyramide", "tour"]
PLACE = ["mairie", "aventuriers", "marchands"]   # près de la place des bourgs et des villes, jamais dans un village

PAS_AU_VILLAGE = "Pas de guilde ni de mairie dans un village. Demande un bourg ou une ville : la mairie et les deux guildes y sont posées près de la place."

TYPE_MOTS = {
    "cathedrale": "cathedrale", "basilique": "cathedrale", "eglise": "cathedrale",
    "chapelle": "cathedrale", "abbaye": "cathedrale", "temple": "cathedrale", "mosquee": "cathedrale",
    "chateau": "chateau", "forteresse": "chateau", "palais": "chateau", "citadelle": "chateau",
    "village": "village", "hameau": "village",
    "ville": "ville", "cite": "ville", "bourg": "bourg", "bourgade": "bourg", "capitale": "ville",
    "guilde": "guilde", "taverne": "guilde", "auberge": "guilde", "mairie": "mairie",
    "tour": "tour", "donjon": "tour", "phare": "tour", "beffroi": "tour", "minaret": "tour",
    "maison": "maison", "chaumiere": "maison", "cabane": "maison", "chalet": "maison",
    "manoir": "maison", "ferme": "maison", "longere": "maison", "grange": "maison",
    "place": "place", "marche": "place", "agora": "place", "forum": "place",
    "pyramide": "pyramide", "kheops": "pyramide", "gizeh": "pyramide", "kukulkan": "pyramide", "chichen": "pyramide", "castillo": "pyramide",
    "pays": "pays", "royaume": "pays", "empire": "empire", "continent": "continent",
}
TAILLE_MOTS = {"petit": "petit", "petite": "petit", "mini": "mini", "chapelle": "petit",
               "eglise": "moyen", "moyen": "moyen", "moyenne": "moyen", "grand": "grand",
               "grande": "grand", "manoir": "grand", "immense": "immense", "enorme": "immense",
               "gigantesque": "immense", "geant": "immense", "geante": "immense", "basilique": "immense"}
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
           "huit": 8, "neuf": 9, "dix": 10, "douze": 12, "quinze": 15, "vingt": 20, "trente": 30,
           "quarante": 40, "cinquante": 50, "soixante": 60, "cent": 100, "des": 1, "plusieurs": 3}
STYLE_DEFAUT = {"cathedrale": "gothique"}
PARAMS = ("type", "echelle", "style", "taille", "n", "maisons", "version", "emplacements", "graine", "nom", "largeur", "profondeur")
TAILLES = ["immense", "grand", "moyen", "petit", "mini", "nain"]
MAYA = r"\b(maya|mexi|yucatan|chichen|kukulkan|castillo)"
TAILLE_DEFAUT = {"pyramide": "grand", "cathedrale": "grand", "chateau": "grand"}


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


def _entier(forced, k, mini=1, maxi=1000):
    v = forced.get(k)
    if v is None:
        return None
    if not v.isdigit() or not mini <= int(v) <= maxi:
        raise ValueError(f"{k}={v} : il faut un nombre entier entre {mini} et {maxi}")
    return int(v)


def _pas_compris(texte, mots):
    """Rien de reconnu : on le dit, avec le mot connu le plus proche s'il y a une faute de frappe."""
    connus = list(TYPE_MOTS)
    for m in mots:
        proche = difflib.get_close_matches(m, connus, 1, .8) if len(m) > 3 and m not in connus else []
        if proche:
            return ValueError(f"Je n'ai pas compris « {texte.strip()} ». Tu voulais dire « {proche[0]} » ?")
    return ValueError(f"Je n'ai pas compris quoi bâtir dans « {texte.strip()} ». Je sais faire : maison, mairie, guilde, tour, cathédrale "
                      "(église, temple, mosquée), château, pyramide, place de marché, village, bourg, ville, ou une bâtisse validée par son nom "
                      "(« Neuschwanstein », « Carcassonne »).")


def comprendre(texte):
    t = _norm(texte)
    forced = dict(re.findall(r"(\w+)=([\w-]+)", t))
    for k in forced:
        if k not in PARAMS:
            proche = difflib.get_close_matches(k, PARAMS, 1)
            raise ValueError(f"paramètre inconnu : {k}=" + (f" (tu voulais dire {proche[0]}= ?)" if proche else f" (connus : {', '.join(PARAMS)})"))
    t_libre = re.sub(r"\w+=[\w-]+", " ", t)
    largeur, profondeur = _entier(forced, "largeur"), _entier(forced, "profondeur")
    for a, b in re.findall(r"(\d+) ?[x×] ?(\d+)", t_libre):   # « 40x30 » ; 5x4 est la taille d'une échoppe
        if min(int(a), int(b)) >= 7 and largeur is None and profondeur is None:
            largeur, profondeur = int(a), int(b)
    t_libre = re.sub(r"\d+ ?[x×] ?\d+", " ", t_libre)
    t_libre = re.sub(r"hotels? de ville", "mairie", t_libre)
    t_libre = re.sub(r"maison de (ville|bourg)", "maison etroite", t_libre)
    t_libre = re.sub(r"(tres|toute) petite?s?\b", "mini", t_libre)
    if forced.get("taille", "").replace("-", "_") in ("tres_petit", "tres_petite"):
        forced["taille"] = "mini"
    mots = re.findall(r"[a-z]+|\d+", t_libre)
    trouves = [(i, TYPE_MOTS[m.rstrip("sx")] if m not in TYPE_MOTS and m.rstrip("sx") in TYPE_MOTS
                else TYPE_MOTS[m]) for i, m in enumerate(mots) if m in TYPE_MOTS or m.rstrip("sx") in TYPE_MOTS]
    refuses = {ty for i, ty in trouves if set(mots[max(0, i - 2):i]) & {"sans", "ni"} or mots[max(0, i - 2):i] == ["pas", "de"]}
    trouves = [(i, ty) for i, ty in trouves if ty not in refuses]   # « sans château ni guilde »
    if re.search(r"(echoppe|boutique|magasin|etal|stand)s?( \w+)? marche", t_libre):   # une échoppe n'est pas une place
        trouves = [(i, ty) for i, ty in trouves if ty != "place"]
    if re.search(MAYA, t_libre):   # « temple maya », « El Castillo » : une pyramide à degrés
        trouves = [(i, "pyramide" if mots[i].startswith("temple") else ty) for i, ty in trouves]
    if "azteque" in t_libre and any(ty == "pyramide" for _, ty in trouves):
        raise ValueError("Je sais faire les pyramides égyptiennes et mayas, pas encore les aztèques.")
    types = [ty for _, ty in trouves]
    # échelle : le plus grand ensemble nommé ; sinon un bâtiment seul (le premier nommé)
    echelle = forced.get("echelle") or next((e for e in reversed(ECHELLES[1:]) if e in types), "batiment")
    typ = forced.get("type") or (echelle if echelle != "batiment" else (types[0] if types else "maison"))
    ref = references.cherche_nom(texte)
    for k, connus in (("type", BATIMENTS + ["village", "bourg", "ville"]), ("echelle", ECHELLES), ("taille", TAILLES)):
        if k in forced and forced[k] not in connus:
            raise ValueError(f"{k}={forced[k]} inconnu (connus : {', '.join(connus)})")
    if forced.get("type") in ECHELLES:
        echelle = forced["type"]
    if not types and not ref and "type" not in forced and echelle == "batiment":
        raise _pas_compris(texte, mots)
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
        or ("immense" if largeur or profondeur else TAILLE_DEFAUT.get(typ, "moyen"))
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
        n = nums[0] if nums else {"village": 12, "bourg": 25}.get(typ, 80 if "capitale" in t_libre else 40)
    prog = dict(echelle=echelle, type=typ, style=style, taille=taille, n=max(1, min(int(n), 300)),
                maisons=max(1, min(int(n), 300)), reference=(ref or {}).get("id"))
    if largeur or profondeur:
        prog.update(largeur=largeur, profondeur=profondeur)
    if typ == "guilde":   # deux versions, chacune en grand et en très petit
        v = forced.get("version") or ("marchands" if re.search(r"marchand|commerc|negoc", t_libre) else "aventuriers")
        if v not in bourg.VERSIONS:
            raise ValueError(f"version={v} inconnue (connues : {', '.join(bourg.VERSIONS)})")
        prog["reference"] = v
    elif typ == "maison" and STYLES[style].get("maisons") != "plat":
        prog["reference"] = maisons.cherche(t_libre)
    elif typ == "mairie":
        prog["reference"], prog["taille"] = None, "petit"
        taille = "petit"
    if typ == "pyramide" or "pyramide" in types:
        quel = "maya" if re.search(MAYA, t_libre) else "egyptienne"
        if typ == "pyramide":
            prog["reference"] = quel
            prog["style"] = "medieval" if quel == "maya" else "desert"
        else:
            prog["ref_pyramide"] = quel
    if typ == "place":
        k = _entier(forced, "emplacements", 1, 200) or _entier(forced, "n", 1, 200)
        for i, m in enumerate(mots):
            if k is None and i and re.match(r"(emplacement|echoppe|etal|etalage|stand|boutique|comptoir|magasin)s?$", m) \
                    and (mots[i - 1].isdigit() or NOMBRES.get(mots[i - 1], 0) and mots[i - 1] not in ("des", "plusieurs")):
                k = _compte(mots, i)
        prog["emplacements"] = k
        prog["n"] = k or 0
    if echelle in ("village", "bourg", "ville", "pays", "empire", "continent"):
        for m in MONUMENTS:
            prog[m] = 0
        for i, ty in trouves:
            if echelle == "village" and ty in ("mairie", "guilde"):
                raise ValueError(PAS_AU_VILLAGE)
            petite = ty == "guilde" and (set(mots[max(0, i - 1):i + 1]) & {"mini"} or any(m.startswith("marchand") for m in mots[i + 1:i + 3]))
            if ty in MONUMENTS and not petite:   # les petites guildes et la mairie viennent d'office
                prog[ty] += _compte(mots, i)
        prog["sans"] = [b for b, ty in zip(PLACE, ("mairie", "guilde", "guilde")) if ty in refuses]
        if ref and ref["type"] in ("chateau", "cathedrale"):
            prog["ref_" + ref["type"]] = ref["id"]
            prog["reference"] = None
        if any(m.startswith(("rempart", "muraille", "enceinte", "fortif")) for m in mots):
            prog["remparts"] = "aucun" if re.search(r"(sans|pas de) (rempart|muraille|enceinte)", t_libre) else \
                "carre" if re.search(r"carre|rectang", t_libre) else \
                "cercle" if re.search(r"cercle|rond|circul", t_libre) else "naturel"
        else:
            prog["remparts"] = None  # défaut : bourg et ville = naturel, village = aucun
    graine = int(forced["graine"]) if forced.get("graine", "").isdigit() else sum(map(ord, t))
    prog["graine"] = graine
    if forced.get("nom"):
        nom = forced["nom"]
    elif echelle in ("village", "bourg", "ville"):
        nom = _slug(f"{echelle}_{style}_{prog['maisons']}")
    elif typ == "pyramide":
        nom = _slug(f"pyramide_{prog['reference']}_{taille}")
    else:
        nom = _slug(f"{typ}_{prog['reference'] + '_' if typ == 'maison' and prog['reference'] else ''}{'marchands_' if prog['reference'] == 'marchands' else ''}{(ref or {}).get('id') or style}" + ("" if typ == "maison" and prog["reference"] else f"_{taille}"))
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
        raise ValueError(f"« {ech} » arrive bientôt : pour l'instant, choisis un village, un bourg ou une ville.")
    info = {}
    if ech in ("village", "bourg", "ville"):
        if ech == "village" and d.get("guilde"):
            raise ValueError(PAS_AU_VILLAGE)
        if d.get("largeur") or d.get("profondeur"):
            raise ValueError("largeur= et profondeur= valent pour un bâtiment ou une place, pas encore pour un village, un bourg ou une ville")
        v = ville.gen_ville(d, rng)
        info = v.info
        quoi = f"{ech} {d['style']}"
    else:
        if d.get("type") != "place" and (d.get("largeur") or d.get("profondeur")):
            v, ref = _au_mieux(d)
        else:
            v, ref = _batir(d, rng)
        if d["type"] == "place":
            info = dict(v.info)
            d["taille"] = f"{v.size[0]}x{v.size[2]}"
            if d["nom"].startswith(f"place_{d['style']}"):
                d["nom"] = f"place_{d['style']}_{d['taille']}"
        elif d["taille"] == "unique" and (not isinstance(demande, str) or "nom=" not in demande):
            d["nom"] = ref["id"]
        info["reference"] = (ref or {}).get("nom")
        quoi = f"pyramide {ref['id']} {d['taille']}" if d["type"] == "pyramide" else f"{d['type']} {d['style']} {d['taille']}"
    entites.garnir(v, d.get("type") if ech == "batiment" else "maison", d["graine"])
    info["lits"] = sum(b.name.endswith("_bed") and b.props.get("part") == "foot" for b in v.cells.values())
    d["inspire"] = info.get("reference")
    d["details"] = info
    v.meta = {"nom": d["nom"], "description": quoi + (f", inspiré de {d['inspire']}" if d.get("inspire") else ""),
              "style": d["style"], "tags": [d.get("type", ech)], "sol": True}
    return v, d


def _terrain(v):
    """Bâtiment posé seul : un peu d'herbe autour."""
    for x in range(v.size[0]):
        for z in range(v.size[2]):
            if v.get(x, 0, z) is None:
                v.cells[x, 0, z] = blocks.parse("grass_block")
    return v


def _batir(d, rng):
    """Un bâtiment seul -> (Volume, référence ou None)."""
    typ = d.setdefault("type", "maison")
    ref = references.tout().get(d.get("reference") or "")
    if typ == "place":
        return place.gen(d["style"], rng, d.get("emplacements"), d.get("largeur"), d.get("profondeur")), None
    if typ == "pyramide":
        quel = pyramide.genre(d)
        d["reference"] = quel
        return pyramide.gen(quel, d["taille"], rng, d.get("complexe", True)), pyramide.GENRES[quel]
    if ref and ref["id"] in batisses.DEDIEES:  # bâtisse reconstruite pour elle-même
        d["type"], d["taille"] = ref["type"], "unique"
        return batisses.DEDIEES[ref["id"]](rng), ref
    if typ == "chateau":
        ref = ref if ref and ref["type"] == "chateau" else references.choisir("chateau", d["style"], rng)
        return ville.gen_chateau(d["style"], d["taille"], rng, ref), ref
    if typ == "cathedrale":
        if not (ref and ref["type"] == "cathedrale"):
            # variété : le style seul, ou une cathédrale validée de la même famille
            ref = None if d["style"] in ville.CULTE_PROPRE else rng.choice(
                [None] + [r for r in references.tout().values() if r["type"] == "cathedrale"
                          and r.get("base") == d["style"] and not r.get("seule")])
        return ville.gen_culte(d["style"], d["taille"], rng, ref), ref
    if typ == "mairie":
        d["taille"] = "petit"
        return _terrain(bourg.gen("mairie", d["style"], rng)), None
    if typ == "guilde" and d["taille"] in ("mini", "nain"):
        d["taille"] = "mini"
        return _terrain(bourg.gen("marchands" if d.get("reference") == "marchands" else "aventuriers", d["style"], rng)), None
    if typ == "guilde" and d.get("reference") == "marchands":
        return bourg.halle(d["style"], rng, d.get("cour", True)), None
    if typ == "guilde":
        return logis.guilde(d["style"], rng, d["taille"], d.get("cour", True)), None
    if typ == "maison" and d.get("reference") in maisons.MODELES and STYLES[d["style"]].get("maisons") != "plat":
        nom = maisons.MODELES[d["reference"]][2]
        return _terrain(maisons.gen(d["reference"], d["style"], rng)), {"id": d["reference"], "nom": nom}
    if typ == "maison":
        w, l, et = d.get("murs") or {"mini": (7, 7, 1), "petit": (7, 7, 1), "moyen": (9, 9, 2), "grand": (11, 11, 2),
                                     "immense": (13, 13, 3)}[d["taille"]]
        v = logis.maison(d["style"], w, l, et, rng)
        return _terrain(v), None
    if typ not in gen.TYPES:
        raise ValueError(f"type de bâtiment inconnu : {typ}")
    return gen.TYPES[typ](d["style"], taille=d["taille"], rng=rng), None


# --- tenir dans un terrain ------------------------------------------------------------------
def rogner(v, L, P):
    """Retire les bandes de terrain nu au bord, juste assez pour tenir dans L×P (None = sans limite)."""
    X, Y, Z = v.size
    xs = {x for (x, y, z), b in v.cells.items() if y and b.name != "air"}
    zs = {z for (x, y, z), b in v.cells.items() if y and b.name != "air"}
    x0, x1, z0, z1 = 0, X - 1, 0, Z - 1
    while L and x1 - x0 + 1 > L and (x0 < min(xs) or x1 > max(xs)):
        if x0 < min(xs) and (x0 <= X - 1 - x1 or x1 == max(xs)):
            x0 += 1
        else:
            x1 -= 1
    while P and z1 - z0 + 1 > P and (z0 < min(zs) or z1 > max(zs)):
        if z0 < min(zs):   # l'arrière d'abord, on garde le parvis
            z0 += 1
        else:
            z1 -= 1
    if (x0, x1, z0, z1) == (0, X - 1, 0, Z - 1):
        return v
    r = Volume((x1 - x0 + 1, Y, z1 - z0 + 1))
    dedans = lambda p: x0 <= p[0] <= x1 and z0 <= p[2] <= z1
    r.cells = {(x - x0, y, z - z0): b for (x, y, z), b in v.cells.items() if dedans((x, y, z))}
    r.entites = {(x - x0, y, z - z0): e for (x, y, z), e in v.entites.items() if dedans((x, y, z))}
    return r


def _variantes(d, L, P):
    """Versions du bâtiment, de la taille demandée à la plus petite."""
    typ, ref = d.get("type", "maison"), references.tout().get(d.get("reference") or "")
    if ref and ref["id"] in batisses.DEDIEES or typ == "cathedrale" and d["style"] == "nordique" and not ref:
        return [{}]
    tailles = TAILLES[TAILLES.index(d["taille"]):] if d["taille"] in TAILLES else TAILLES
    if typ == "maison" and d.get("reference") in maisons.MODELES:
        return [{}]
    if typ == "maison":
        m = {"immense": 13, "grand": 11, "moyen": 9}.get(d["taille"], 7)
        dims = [(w, l) for w in range(m, 6, -2) for l in range(m, 6, -2)]
        return [{"murs": (w, l, 1 if m == 7 else 3 if w * l > 143 else 2)} for w, l in sorted(dims, key=lambda q: -q[0] * q[1])]
    if typ == "guilde":
        petite = {"taille": "mini"}
        return [petite] if d["taille"] == "mini" else [{}, {"cour": False}, petite]
    if typ == "mairie":
        return [{"taille": "petit"}]
    if typ == "pyramide":
        seul = [True, False] if pyramide.genre(d) == "egyptienne" else [True]
        return [{"taille": ta, "complexe": c} for ta in tailles if ta != "nain" for c in seul]
    if typ == "chateau" and d["style"] != "japonais" and not (ref and ref.get("base") == "japonais"):
        # le plan le plus vaste qui tient ; une référence nommée garde le sien
        rs = [ref] if ref else [r for r in references.tout().values() if r["type"] == "chateau" and r.get("base") != "japonais" and not r.get("seule")]
        par = {}
        for r in sorted(rs, key=lambda r: r.get("base") != d["style"]):
            par.setdefault(r.get("parti") or chateau.parti(r), r["id"])
        if d["style"] in ("grec", "marocain"):
            par = {"forteresse": next(iter(par.values()))}
        out = [(chateau.dims(p, 3 - TAILLES.index(ta)), {"taille": ta, "reference": i}) for p, i in par.items() for ta in tailles]
        out.sort(key=lambda q: -q[0][0] * q[0][1])
        return [q for (x, z), q in out if (not L or x <= L + 12) and (not P or z <= P + 12)] or [out[-1][1]]
    return [{"taille": ta} for ta in tailles if ta != "nain" or typ == "chateau"]


def _au_mieux(d):
    """Le plus grand bâtiment qui tient dans largeur × profondeur (façade au sud)."""
    L, P = d.get("largeur"), d.get("profondeur")
    petits = []
    for q in _variantes(d, L, P):
        e = {**d, **q}
        v, ref = _batir(e, random.Random(d["graine"]))
        v = rogner(v, L, P)
        if (not L or v.size[0] <= L) and (not P or v.size[2] <= P):
            if d["nom"].endswith(d["taille"]):
                e["nom"] = d["nom"][:-len(d["taille"])] + e["taille"] if e["taille"] != "unique" else ref["id"]
            d.update({k: e[k] for k in ("type", "taille", "nom")})
            return v, ref
        petits.append(v)
    x, z = min((rogner(v, 1, 1).size[::2] for v in petits), key=lambda s: s[0] * s[1])
    tourne = " Tourné d'un quart de tour, il tiendrait." if (not L or z <= L) and (not P or x <= P) else ""
    raise ValueError(f"{d['type']} : rien ne tient dans {L or '∞'}×{P or '∞'}. Le plus petit fait {x} de large sur {z} de profondeur.{tourne}")
