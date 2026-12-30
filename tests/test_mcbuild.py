"""Tests : python -m pytest  (nécessite nbtlib pour relire les fichiers)."""
import nbtlib
import pytest

from mcbuild import blocks as B
from mcbuild import export, plan


def test_parse_valide_et_defauts():
    b = B.parse("spruce_stairs[facing=north,half=top]")
    assert b.props["shape"] == "straight" and str(b) == "minecraft:spruce_stairs[half=top]"
    with pytest.raises(ValueError, match="spruce_planks"):
        B.parse("spruce_plank")
    with pytest.raises(ValueError, match="invalide"):
        B.parse("chest[facing=up]")


def test_rotation():
    b = B.parse("chest[facing=south]")
    assert B.rotate(b, 1).props["facing"] == "west"
    assert B.rotate(B.parse("spruce_log[axis=x]"), 1).props["axis"] == "z"
    v = plan.load("coffre_tonneaux").rotated(1)
    assert v.size == (1, 2, 3) and v.get(0, 0, 1).props["facing"] == "west"


def test_echoppe_contenu():
    v = plan.load("echoppe_marche").connect_all()
    assert [v.get(x, 1, 1).name for x in (2, 3, 4)] == ["barrel", "chest", "barrel"]
    assert v.get(0, 1, 1).props["north"] == "true"  # clôture reliée au poteau
    assert {v.get(x, 5, 0).name for x in range(7)} == {"red_wool", "white_wool"}


def test_exports(tmp_path):
    v = plan.load("echoppe_marche").connect_all()
    export.schem(v, tmp_path / "e.schem")
    s = nbtlib.load(tmp_path / "e.schem")
    assert (s["Width"], s["Height"], s["Length"]) == (7, 6, 5)
    assert "minecraft:chest[facing=south,type=single,waterlogged=false]" in s["Palette"]
    export.datapack([v], tmp_path / "dp")
    st = nbtlib.load(tmp_path / "dp/data/construction/structure/echoppe_marche.nbt")
    assert list(st["size"]) == [7, 6, 5] and len(st["blocks"]) == len(v.cells)


def test_demande_comprise():
    from mcbuild import demande
    d = demande.comprendre("Fais-moi une cathédrale du temps baroque")
    assert (d["type"], d["style"], d["taille"]) == ("cathedrale", "baroque", "grand")
    d = demande.comprendre("un village de 15 maisons, style viking")
    assert (d["type"], d["style"], d["n"]) == ("village", "nordique", 15)
    assert demande.comprendre("tour style=japonais taille=petit")["taille"] == "petit"


def test_tous_les_generateurs_rapides(tmp_path):
    import time
    from mcbuild import demande, gen
    from mcbuild.styles import STYLES
    for typ in gen.NOMS:
        for style in STYLES:
            t0 = time.perf_counter()
            v, _ = demande.generer(f"{typ} {style} petit n=3")
            assert sum(v.counts().values()) > 100
            assert time.perf_counter() - t0 < 3
    v, _ = demande.generer("cathedrale baroque")
    export.datapack([v.connect_all()], str(tmp_path))
    assert "~ ~-1 ~" in (tmp_path / "data/construction/function/cathedrale_baroque_grand.mcfunction").read_text()


def test_atelier_aller_retour(tmp_path, monkeypatch):
    """Volume -> JSON de l'atelier -> Volume : identique ; export et formes 3D."""
    from mcbuild import app
    d = app.generer("maison medieval petit")
    v = app.depuis_json(d)
    v0, _ = __import__("mcbuild.demande", fromlist=["x"]).generer("maison medieval petit")
    assert v.size == v0.size and v.cells == v0.connect_all().cells
    st = app.info_bloc("oak_stairs[facing=north]")
    assert st["boites"][1] == [0, 0.5, 0, 1, 1, 0.5] and not st["opaque"]
    assert app.info_bloc("stone")["opaque"] and app.info_bloc("water")["traversable"]
    monkeypatch.setattr(app, "SORTIE_DIR", str(tmp_path))
    r = app.exporter(dict(d, nom="essai atelier"))
    assert r["nom"] == "essai_atelier" and "essai_atelier.schem" in r["fichiers"]
    assert "essai_atelier_datapack.zip" in r["fichiers"]


