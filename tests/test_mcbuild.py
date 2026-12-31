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


@pytest.mark.parametrize("phrase", ["chateau medieval petit", "chateau medieval grand", "chateau medieval immense",
                                    "chateau comme Neuschwanstein"])
def test_entree_des_chateaux(phrase):
    """De l'extérieur jusqu'à la cour, au trône et au sommet de la plus haute tour, à pied."""
    from mcbuild import demande, marche
    v, _ = demande.generer(phrase)
    v.connect_all()
    X, Y, Z = v.size
    vus = marche.accessible(v)
    assert any(z > Z - 4 for _, _, z in vus)                      # parti de dehors, au sud
    assert any(abs(x - X // 2) < 9 and abs(z - Z // 2) < 9 for x, _, z in vus)
    assert _lits_et_trones(v)[0] == [] and max(y for _, y, _ in vus) > 35


@pytest.mark.parametrize("style", ["medieval", "marocain", "japonais"])
def test_place_de_marche(style):
    from mcbuild import demande, marche, place
    v, d = demande.generer(f"place du marché {style} avec 8 échoppes largeur=40 profondeur=30")
    e = d["details"]["emplacements"]
    assert v.size[::2] == (40, 30) and len(e) == 8
    assert all(sorted((q["largeur"], q["profondeur"])) == [4, 5] for q in e)
    ps = [place.Emplacement(q["x"], q["z"], q["face"]) for q in e]
    assert all(place.ecart(a.comptoir, b.comptoir) >= 7 for a in ps for b in ps if a is not b)
    for p in ps:   # vides, sur un sol
        x0, z0, x1, z1 = p.boite
        assert all(v.get(x, y, z).name == ("air" if y else v.get(x0, 0, z0).name)
                   for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) for y in range(6))
    vus = marche.accessible(v.connect_all())
    assert all((q["comptoir"][0], 1, q["comptoir"][1]) in vus for q in e)
    noms = " ".join(v.counts())
    assert all(m in noms for m in ("water", "_stairs", "_leaves", "lantern"))
    with pytest.raises(ValueError, match="ne tiennent pas"):
        demande.generer("place de marché avec 30 échoppes largeur=40 profondeur=30")


@pytest.mark.parametrize("phrase, L, P", [
    ("maison medieval", 12, 14), ("maison grec", 16, 10), ("guilde", 35, 26), ("tour", 8, 8), ("cathedrale gothique", 24, 40),
    ("chateau medieval", 50, 60), ("chateau medieval", 34, 40), ("chateau japonais", 30, 30), ("temple japonais", 30, 40), ("mosquee marocain", 40, 45)])
def test_tient_dans_le_terrain(phrase, L, P):
    from mcbuild import demande, marche
    v, d = demande.generer(f"{phrase} largeur={L} profondeur={P}")
    assert v.size[0] <= L and v.size[2] <= P and d["taille"] in d["nom"]
    assert _lits_et_trones(v)[0] == [] and len(marche.accessible(v)) > 20
    with pytest.raises(ValueError, match="Le plus petit fait"):
        demande.generer(f"{phrase} largeur=7 profondeur=7" if phrase != "tour" else "tour largeur=6")


@pytest.mark.parametrize("phrase", ["un pont", "échoppe de marché", "style gothique", "maison largueur=8", "type=pont", "maison taille=geante", "tour largeur=abc"])
def test_phrase_pas_comprise(phrase, capsys):
    from mcbuild import demande
    from mcbuild.__main__ import main
    with pytest.raises(ValueError):
        demande.comprendre(phrase)
    assert main(["vite", phrase]) == 2 and "Erreur" in capsys.readouterr().err
    assert demande.comprendre("place du marché")["type"] == "place"


def _lire_schem(chemin):
    nbtlib = pytest.importorskip("nbtlib")
    f = nbtlib.load(chemin)
    return f["Schematic"] if "Schematic" in f else f


def test_blocs_de_mods(tmp_path):
    from mcbuild import app, render
    (tmp_path / "b.json").write_text('{"essai:etal/rouge": {"proprietes": {"facing": ["north", "south", "east", "west"], "lit": ["false", "true"]}, '
                                     '"couleur": "#ff0000", "boite": [0, 0, 0, 1, 1, 0.5]}, "essai:nu": null}')
    (tmp_path / "p.yaml").write_text("""nom: essai
blocs: b.json
taille: [3, 1, 1]
palette: {T: "colonie:trade_counter[facing=north]", E: "essai:etal/rouge[facing=east,lit=true]", N: "essai:nu"}
etapes: [set T 0 0 0, set E 1 0 0, set N 2 0 0]
""")
    v = plan.load(str(tmp_path / "p.yaml"))
    r = v.rotated(1).connect_all(); r.meta = v.meta
    export.schem(r, str(tmp_path / "e.schem"))
    s = _lire_schem(str(tmp_path / "e.schem"))
    assert set(s["Palette"]) == {"minecraft:air", "colonie:trade_counter[facing=east]", "essai:etal/rouge[facing=south,lit=true]", "essai:nu"}
    assert sorted(s["Metadata"]["RequiredMods"]) == ["colonie", "essai"]
    render.render(v, str(tmp_path / "e.png"))
    assert render.color("essai:etal/rouge") == (255, 0, 0) and render.shape(v.get(1, 0, 0)) == (.5, 0, 0, 1, 1, 1)
    assert app.depuis_json(app.vers_json(v)).cells == v.cells
    with pytest.raises(ValueError, match="bloc de mod inconnu"):
        B.parse("autre:truc")


def test_panneaux_et_coffres(tmp_path):
    import json
    from mcbuild import app, demande
    (tmp_path / "p.yaml").write_text("""nom: essai
taille: [3, 2, 2]
palette: {S: "oak_wall_sign[facing=south]", C: chest, P: oak_planks}
etapes: [set P 0 0 0, set S 0 0 1, set C 2 1 0, "panneau 0 0 1 L'écu d'or | \\"Pain\\"", coffre 2 1 0 bread 12 iron_sword 1]
""")
    v = plan.load(str(tmp_path / "p.yaml"))
    r = app.depuis_json(app.vers_json(v)).rotated(1); r.meta = v.meta   # aller-retour par l'atelier, puis rotation
    export.schem(r, str(tmp_path / "e.schem"))
    be = {str(b["Id"]): b for b in _lire_schem(str(tmp_path / "e.schem"))["BlockEntities"]}
    assert [int(i) for i in be["minecraft:sign"]["Pos"]] == [0, 0, 0] and [int(i) for i in be["minecraft:chest"]["Pos"]] == [1, 1, 2]
    assert [json.loads(m) for m in be["minecraft:sign"]["front_text"]["messages"]] == ["L'écu d'or", '"Pain"', "", ""]
    assert [(int(i["Slot"]), str(i["id"]), int(i["count"])) for i in be["minecraft:chest"]["Items"]] == [(0, "minecraft:bread", 12), (1, "minecraft:iron_sword", 1)]
    del r.cells[1, 1, 2]                       # coffre cassé : son contenu ne sort plus
    export.schem(r, str(tmp_path / "e.schem"))
    assert len(_lire_schem(str(tmp_path / "e.schem"))["BlockEntities"]) == 1
    for phrase, mini in (("guilde", 6 + 5), ("bourg de 8 maisons avec une guilde", 12)):
        v, _ = demande.generer(phrase)
        export.schem(v, str(tmp_path / "g.schem"))
        s = _lire_schem(str(tmp_path / "g.schem"))
        conteneurs = [p for p, b in v.cells.items() if b.name in ("chest", "barrel") or b.name.endswith("_sign")]
        assert len(s["BlockEntities"]) == len(conteneurs) >= mini
        assert {tuple(int(i) for i in b["Pos"]) for b in s["BlockEntities"]} == set(conteneurs)
        assert any("Rang" in str(b.get("front_text")) for b in s["BlockEntities"])


def test_structure_du_datapack(tmp_path):
    """Le .nbt vanilla relu rend chaque bloc à sa place, avec le contenu des coffres."""
    from mcbuild import demande
    v, _ = demande.generer("maison medieval moyen")
    export.structure(v, str(tmp_path / "m.nbt"))
    f = nbtlib.load(str(tmp_path / "m.nbt"))
    pal = [str(p["Name"]) for p in f["palette"]]
    assert {tuple(map(int, b["pos"])): pal[int(b["state"])] for b in f["blocks"]} == {p: b.id for p, b in v.cells.items()}
    pleins = [b for b in f["blocks"] if "nbt" in b]
    assert pleins and all(str(b["nbt"]["id"]) in ("minecraft:chest", "minecraft:barrel") and len(b["nbt"]["Items"]) for b in pleins)


@pytest.mark.parametrize("taille", ["mini", "petit", "moyen", "grand", "immense"])
@pytest.mark.parametrize("quel", ["egyptienne", "maya"])
def test_pyramides_visitables(quel, taille):
    """De l'extérieur, on atteint à pied chaque salle (un coffre rempli dans chacune), et le temple au sommet chez les Mayas."""
    from mcbuild import demande, marche
    v, d = demande.generer(f"pyramide {quel} taille={taille}")
    assert d["type"] == "pyramide" and d["reference"] == quel and quel in d["nom"]
    vus = marche.accessible(v)
    coffres = [p for p, b in v.cells.items() if b.name == "chest"]
    assert len(coffres) >= (4 if quel == "egyptienne" else 2) and all(v.entites[p]["objets"] for p in coffres)
    assert [p for p in coffres if not any((p[0] + a, p[1], p[2] + b) in vus for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))] == []
    for a in ((1, 0), (-1, 0), (0, 1), (0, -1)) if quel == "maya" else ():   # les quatre escaliers mènent en haut
        c, h = v.size[0] // 2, max(p[1] for p in coffres)
        T = next(k for k in range(1, c) if v.cells[c + a[0] * k, h - 1, c + a[1] * k].name == "stone_brick_stairs")
        assert (c + a[0] * T, h, c + a[1] * T) in vus


