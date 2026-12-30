"""Écrivain NBT minimal (Java Edition, big-endian), sans dépendance."""
import gzip
import struct


class Byte(int): tag = 1
class Short(int): tag = 2
class Int(int): tag = 3
class ByteArray(bytes): tag = 7
class IntArray(list): tag = 11


class Brut(bytes):
    """Liste déjà encodée (type des éléments, longueur, contenu) : pour les très longues listes."""
    tag = 9


class List(list):
    tag = 9

    def __init__(self, item_tag, items=()):
        super().__init__(items)
        self.item_tag = item_tag


def _tag(v):
    if isinstance(v, dict):
        return 10
    if isinstance(v, str):
        return 8
    if hasattr(v, "tag"):
        return v.tag
    raise TypeError(f"type NBT inconnu: {type(v)}")


def _str(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _payload(v, t):
    if t == 1: return struct.pack(">b", v)
    if t == 2: return struct.pack(">h", v)
    if t == 3: return struct.pack(">i", v)
    if t == 7: return struct.pack(">i", len(v)) + bytes(v)
    if t == 8: return _str(v)
    if t == 11: return struct.pack(">i", len(v)) + struct.pack(f">{len(v)}i", *v)
    if t == 9:
        if isinstance(v, Brut):
            return bytes(v)
        it = v.item_tag if v else 0
        return struct.pack(">bi", it, len(v)) + b"".join(_payload(x, it) for x in v)
    if t == 10:
        out = b"".join(struct.pack(">b", _tag(x)) + _str(k) + _payload(x, _tag(x)) for k, x in v.items())
        return out + b"\x00"
    raise TypeError(t)


def champ(nom, v):
    """Un champ nommé, encodé : type, nom, valeur."""
    return struct.pack(">b", _tag(v)) + _str(nom) + _payload(v, _tag(v))


def write(path, root, name=""):
    data = b"\x0a" + _str(name) + _payload(root, 10)
    with gzip.open(path, "wb", compresslevel=6) as f:
        f.write(data)
