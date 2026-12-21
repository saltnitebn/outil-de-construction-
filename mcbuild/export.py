"""Exports : .schem (WorldEdit/FAWE), structure .nbt et datapack vanilla."""
import json
import os

from . import nbt
from .nbt import Byte, ByteArray, Int, IntArray, List, Short

DATA_VERSION = 3955  # 1.21.1
PACK_FORMAT = 48     # 1.21.1
NAMESPACE = "construction"


def _varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        out.append(b | (0x80 if v else 0))
        if not v:
            return out


def schem(vol, path):
    """Sponge Schematic v2. Les cases « garder » deviennent de l'air."""
    w, h, l = vol.size
    palette = {"minecraft:air": 0}
    data = bytearray()
    for y in range(h):
        for z in range(l):
            for x in range(w):
                b = vol.get(x, y, z)
                key = b.full() if b else "minecraft:air"
                data += _varint(palette.setdefault(key, len(palette)))
    root = {
        "Version": Int(2), "DataVersion": Int(DATA_VERSION),
        "Width": Short(w), "Height": Short(h), "Length": Short(l),
        "Offset": IntArray([0, 0, 0]),
        "Metadata": {"Name": vol.meta["nom"], "Author": "Claude"},
        "PaletteMax": Int(len(palette)),
        "Palette": {k: Int(v) for k, v in palette.items()},
        "BlockData": ByteArray(bytes(data)),
        "BlockEntities": List(10),
    }
    nbt.write(path, root, "Schematic")


def structure(vol, path):
    """Format structure vanilla (/place template, bloc structure, jigsaw)."""
    pal, idx, blocks = [], {}, []
    for (x, y, z), b in sorted(vol.cells.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
        if b not in idx:
            idx[b] = len(pal)
            e = {"Name": "minecraft:" + b.name}
            if b.props:
                e["Properties"] = dict(sorted(b.props.items()))
            pal.append(e)
        blocks.append({"pos": List(3, [Int(x), Int(y), Int(z)]), "state": Int(idx[b])})
    root = {
        "DataVersion": Int(DATA_VERSION),
        "size": List(3, [Int(s) for s in vol.size]),
        "palette": List(10, pal),
        "blocks": List(10, blocks),
        "entities": List(10),
    }
    nbt.write(path, root)


def datapack(vols, out_dir):
    """Datapack : structures + une fonction /function construction:<nom> par modèle."""
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "pack.mcmeta"), "w") as f:
        json.dump({"pack": {"pack_format": PACK_FORMAT,
                            "description": "Constructions générées par Claude"}}, f, indent=2)
    sdir = os.path.join(out_dir, "data", NAMESPACE, "structure")
    fdir = os.path.join(out_dir, "data", NAMESPACE, "function")
    os.makedirs(sdir, exist_ok=True)
    os.makedirs(fdir, exist_ok=True)
    for v in vols:
        n = v.meta["nom"]
        structure(v, os.path.join(sdir, f"{n}.nbt"))
        with open(os.path.join(fdir, f"{n}.mcfunction"), "w") as f:
            dy = "-1" if v.meta.get("sol") else ""  # y=0 = couche du sol
            f.write(f"place template {NAMESPACE}:{n} ~ ~{dy} ~\n")
