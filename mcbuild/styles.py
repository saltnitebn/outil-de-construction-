"""Palettes de style : rôle -> bloc (ids 1.21.1). Un style = une ambiance complète.

Rôles : base (soubassement), mur, cadre (poutres, log), sol, sol2 (damier), plafond,
toit (famille d'escaliers/dalles), toit_plein, vitre, vitre2 (vitrail), porte, accent,
colonne, corniche (escalier de moulure), dome, dome_esc, coiffe (tours : oignon|fleche|pyramide),
lumiere, tapis, banc (escalier), autel, chemin.
"""
STYLES = {
    "medieval": dict(
        base="cobblestone", mur="white_terracotta", cadre="stripped_spruce_log", sol="spruce_planks",
        sol2="stone_bricks", plafond="spruce_planks", toit="dark_oak", toit_plein="dark_oak_planks",
        vitre="glass_pane", vitre2="yellow_stained_glass_pane", porte="spruce_door",
        accent="mossy_stone_bricks", colonne="stripped_spruce_log", corniche="cobblestone_stairs",
        dome="dark_oak_planks", dome_esc="dark_oak_stairs", coiffe="pyramide",
        lumiere="lantern", tapis="red_carpet", banc="spruce_stairs", autel="chiseled_stone_bricks",
        chemin="dirt_path"),
    "baroque": dict(
        base="polished_andesite", mur="calcite", cadre="quartz_pillar", sol="smooth_quartz",
        sol2="polished_deepslate", plafond="smooth_quartz", toit="deepslate_tile",
        toit_plein="deepslate_tiles", vitre="glass_pane", vitre2="white_stained_glass_pane",
        porte="dark_oak_door", accent="gold_block", colonne="quartz_pillar", corniche="quartz_stairs",
        dome="oxidized_cut_copper", dome_esc="oxidized_cut_copper_stairs", coiffe="oignon",
        lumiere="lantern", tapis="red_carpet", banc="dark_oak_stairs", autel="chiseled_quartz_block",
        chemin="polished_andesite"),
    "gothique": dict(
        base="cobbled_deepslate", mur="stone_bricks", cadre="polished_deepslate", sol="polished_andesite",
        sol2="polished_deepslate", plafond="deepslate_bricks", toit="deepslate_tile",
        toit_plein="deepslate_tiles", vitre="gray_stained_glass_pane", vitre2="purple_stained_glass_pane",
        porte="dark_oak_door", accent="chiseled_stone_bricks", colonne="polished_deepslate",
        corniche="stone_brick_stairs", dome="deepslate_tiles", dome_esc="deepslate_tile_stairs",
        coiffe="fleche", lumiere="soul_lantern", tapis="purple_carpet", banc="dark_oak_stairs",
        autel="chiseled_deepslate", chemin="gravel"),
    "japonais": dict(
        base="stone_bricks", mur="white_concrete", cadre="stripped_dark_oak_log", sol="bamboo_planks",
        sol2="stripped_bamboo_block", plafond="dark_oak_planks", toit="deepslate_tile",
        toit_plein="deepslate_tiles", vitre="white_stained_glass_pane", vitre2="red_stained_glass_pane",
        porte="bamboo_door", accent="red_terracotta", colonne="stripped_cherry_log",
        corniche="dark_oak_stairs", dome="deepslate_tiles", dome_esc="deepslate_tile_stairs",
        coiffe="pyramide", lumiere="lantern", tapis="green_carpet", banc="bamboo_stairs",
        autel="red_terracotta", chemin="gravel"),
    "nordique": dict(
        base="mossy_cobblestone", mur="spruce_planks", cadre="spruce_log", sol="spruce_planks",
        sol2="stripped_spruce_wood", plafond="spruce_planks", toit="spruce", toit_plein="spruce_planks",
        vitre="glass_pane", vitre2="orange_stained_glass_pane", porte="spruce_door",
        accent="stripped_spruce_wood", colonne="spruce_log", corniche="spruce_stairs",
        dome="spruce_planks", dome_esc="spruce_stairs", coiffe="pyramide", lumiere="lantern",
        tapis="brown_carpet", banc="spruce_stairs", autel="chiseled_stone_bricks", chemin="coarse_dirt"),
    "desert": dict(
        base="cut_sandstone", mur="smooth_sandstone", cadre="chiseled_sandstone", sol="smooth_sandstone",
        sol2="terracotta", plafond="cut_sandstone", toit="smooth_sandstone", toit_plein="smooth_sandstone",
        vitre="orange_stained_glass_pane", vitre2="cyan_stained_glass_pane", porte="acacia_door",
        accent="cyan_terracotta", colonne="chiseled_sandstone", corniche="sandstone_stairs",
        dome="white_terracotta", dome_esc="smooth_sandstone_stairs", coiffe="oignon",
        lumiere="lantern", tapis="orange_carpet", banc="acacia_stairs", autel="chiseled_sandstone",
        chemin="sand"),
}