def test_textures_du_jeu(tmp_path):
    """Lecture d'un .jar (factice) : blockstate -> modèle hérité -> faces texturées dans l'atlas."""
    import io
    import json
    import zipfile
    from PIL import Image
    from mcbuild import textures
    jar = tmp_path / ".minecraft/versions/1.21.1/1.21.1.jar"
    jar.parent.mkdir(parents=True)
    png = io.BytesIO(); Image.new("RGBA", (16, 32), (120, 120, 120, 255)).save(png, "PNG")
    ns = "assets/minecraft/"
    with zipfile.ZipFile(jar, "w") as z:
        z.writestr(ns + "blockstates/stone.json", json.dumps({"variants": {"": {"model": "minecraft:block/stone"}}}))
        z.writestr(ns + "blockstates/oak_log.json", json.dumps({"variants": {
            "axis=y": {"model": "block/stone"}, "axis=x": {"model": "block/stone", "x": 90, "y": 90}}}))
        z.writestr(ns + "models/block/stone.json", json.dumps({"parent": "block/cube_all", "textures": {"all": "block/stone"}}))
        z.writestr(ns + "models/block/cube_all.json", json.dumps({"parent": "block/cube", "textures": {
            k: "#all" for k in ("up", "down", "north", "south", "east", "west")}}))
        z.writestr(ns + "models/block/cube.json", json.dumps({"elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": {
            d: {"texture": "#" + d, "cullface": d} for d in ("up", "down", "north", "south", "east", "west")}}]}))
        z.writestr(ns + "textures/block/stone.png", png.getvalue())
    assert textures.trouver_jar([str(tmp_path / ".minecraft")]) == str(jar)
    r = textures.Ressources([str(jar)])
    m = r.bloc("stone", {})
    assert m[0]["el"][0]["faces"]["up"][0] == r.tuiles["stone"] == 1 and textures.plein(m)
    assert r.bloc("oak_log", {"axis": "x"})[0]["x"] == 90
    assert Image.open(io.BytesIO(r.atlas_png)).size == (64 * 16, 16)


def test_references():
    from mcbuild import references
    tout = references.charger()
    ids = [b["id"] for b in tout]
    assert len(ids) == len(set(ids))
    assert all(b["statut"] in ("valide", "refuse", "a_juger") for b in tout)
    assert len(references.valides()) == 41


def test_demande_ville_complete():
    """La phrase pilote tout : échelle, nombre de maisons, monuments, remparts, références validées."""
    from mcbuild import demande, references
    p = demande.comprendre("ville de 50 maisons avec une cathédrale et un château et des remparts en forme de cercle")
    assert (p["echelle"], p["maisons"], p["cathedrale"], p["chateau"], p["remparts"]) == ("ville", 50, 1, 1, "cercle")
    v, d = demande.generer(p)
    assert d["details"]["maisons"] >= 47 and sorted(m for m, _ in d["details"]["monuments"]) == ["cathedrale", "chateau"]
    p = demande.comprendre("château comme Neuschwanstein")
    assert (p["echelle"], p["type"], p["reference"]) == ("batiment", "chateau", "neuschwanstein")
    v, d = demande.generer(p)
    assert d["inspire"] == "Château de Neuschwanstein" and sum(v.counts().values()) > 3000
    valides = {b["id"] for b in references.valides()}
    assert set(references.tout()) <= valides  # uniquement des bâtisses validées