@pytest.mark.parametrize("phrase, quel", [("une pyramide", "egyptienne"), ("Khéops", "egyptienne"), ("temple maya", "maya"),
                                          ("El Castillo", "maya"), ("grande pyramide de Chichén Itzá", "maya")])
def test_phrases_pyramide(phrase, quel):
    from mcbuild import demande
    d = demande.comprendre(phrase)
    assert (d["type"], d["reference"]) == ("pyramide", quel)
    with pytest.raises(ValueError, match="aztèques"):
        demande.comprendre("pyramide aztèque")


def test_pyramide_en_ville_et_terrain():
    from mcbuild import demande
    v, d = demande.generer("ville de 15 maisons en Egypte avec une pyramide")
    assert [m[0] for m in d["details"]["monuments"]] == ["pyramide"] and any(b.name == "gold_block" for b in v.cells.values())
    v, _ = demande.generer("pyramide largeur=50 profondeur=50")
    assert v.size[0] <= 50 and v.size[2] <= 50
    with pytest.raises(ValueError, match="Le plus petit fait"):
        demande.generer("pyramide largeur=20 profondeur=20")


@pytest.mark.parametrize("style", ["medieval", "japonais", "grec", "marocain"])
@pytest.mark.parametrize("phrase, L, n", [("mairie", 13, 0), ("très petite guilde", 15, 2), ("très petite guilde des marchands", 15, 0)])
def test_mairie_et_petites_guildes(phrase, L, n, style):
    from mcbuild import demande, marche
    v, d = demande.generer(f"{phrase} style={style}")
    assert v.size[0] <= L and v.size[2] <= L and d["details"]["lits"] == n
    vus = marche.accessible(v)
    coffres = [p for p, b in v.cells.items() if b.name == "chest"]
    assert len(coffres) >= 2 and max(p[1] for p in coffres) == 6      # il y en a à l'étage
    assert all(any((p[0] + a, p[1], p[2] + b) in vus for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) for p in coffres)
    assert any("lignes" in e and any(m in " ".join(e["lignes"]).lower() for m in ("mairie", "aventuriers", "marchands")) for e in v.entites.values())


