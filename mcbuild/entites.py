"""Texte des panneaux et contenu des coffres (« block entities »).

Volume.entites : (x, y, z) -> {"lignes": [...]} pour un panneau, {"objets": [[case, id, nombre], ...]} pour un coffre.
Formats de Minecraft 1.21.1 : messages en JSON, objets {Slot, id, count}.
"""
import json
import random
import re
import textwrap

from .nbt import Byte, Int, List

_OBJET = re.compile(r"^(?:[a-z0-9_.-]+:)?[a-z0-9_./-]+$")


def genre(nom):
    """« panneau », « coffre » ou None ; vaut aussi pour les conteneurs vanilla cités ici seulement."""
    if ":" in nom:
        return None
    if nom.endswith("_sign"):
        return "panneau"
    if nom in ("chest", "trapped_chest", "barrel") or nom.endswith("shulker_box"):
        return "coffre"
    return None


def type_nbt(nom):
    if nom.endswith("_hanging_sign"):
        return "minecraft:hanging_sign"
    if nom.endswith("_sign"):
        return "minecraft:sign"
    return "minecraft:shulker_box" if nom.endswith("shulker_box") else "minecraft:" + nom


def panneau(*lignes):
    """1 à 4 lignes ; une ligne seule trop longue est coupée aux espaces (15 lettres tiennent à coup sûr)."""
    lignes = [str(x).strip() for x in lignes]
    if len(lignes) == 1:
        lignes = textwrap.wrap(lignes[0], 15) or [""]
    if len(lignes) > 4:
        raise ValueError(f"panneau : 4 lignes au plus ({' / '.join(lignes)})")
    return {"lignes": lignes}


def coffre(*objets):
    """coffre(("bread", 12), ("apple", 5)) : rangés dans l'ordre, 27 cases."""
    out = []
    for ob, n in objets:
        n = int(n)
        if not _OBJET.match(ob):
            raise ValueError(f"coffre : objet invalide {ob!r}")
        if not 1 <= n <= 64:
            raise ValueError(f"coffre : {ob} x{n} impossible (1 à 64 par case)")
        out.append([len(out), ob if ":" in ob else "minecraft:" + ob, n])
    if len(out) > 27:
        raise ValueError("coffre : 27 cases au plus")
    return {"objets": out}


def valides(vol):
    """Entités dont le bloc est toujours là (on a pu casser le coffre dans l'atelier), triées."""
    for p, e in sorted(vol.entites.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
        b = vol.cells.get(p)
        g = genre(b.name) if b is not None else None
        if g == ("panneau" if "lignes" in e else "coffre"):
            yield p, b, e


def nbt(e):
    """Données du jeu, sans id ni position."""
    if "lignes" in e:
        face = lambda lg: {"messages": List(8, [json.dumps(x, ensure_ascii=False) for x in (lg + [""] * 4)[:4]]),
                           "color": "black", "has_glowing_text": Byte(0)}
        return {"front_text": face(e["lignes"]), "back_text": face([]), "is_waxed": Byte(0)}
    return {"Items": List(10, [{"Slot": Byte(s), "id": i, "count": Int(n)} for s, i, n in e["objets"]])}


# --- contenu d'office des constructions générées ----------------------------------------------
CONTENEURS = ("chest", "trapped_chest", "barrel")
RESERVES = {
    "maison": [("bread", 3, 8), ("apple", 2, 6), ("candle", 2, 6), ("white_wool", 1, 4), ("leather_boots", 1, 1), ("book", 1, 2),
               ("iron_nugget", 3, 12), ("string", 2, 6), ("clay_ball", 2, 8)],
    "guilde": [("iron_sword", 1, 1), ("shield", 1, 1), ("arrow", 8, 32), ("torch", 8, 24), ("map", 1, 1), ("bread", 4, 10),
               ("leather_chestplate", 1, 1), ("lead", 1, 2), ("glass_bottle", 1, 4)],
    "chateau": [("gold_ingot", 2, 8), ("book", 1, 3), ("golden_apple", 1, 1), ("iron_ingot", 3, 9), ("emerald", 1, 5),
                ("candle", 2, 8), ("paper", 3, 12), ("clock", 1, 1)],
    "culte": [("candle", 4, 16), ("book", 1, 4), ("white_wool", 1, 4), ("gold_nugget", 2, 12), ("paper", 2, 8)],
    "pyramide": [("gold_ingot", 2, 9), ("gold_nugget", 5, 20), ("emerald", 1, 4), ("lapis_lazuli", 3, 12), ("bone", 1, 5),
                 ("paper", 2, 6), ("golden_apple", 1, 1), ("rotten_flesh", 1, 4)],
    "mairie": [("paper", 6, 24), ("book", 1, 4), ("ink_sac", 2, 8), ("feather", 2, 8), ("map", 1, 1), ("gold_nugget", 4, 20), ("clock", 1, 1)],
    "marchands": [("emerald", 3, 16), ("gold_nugget", 6, 30), ("paper", 3, 12), ("white_wool", 4, 16), ("leather", 3, 12), ("iron_ingot", 3, 12),
                  ("sugar", 4, 16), ("lapis_lazuli", 3, 12), ("map", 1, 1)],
    "tonneau": [("wheat", 6, 32), ("potato", 4, 24), ("carrot", 4, 24), ("salmon", 2, 8), ("sweet_berries", 4, 16), ("beetroot", 4, 16),
                ("coal", 4, 16)],
}


def garnir(vol, typ, graine=0):
    """Remplit les coffres et tonneaux restés vides, selon le bâtiment."""
    r = random.Random(graine)
    table = {"cathedrale": "culte", "tour": "guilde"}.get(typ, typ)
    for p, b in sorted(((p, b) for p, b in vol.cells.items() if b.name in CONTENEURS and p not in vol.entites), key=lambda kv: kv[0]):
        choix = RESERVES["tonneau" if b.name == "barrel" else table if table in RESERVES else "maison"]
        obs = r.sample(choix, r.randint(1, 3) if b.name == "barrel" else r.randint(2, 5))
        e = coffre(*[(o, r.randint(a, z)) for o, a, z in obs])
        for c, k in zip(e["objets"], sorted(r.sample(range(27), len(obs)))):
            c[0] = k
        vol.entites[p] = e