@pytest.mark.parametrize("phrase, ident, lieux", [
    ("palais de Westminster", "westminster", [(73, 1, 23), (53, 1, 23), (97, 1, 23), (106, 1, 8), (133, 46, 10), (11, 47, 10)]),
    ("cathédrale de Cologne", "cologne", [(30, 1, 23), (50, 1, 49), (14, 47, 87), (46, 47, 88)]),
    ("une église en bois", "borgund", [(17, 2, 30), (17, 2, 14), (10, 2, 30)]),
    ("Kiyomizu-dera", "kiyomizu", [(42, 17, 47), (42, 17, 18), (11, 16, 19), (69, 2, 51)]),
])
def test_batisses_dediees(phrase, ident, lieux):
    """La phrase donne LA bâtisse, et on peut aller à pied de l'entrée jusqu'à chaque lieu important."""
    from mcbuild import demande, marche
    v, d = demande.generer(phrase)
    assert d["reference"] == ident and d["taille"] == "unique"
    vus = marche.accessible(v)
    assert [p for p in lieux if p not in vus] == []


def test_nom_seul_donne_une_ville():
    from mcbuild import demande
    assert demande.comprendre("Carcassonne")["echelle"] == "ville"


def _lits_et_trones(v):
    """(inaccessibles, total) des lits et trônes, en marchant depuis l'extérieur."""
    from mcbuild import marche
    v.connect_all()
    vus = marche.accessible(v)
    cibles = [p for p, b in v.cells.items() if (b.name.endswith("_bed") and b.props["part"] == "foot") or b.name == "crimson_stairs"]
    autour = [(a, c, b) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
    return [p for p in cibles if not any((p[0] + a, p[1] + c, p[2] + b) in vus for a, c, b in autour)], len(cibles)


CHATEAUX = ["himeji", "matsumoto", "segovia", "chambord", "neuschwanstein", "eltz", "bran", "pena", "hohenzollern", "chenonceau", "peles"]


@pytest.mark.parametrize("ident", CHATEAUX)
def test_chateaux_accessibles_avec_salle_du_trone(ident):
    from mcbuild import demande
    v, _ = demande.generer({"type": "chateau", "reference": ident, "taille": "grand", "nom": ident,
                            "style": "japonais" if ident in ("himeji", "matsumoto") else "medieval"})
    assert any(b.name == "crimson_stairs" for b in v.cells.values())
    perdus, n = _lits_et_trones(v)
    assert perdus == [] and n > 4


@pytest.mark.parametrize("phrase, trace, bloc", [
    ("ville de 25 maisons avec un château, une cathédrale, une guilde et des remparts carrés", "carre", "stone_bricks"),
    ("ville de 25 maisons avec un château, une guilde et des remparts", "naturel", "stone_bricks"),
    ("ville de 20 maisons en Grèce avec un temple et des remparts", "naturel", "white_concrete"),
    ("ville de 20 maisons au Maroc avec une mosquée", "naturel", "terracotta"),
    ("village japonais de 12 maisons avec un temple", "naturel", "red_concrete"),
    ("village viking de 12 maisons avec 2 tours", "naturel", "spruce_planks"),
])
def test_villes_tracees_et_accessibles(phrase, trace, bloc):
    """Tracé selon les remparts, matériaux selon le pays, chaque lit et chaque trône atteignable à pied."""
    from mcbuild import demande
    v, d = demande.generer(phrase)
    assert d["details"]["trace"] == trace and d["details"]["maisons"] >= .95 * d["maisons"]
    assert any(bloc in b.name for b in v.cells.values())
    assert _lits_et_trones(v)[0] == []


def test_genre_de_chaque_monument():
    from mcbuild import demande
    p = {"echelle": "ville", "style": "medieval", "maisons": 8, "cathedrale": 1, "chateau": 1, "guilde": 1, "tour": 0, "nom": "x",
         "remparts": "aucun", "ref_cathedrale": "borgund", "ref_chateau": "japonais", "style_guilde": "nordique"}
    v, d = demande.generer(p)
    assert sorted(m for m, _ in d["details"]["monuments"]) == ["cathedrale", "chateau", "guilde"]
    assert ("cathedrale", "Église en bois debout de Borgund") in d["details"]["monuments"]
    assert demande.comprendre("ville sans remparts")["remparts"] == "aucun"