# Pays dont les villes ne ressemblent à aucun style ci-dessus : toits plats, chaux ou pisé
STYLES["grec"] = dict(
    STYLES["desert"], base="smooth_quartz", mur="white_concrete", cadre="white_concrete", sol="smooth_stone",
    sol2="light_blue_terracotta", plafond="birch_planks", toit="quartz", toit_plein="smooth_quartz",
    vitre="light_blue_stained_glass_pane", vitre2="blue_stained_glass_pane", porte="warped_door", accent="blue_concrete",
    colonne="quartz_pillar", corniche="quartz_stairs", dome="blue_concrete", dome_esc="quartz_stairs", coiffe="oignon",
    tapis="blue_carpet", banc="birch_stairs", autel="chiseled_quartz_block", chemin="polished_diorite",
    volet="warped_trapdoor", maisons="plat")
STYLES["marocain"] = dict(
    STYLES["desert"], base="mud_bricks", mur="terracotta", cadre="terracotta", sol="cut_red_sandstone",
    sol2="cyan_terracotta", plafond="acacia_planks", toit="mud_brick", toit_plein="mud_bricks",
    vitre="orange_stained_glass_pane", vitre2="cyan_stained_glass_pane", porte="acacia_door", accent="cyan_terracotta",
    colonne="smooth_red_sandstone", corniche="mud_brick_stairs", dome="green_glazed_terracotta", dome_esc="mud_brick_stairs",
    tapis="red_carpet", banc="acacia_stairs", autel="chiseled_red_sandstone", chemin="packed_mud",
    volet="acacia_trapdoor", maisons="plat")

# mots de la demande -> style (sans accents, minuscules)
ALIAS = {"moyen age": "medieval", "medievale": "medieval", "renaissance": "baroque",
         "rococo": "baroque", "classique": "baroque", "japon": "japonais", "japonaise": "japonais",
         "asiatique": "japonais", "viking": "nordique", "scandinave": "nordique",
         "egyptien": "desert", "oriental": "desert", "arabe": "desert", "gothic": "gothique",
         # pays et peuples
         "grec": "grec", "santorin": "grec", "athen": "grec", "cyclad": "grec",
         "maroc": "marocain", "marrakech": "marocain", "berbere": "marocain", "kasbah": "marocain", "medina": "marocain",
         "algeri": "marocain", "tunisi": "marocain", "egypt": "desert", "perse": "desert", "iran": "desert",
         "france": "medieval", "francais": "medieval", "allemagne": "medieval", "allemand": "medieval", "alsac": "medieval",
         "angleterre": "gothique", "anglais": "gothique", "itali": "baroque", "autrich": "baroque", "espagn": "baroque",
         "norveg": "nordique", "suede": "nordique", "island": "nordique", "chin": "japonais", "coree": "japonais"}


def stairs(fam):
    """'dark_oak' -> 'dark_oak_stairs' ; un id complet d'escalier est gardé tel quel."""
    return fam if fam.endswith("_stairs") else fam + "_stairs"


def slab(fam):
    return fam.replace("_stairs", "") + "_slab"
