"""Aperçu isométrique PNG (approximatif) pour vérifier un plan sans lancer le jeu."""
import hashlib

from PIL import Image, ImageDraw

from . import blocks

COLORS = [  # (fragment du nom, couleur) — le premier qui correspond gagne
    ("cherry_leaves", (229, 173, 194)), ("leaves", (58, 98, 40)), ("granite", (154, 107, 89)), ("poppy", (200, 40, 30)),
    ("allium", (180, 130, 220)), ("azure_bluet", (225, 230, 225)), ("oxeye", (235, 235, 220)), ("crimson", (122, 40, 62)),
    ("dandelion", (250, 215, 60)), ("cornflower", (90, 120, 220)), ("azalea", (110, 135, 50)), ("fern", (90, 140, 60)), ("short_grass", (90, 150, 55)), ("dead_bush", (125, 95, 50)),
    ("tulip", (210, 60, 50)), ("glazed", (45, 140, 140)), ("decorated_pot", (140, 80, 65)), ("sign", (162, 130, 78)), ("smithing", (60, 60, 70)), ("enchanting", (120, 30, 40)), ("coal", (30, 30, 30)),
    ("warped", (42, 110, 106)), ("light_blue_", (90, 160, 205)), ("light_gray_", (150, 150, 145)), ("polished_tuff", (98, 104, 100)),
    ("tuff", (104, 107, 98)), ("moss_block", (89, 110, 45)), ("moss_carpet", (89, 110, 45)), ("iron", (150, 152, 152)),
    ("mangrove", (118, 54, 49)), ("packed_mud", (142, 107, 80)),
    ("smooth_stone", (158, 158, 158)), ("dark_prismarine", (52, 92, 76)), ("prismarine", (99, 172, 158)),
    ("spruce_log", (59, 38, 17)), ("blackstone", (48, 43, 50)), ("lime_", (112, 185, 26)), ("pink_", (237, 141, 172)),
    ("cobweb", (228, 233, 234)), ("magenta_", (189, 68, 179)), ("cauldron", (74, 73, 74)), ("snow", (249, 254, 254)),
    ("acacia", (168, 90, 50)), ("jungle", (160, 115, 80)), ("target", (226, 170, 158)), ("smoker", (90, 85, 78)),
    ("grindstone", (140, 140, 140)), ("anvil", (70, 70, 70)), ("loom", (140, 118, 90)), ("item_frame", (170, 130, 80)),
    ("oxidized", (82, 162, 132)), ("weathered", (100, 150, 110)), ("copper", (192, 107, 79)),
    ("calcite", (223, 224, 220)), ("quartz", (236, 230, 223)), ("gold", (246, 208, 61)),
    ("deepslate", (72, 72, 78)), ("andesite", (132, 134, 133)), ("diorite", (188, 188, 189)),
    ("white_concrete", (207, 213, 214)), ("bamboo", (196, 176, 82)), ("cherry", (226, 178, 172)),
    ("sandstone", (216, 203, 155)), ("gravel", (131, 127, 126)), ("sand", (219, 207, 163)),
    ("water", (63, 118, 228)), ("farmland", (82, 55, 35)), ("wheat", (200, 170, 60)),
    ("carrots", (80, 140, 40)), ("potatoes", (90, 150, 50)), ("bell", (250, 210, 70)),
    ("chain", (60, 65, 80)), ("lectern", (170, 130, 80)), ("bookshelf", (117, 94, 60)),
    ("bed", (160, 40, 40)), ("banner", (176, 46, 38)), ("ladder", (150, 115, 65)),
    ("lightning_rod", (192, 107, 79)), ("campfire", (230, 120, 40)), ("furnace", (110, 110, 110)),
    ("crafting", (140, 100, 60)), ("cartography", (120, 90, 60)), ("brewing", (90, 80, 70)),
    ("soul", (110, 220, 230)), ("purple_", (122, 42, 173)), ("cyan_", (21, 137, 145)),
    ("coarse_dirt", (119, 85, 59)), ("mud", (140, 106, 80)),
    ("red_", (176, 46, 38)), ("white_", (233, 236, 236)), ("yellow_", (248, 197, 39)),
    ("blue_", (53, 57, 157)), ("green_", (84, 109, 27)), ("black_", (29, 29, 33)),
    ("brown_", (114, 71, 40)), ("orange_", (240, 118, 19)), ("gray_", (62, 68, 71)),
    ("stripped_spruce", (115, 89, 52)), ("spruce", (115, 85, 49)),
    ("stripped_oak", (177, 144, 86)), ("dark_oak", (66, 43, 20)), ("oak", (162, 130, 78)),
    ("birch", (192, 175, 121)), ("barrel", (125, 92, 52)), ("chest", (164, 116, 46)),
    ("hay", (166, 136, 38)), ("melon", (111, 145, 30)), ("pumpkin", (198, 118, 24)),
    ("lantern", (255, 200, 90)), ("torch", (255, 200, 90)), ("candle", (230, 220, 190)),
    ("flower_pot", (124, 68, 52)), ("potted", (124, 68, 52)), ("cobble", (122, 122, 122)),
    ("mossy", (100, 118, 80)), ("stone_brick", (122, 121, 122)), ("stone", (125, 125, 125)),
    ("dirt", (134, 96, 67)), ("path", (148, 122, 65)), ("grass", (95, 159, 53)),
    ("glass", (200, 230, 240)), ("brick", (150, 97, 83)), ("terracotta", (152, 94, 67)),
    ("leaves", (60, 110, 40)), ("composter", (110, 80, 40)), ("bricks", (150, 97, 83)),
]