def _verifie_services(v, d, attendus):
    from mcbuild import marche
    info = d["details"]
    lits = sum(b.name.endswith("_bed") and b.props["part"] == "foot" for b in v.cells.values())
    assert info["lits"] == lits
    assert sorted(s["type"] for s in info["services"]) == sorted(attendus)
    v.connect_all()
    vus = marche.accessible(v)
    assert all((s["seuil"][0], 1, s["seuil"][1]) in vus and s["distance"] < 50 for s in info["services"])


TROIS = ["mairie", "aventuriers", "marchands"]


@pytest.mark.parametrize("phrase, attendus", [
    ("bourg de 12 maisons", TROIS), ("bourg viking sans guilde", ["mairie"]), ("bourg sans mairie style=gothique", ["aventuriers", "marchands"]),
    ("ville de 25 maisons en Grèce avec un temple et des remparts carrés", TROIS), ("village de 20 maisons", [])])
def test_services_pres_de_la_place(phrase, attendus):
    """Bourgs et villes : mairie et deux petites guildes près de la place, seuil atteignable. Jamais dans un village."""
    from mcbuild import demande
    v, d = demande.generer(phrase)
    _verifie_services(v, d, attendus)


@pytest.mark.parametrize("phrase", ["village avec une mairie", "village de 15 maisons avec une guilde", "village avec une très petite guilde des marchands"])
def test_ni_guilde_ni_mairie_au_village(phrase):
    from mcbuild import demande
    with pytest.raises(ValueError, match="bourg"):
        demande.generer(phrase)


