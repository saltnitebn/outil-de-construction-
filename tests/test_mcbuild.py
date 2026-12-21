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
    for typ in gen.TYPES:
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
    assert v.size == v0.size and v.cells == v0.cells
    st = app.info_bloc("oak_stairs[facing=north]")
    assert st["boites"][1] == [0, 0.5, 0, 1, 1, 0.5] and not st["opaque"]
    assert app.info_bloc("stone")["opaque"] and app.info_bloc("water")["traversable"]
    monkeypatch.setattr(app, "SORTIE_DIR", str(tmp_path))
    r = app.exporter(dict(d, nom="essai atelier"))
    assert r["nom"] == "essai_atelier" and "essai_atelier.schem" in r["fichiers"]
    assert "essai_atelier_datapack.zip" in r["fichiers"]