def color(name):
    if name in blocks.MODS:
        c = blocks.MODS[name]["couleur"]
        h = hashlib.md5(name.encode()).digest()
        return c or (90 + h[0] % 90, 80 + h[1] % 80, 70 + h[2] % 70)
    for frag, c in COLORS:
        if frag in name:
            return c
    return (200, 0, 200)  # magenta = couleur manquante


def shape(b):
    """Boîte (x0,y0,z0,x1,y1,z1) dans le cube unité."""
    n, p = b.name, b.props
    if n in blocks.MODS:
        return blocks.tourner_boite(blocks.MODS[n]["boite"], p.get("facing"))
    if n.endswith("_slab"):
        return {"top": (0, .5, 0, 1, 1, 1), "bottom": (0, 0, 0, 1, .5, 1)}.get(p.get("type"), (0, 0, 0, 1, 1, 1))
    if n.endswith("_carpet"):
        return (0, 0, 0, 1, .07, 1)
    if n.endswith("_trapdoor"):
        return (0, .8, 0, 1, 1, 1) if p.get("half") == "top" else (0, 0, 0, 1, .2, 1)
    if n.endswith("_fence") or n.endswith("_wall"):
        return (.35, 0, .35, .65, 1, .65)
    if n.endswith("_rod") or n == "chain":
        return (.42, 0, .42, .58, 1, .58)
    if n == "iron_bars":
        return (.3, 0, .3, .7, 1, .7)
    if "lantern" in n:
        return (.3, .1, .3, .7, .6, .7) if p.get("hanging") == "true" else (.3, 0, .3, .7, .5, .7)
    if "candle" in n or "pot" in n:
        return (.3, 0, .3, .7, .4, .7)
    if n == "chest":
        return (.06, 0, .06, .94, .88, .94)
    return (0, 0, 0, 1, 1, 1)


_SEE = ("air", "glass", "pane", "fence", "door", "bars", "leaves", "water", "rod", "chain",
        "lantern", "torch", "bed", "banner", "ladder", "wheat", "carrots", "potatoes", "bell")


def _opaque(b):
    if b is not None and b.name in blocks.MODS:
        return blocks.registry()[b.name][2] == 1
    return b is not None and shape(b) == (0, 0, 0, 1, 1, 1) and not any(t in b.name for t in _SEE)


def render(vol, path, scale=None, cut_y=None):
    w, h, l = vol.size
    scale = scale or max(10, min(32, int(2400 / (w + l))))
    S, C = scale, 0.866 * scale
    W = int((w + l) * C) + 2 * S
    H = int((w + l) * S * 0.5 + h * S) + 2 * S
    ox, oy = l * C + S, h * S + S
    img = Image.new("RGB", (W, H), (245, 242, 235))
    d = ImageDraw.Draw(img)

    def P(x, y, z):
        return (ox + (x - z) * C, oy + (x + z) * S * 0.5 - y * S)

    items = [(pos, b) for pos, b in vol.cells.items()
             if b.name not in ("air", "cave_air", "structure_void") and (cut_y is None or pos[1] <= cut_y)]
    cells = vol.cells
    hide = lambda x, y, z: (cut_y is None or y < cut_y) and _opaque(cells.get((x, y + 1, z))) \
        and _opaque(cells.get((x + 1, y, z))) and _opaque(cells.get((x, y, z + 1)))
    items = [it for it in items if not hide(*it[0])]
    items.sort(key=lambda it: (it[0][0] + it[0][1] + it[0][2], it[0][1]))
    for (x, y, z), b in items:
        a0, b0, c0, a1, b1, c1 = shape(b)
        x0, y0, z0, x1, y1, z1 = x + a0, y + b0, z + c0, x + a1, y + b1, z + c1
        r, g, bl = color(b.name)
        shade = lambda k: (int(r * k), int(g * k), int(bl * k))
        top = [P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)]
        south = [P(x0, y1, z1), P(x1, y1, z1), P(x1, y0, z1), P(x0, y0, z1)]
        east = [P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1), P(x1, y0, z0)]
        for poly, k in ((south, .78), (east, .62), (top, 1.0)):
            d.polygon(poly, fill=shade(k), outline=shade(k * .8))
    img.save(path)