def test_echelle_bourg():
    from mcbuild import demande
    p = demande.comprendre("un bourg médiéval avec une église")
    assert (p["echelle"], p["maisons"], p["cathedrale"]) == ("bourg", 25, 1)
    assert demande.comprendre("capitale")["maisons"] == 80 and demande.comprendre("ville")["maisons"] == 40


@pytest.mark.parametrize("phrase", ["ville de 40 maisons graine=3", "ville de 40 maisons style=marocain", "village de 12 maisons", "bourg avec des remparts carrés"])
def test_ville_vivante(phrase):
    """Le compte de maisons y est, elles sont variées, chacune est atteignable ; jardins, puits et bosquets autour."""
    from mcbuild import demande
    v, d = demande.generer(phrase)
    i = d["details"]
    assert i["maisons"] >= .95 * d["maisons"]
    assert i["jardins"] >= 3 and i["puits"] >= 1 and i["bosquets"] >= 5
    if d["style"] == "medieval":
        assert len(i["modeles"]) >= 4
    perdus, n = _lits_et_trones(v)
    assert perdus == [] and n >= d["maisons"]


def test_sans_et_versions(capsys):
    from mcbuild import demande
    from mcbuild.__main__ import main
    p = demande.comprendre("ville de 20 maisons avec une cathédrale, sans château ni guilde")
    assert (p["cathedrale"], p["chateau"], p["guilde"], p["sans"]) == (1, 0, 0, ["aventuriers", "marchands"])
    assert demande.comprendre("hôtel de ville")["type"] == "mairie"
    assert demande.comprendre("guilde taille=tres_petite version=marchands")["reference"] == "marchands"
    assert demande.comprendre("grande guilde")["taille"] == "grand"
    v, d = demande.generer("grande guilde des marchands")
    assert d["reference"] == "marchands" and v.size[0] == 37 and _lits_et_trones(v)[0] == []
    assert main(["vite", "maison medieval", "--sortie", "build/test_lits"]) == 0
    assert "lits : 2 (soit 2 habitants)" in capsys.readouterr().out
