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
