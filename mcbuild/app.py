"""Application PC : éditeur 3D de constructions (python -m mcbuild app).

Un petit serveur local (bibliothèque standard uniquement) sert l'interface
mcbuild/app/index.html, ouverte dans une fenêtre d'application (Edge/Chrome --app)
ou à défaut dans le navigateur. L'interface affiche la construction en 3D, la fait
« pousser » couche par couche, permet de s'y balader et de poser/casser des blocs ;
le serveur génère (mode vite), ouvre/enregistre les projets et exporte
(.schem + datapack) avec le code existant.

Format d'échange d'un volume (JSON) :
  {nom, taille:[x,y,z], palette:["minecraft:air", "minecraft:oak_planks[...]", ...],
   blocs: base64(Uint16 little-endian, index x + X*(z + Z*y), 0 = case non touchée,
   sinon palette[i-1])}
"""
import base64
import glob
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import blocks as B
from . import batisses, bourg, demande, entites, export, gen, maisons, maj, plan, pyramide, references, render, textures
from .styles import STYLES

WEB_DIR = os.path.join(os.path.dirname(__file__), "app")
# Données de l'utilisateur : dans le dépôt en développement, dans Documents pour Atelier.exe
DONNEES = os.path.join(os.path.expanduser("~"), "Documents", "Atelier de construction") if maj.fige() else plan.ROOT
PROJETS_DIR = os.path.join(DONNEES, "projets")
REGLAGES = os.path.join(DONNEES, ".atelier.json")  # chemin des textures choisi (non versionné)
RES = None       # textures.Ressources du jeu installé, ou None (couleurs approchées)
RES_ERREUR = ""
SORTIE_DIR = os.path.join(DONNEES, "build")

# Blocs proposés d'office dans la palette de l'éditeur (en plus de ceux du projet)
COURANTS = """oak_planks spruce_planks dark_oak_planks birch_planks cherry_planks bamboo_planks
stripped_oak_log stripped_spruce_log spruce_log oak_log cobblestone stone_bricks mossy_stone_bricks
cracked_stone_bricks bricks deepslate_bricks polished_andesite calcite smooth_quartz sandstone
white_terracotta terracotta glass glass_pane oak_stairs spruce_stairs dark_oak_stairs
stone_brick_stairs cobblestone_stairs oak_slab spruce_slab stone_brick_slab oak_fence spruce_fence
cobblestone_wall oak_door spruce_door oak_trapdoor lantern torch bookshelf crafting_table barrel
chest furnace red_carpet red_wool white_wool hay_block grass_block dirt_path gravel water
oak_leaves flower_pot potted_poppy dirt sand""".split()


# --- blocs -> informations d'affichage ---------------------------------------------
PLEIN = (0, 0, 0, 1, 1, 1)
_TRAVERSABLE = ("carpet", "torch", "flower", "potted", "wheat", "carrots", "potatoes", "banner",
                "rail", "button", "pressure_plate", "short_grass", "tall_grass", "fern", "sapling",
                "ladder", "vine", "chain", "rod", "candle")
_PLANTE = ("wheat", "carrots", "potatoes", "beetroots", "short_grass", "fern", "sapling", "tulip",
           "poppy", "dandelion", "allium", "orchid", "daisy", "cornflower", "lily_of", "rose")


def boites(b):
    """Formes approchées (liste de boîtes dans le cube unité) pour l'affichage 3D."""
    n, p = b.name, b.props
    con = [d for d in ("north", "south", "east", "west") if p.get(d) in ("true", "low", "tall")]
    arm = {"north": (0, .5), "south": (.5, 1), "west": (0, .5), "east": (.5, 1)}

    def bras(e0, e1, y0, y1):
        out = []
        for d in con:
            a0, a1 = arm[d]
            out.append((a0, y0, e0, a1, y1, e1) if d in ("east", "west") else (e0, y0, a0, e1, y1, a1))
        return out
    if n.endswith("_stairs"):
        bas = p.get("half") != "top"
        y = (0, .5) if bas else (.5, 1)
        hy = (.5, 1) if bas else (0, .5)
        f = p.get("facing", "north")
        a0, a1 = {"north": (0, .5), "south": (.5, 1), "west": (0, .5), "east": (.5, 1)}[f]
        haut = (0, hy[0], a0, 1, hy[1], a1) if f in ("north", "south") else (a0, hy[0], 0, a1, hy[1], 1)
        return [(0, y[0], 0, 1, y[1], 1), haut]
    if n.endswith("_fence"):
        return [(.375, 0, .375, .625, 1, .625)] + bras(.4375, .5625, .4, .9)
    if n.endswith("_wall"):
        return [(.25, 0, .25, .75, 1, .75)] + bras(.3125, .6875, 0, .875)
    if n.endswith("_pane") or n == "iron_bars":
        if not con:
            return [(0, 0, .4375, 1, 1, .5625), (.4375, 0, 0, .5625, 1, 1)]
        return [(.4375, 0, .4375, .5625, 1, .5625)] + bras(.4375, .5625, 0, 1)
    if n.endswith("_door") or n == "ladder":
        e = 3 / 16
        return [{"north": (0, 0, 1 - e, 1, 1, 1), "south": (0, 0, 0, 1, 1, e),
                 "west": (1 - e, 0, 0, 1, 1, 1), "east": (0, 0, 0, e, 1, 1)}[p.get("facing", "north")]]
    if n.endswith("_fence_gate"):
        return [(0, .3, .4375, 1, 1, .5625)] if p.get("facing") in ("north", "south") \
            else [(.4375, .3, 0, .5625, 1, 1)]
    if "torch" in n:
        return [(.4375, 0, .4375, .5625, .625, .5625)]
    if n.endswith("_bed"):
        return [(0, 0, 0, 1, .5625, 1)]
    if n in ("farmland", "dirt_path"):
        return [(0, 0, 0, 1, .9375, 1)]
    if n in ("chain", "lightning_rod", "end_rod"):
        return [(.4375, 0, .4375, .5625, 1, .5625)]
    if n.endswith("_banner"):
        return [(.1, 0, .45, .9, 1, .55)]
    if n == "campfire" or n == "soul_campfire":
        return [(0, 0, 0, 1, .44, 1)]
    if n == "bell":
        return [(.25, .25, .25, .75, .85, .75)]
    if any(t in n for t in _PLANTE) and not n.startswith("potted"):
        return [(.15, 0, .15, .85, .75, .85)]
    return [render.shape(b)]


def info_bloc(texte):
    """Bloc -> {id, couleur, boites, opaque, transparent, traversable…} pour l'éditeur 3D."""
    b = texte if isinstance(texte, B.Block) else B.parse(texte)
    c = render.color(b.name)
    if c == (200, 0, 200):  # couleur inconnue : teinte sobre stable
        h = hashlib.md5(b.name.encode()).digest()
        c = (90 + h[0] % 90, 80 + h[1] % 80, 70 + h[2] % 70)
    bx = [list(x) for x in boites(b)]
    vide = b.name in ("air", "cave_air", "void_air", "structure_void")
    transp = any(t in b.name for t in ("glass", "water", "leaves", "ice"))
    opaque = not vide and bx == [list(PLEIN)] and render._opaque(b)
    modele = None
    if RES and not vide:
        modele = RES.bloc(b.name, b.props)
        if modele:
            opaque = textures.plein(modele) and not transp and "leaves" not in b.name
    return {"id": b.full(), "nom": b.name, "couleur": "#%02x%02x%02x" % c, "boites": bx,
            "modele": modele, "teinte": textures.teinte(b.name),
            "translucide": any(t in b.name for t in textures.TRANSLUCIDE),
            "vide": vide, "opaque": opaque,
            "transparent": transp, "fluide": b.name in ("water", "lava"),
            "lumiere": any(t in b.name for t in ("lantern", "torch", "glowstone", "lamp", "campfire")),
            "dirige": "facing" in b.props,
            "traversable": vide or b.name in ("water", "lava") or any(t in b.name for t in _TRAVERSABLE)
            or (b.name.endswith("_door") and b.props.get("open") == "true")}


# --- Volume <-> JSON -----------------------------------------------------------------
def vers_json(v):
    X, Y, Z = v.size
    pal, idx = [], {}
    meta = dict(getattr(v, "meta", None) or {})
    meta["entites"] = [[*p, e] for p, _, e in entites.valides(v)]   # panneaux et coffres, rendus tels quels à l'export
    data = bytearray(2 * X * Y * Z)
    for (x, y, z), b in v.cells.items():
        k = idx.get(b)
        if k is None:
            pal.append(b.full())
            k = idx[b] = len(pal)
        struct.pack_into("<H", data, 2 * (x + X * (z + Z * y)), k)
    return {"nom": meta.get("nom", "construction"), "taille": [X, Y, Z],
            "palette": pal, "infos": [info_bloc(p) for p in pal],
            "blocs": base64.b64encode(bytes(data)).decode(), "meta": meta}


def depuis_json(d):
    X, Y, Z = d["taille"]
    pal = [B.parse(p) for p in d["palette"]]
    raw = base64.b64decode(d["blocs"])
    v = plan.Volume((X, Y, Z))
    n = X * Y * Z
    vals = struct.unpack(f"<{n}H", raw[:2 * n])
    XZ = X * Z
    for i, k in enumerate(vals):
        if k:
            y, r = divmod(i, XZ)
            z, x = divmod(r, X)
            v.cells[(x, y, z)] = pal[k - 1]
    v.meta = dict(d.get("meta") or {})
    for x, y, z, e in v.meta.pop("entites", None) or []:
        v.entites[x, y, z] = e
    v.meta["nom"] = demande._slug(d.get("nom") or v.meta.get("nom") or "construction")
    v.meta.setdefault("sol", True)
    return v


# --- actions -------------------------------------------------------------------------
def generer(phrase):
    """phrase (texte libre) ou programme (dict, écran « Que veux-tu bâtir ? »)."""
    v, d = demande.generer(phrase)
    v.connect_all()  # vitres, barrières et murets reliés comme dans le jeu
    j = vers_json(v)
    j["compris"] = d
    return j


def ouvrir(nom):
    p = os.path.join(PROJETS_DIR, f"{demande._slug(nom)}.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        d["infos"] = [info_bloc(x) for x in d["palette"]]
        return d
    v = plan.load(nom)  # modèle YAML de modeles/
    return vers_json(v.connect_all())


def enregistrer(d):
    os.makedirs(PROJETS_DIR, exist_ok=True)
    nom = demande._slug(d.get("nom") or "construction")
    d = {k: d[k] for k in ("nom", "taille", "palette", "blocs", "meta") if k in d}
    d["nom"] = nom
    p = os.path.join(PROJETS_DIR, f"{nom}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f)
    return {"chemin": os.path.abspath(p)}


def exporter(d, publier=False):
    from .__main__ import SCHEMAS_DIR, _zip_and_readme, finish
    v = depuis_json(d)
    nom = v.meta["nom"]
    if maj.fige():
        SCHEMAS_DIR = os.path.join(DONNEES, "schemas_de_construction")
    out = os.path.join(SCHEMAS_DIR if publier else SORTIE_DIR, nom)
    os.makedirs(out, exist_ok=True)
    v = finish(v, out, d.get("face", "sud"), apercu=publier)
    if publier:
        _zip_and_readme(v, out, "édité dans l'application (`python -m mcbuild app`)")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            export.datapack([v], tmp)
            shutil.make_archive(os.path.join(out, f"{nom}_datapack"), "zip", tmp)
    return {"dossier": os.path.abspath(out), "nom": nom,
            "fichiers": sorted(os.listdir(out)), "commande": f"/function construction:{nom}"}


def charger_textures(choix=None):
    """Charge les blocs du jeu installé (ou du jar / resource pack choisi)."""
    global RES, RES_ERREUR
    if choix is None and os.path.exists(REGLAGES):
        with open(REGLAGES, encoding="utf-8") as f:
            choix = json.load(f).get("textures") or None
    try:
        RES, RES_ERREUR = textures.Ressources.auto(choix), ""
        if RES is None:
            RES_ERREUR = "Minecraft introuvable sur ce PC (lance le jeu une fois en 1.21.1, ou choisis un .jar / resource pack)"
    except Exception as e:  # noqa: BLE001
        RES, RES_ERREUR = None, f"textures illisibles : {e}"
    return etat_textures()


def etat_textures():
    if RES:
        return {"actif": True, "source": RES.description(), "atlas": RES.info_atlas()}
    return {"actif": False, "erreur": RES_ERREUR}


def choisir_textures(d):
    chemin = (d.get("chemin") or "").strip().strip('"') or None
    if chemin and not os.path.exists(chemin):
        raise ValueError(f"introuvable : {chemin}")
    os.makedirs(DONNEES, exist_ok=True)
    with open(REGLAGES, "w", encoding="utf-8") as f:
        json.dump({"textures": chemin}, f)
    return charger_textures(chemin)


def liste():
    projets = sorted(os.path.splitext(os.path.basename(p))[0]
                     for p in glob.glob(os.path.join(PROJETS_DIR, "*.json")))
    modeles = sorted(os.path.splitext(os.path.basename(p))[0]
                     for p in glob.glob(os.path.join(plan.MODEL_DIR, "**", "*.yaml"), recursive=True))
    return {"projets": projets, "modeles": modeles, "styles": list(STYLES),
            "types": gen.NOMS, "tailles": ["mini", "petit", "moyen", "grand", "immense"],
            "textures": etat_textures(),
            "references": {t: [{"id": i, "nom": r["nom"], "lieu": r["lieu"], "dediee": i in batisses.DEDIEES} for i, r in references.tout().items()
                               if r["type"] == t] for t in ("chateau", "cathedrale", "ville")} | {"pyramide": [{**r, "dediee": False} for r in pyramide.GENRES.values()], "maison": [{"id": i, "nom": m[2], "lieu": ("modeste", "aisée", "riche")[m[1]], "dediee": False} for i, m in maisons.MODELES.items()], "guilde": [{**r, "dediee": False} for r in bourg.VERSIONS.values()]}}


def tous_les_blocs():
    reg = B.registry()
    noms = sorted(n for n in reg if n not in ("air", "cave_air", "void_air"))
    return {"courants": [info_bloc(n) for n in COURANTS if n in reg], "tous": noms}


# --- serveur -------------------------------------------------------------------------
TYPES_MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
              ".css": "text/css; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml"}


class Gestion(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # console silencieuse
        pass

    def _envoyer(self, code, corps, mime="application/json; charset=utf-8"):
        if not isinstance(corps, bytes):
            corps = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corps)

    def _api(self, fn, *a):
        try:
            self._envoyer(200, fn(*a))
        except Exception as e:  # noqa: BLE001 — renvoyé à l'interface
            self._envoyer(400, {"erreur": str(e)})

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/api/maj":
            return self._api(maj.verifier)
        if u.path == "/api/liste":
            return self._api(liste)
        if u.path == "/api/atlas.png" and RES:
            return self._envoyer(200, RES.atlas_png, "image/png")
        if u.path == "/api/blocs":
            return self._api(tous_les_blocs)
        if u.path == "/api/bloc":
            return self._api(info_bloc, q.get("id", ""))
        if u.path == "/api/generer":
            return self._api(generer, q.get("phrase", ""))
        if u.path == "/api/ouvrir":
            return self._api(ouvrir, q.get("nom", ""))
        f = os.path.normpath(os.path.join(WEB_DIR, u.path.lstrip("/") or "index.html"))
        if not f.startswith(WEB_DIR) or not os.path.isfile(f):
            return self._envoyer(404, {"erreur": "introuvable"})
        with open(f, "rb") as fh:
            self._envoyer(200, fh.read(), TYPES_MIME.get(os.path.splitext(f)[1], "application/octet-stream"))

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._envoyer(400, {"erreur": "JSON illisible"})
        if u.path == "/api/enregistrer":
            return self._api(enregistrer, d)
        if u.path == "/api/maj":
            def go(d):
                if not maj.installer(d["url"]):
                    raise ValueError("mise à jour automatique possible seulement dans Atelier.exe")
                threading.Timer(0.5, lambda: os._exit(0)).start()  # l'exe se ferme, le script le remplace
                return {"ok": True}
            return self._api(go, d)
        if u.path == "/api/batir":
            return self._api(generer, d)
        if u.path == "/api/comprendre":
            return self._api(demande.comprendre, d.get("phrase", ""))
        if u.path == "/api/textures":
            return self._api(choisir_textures, d)
        if u.path == "/api/exporter":
            return self._api(exporter, d, bool(d.get("publier")))
        self._envoyer(404, {"erreur": "introuvable"})


def _fenetre(url):
    """Ouvre l'interface dans une fenêtre d'application (sans barre d'adresse) si possible."""
    candidats = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ] + [shutil.which(n) or "" for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge")]
    for exe in candidats:
        if exe and os.path.isfile(exe):
            try:
                subprocess.Popen([exe, f"--app={url}", "--window-size=1400,880"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except OSError:
                pass
    webbrowser.open(url)


def _fenetre_native(url):
    """Vraie fenêtre Windows (WebView2) si pywebview est présent ; False sinon."""
    try:
        import webview
    except ImportError:
        return False
    webview.create_window("Atelier de construction", url, width=1400, height=880, min_size=(900, 600))
    webview.start()
    return True


def lancer(port=8765, ouvrir_fenetre=True):
    perso = os.path.join(DONNEES, "blocs_mods.json")   # blocs d'autres mods de l'utilisateur
    if os.path.exists(perso):
        try:
            B.charger_mods(perso)
        except ValueError as e:
            print(e)
    if sys.stdout is None:  # exe sans console
        sys.stdout = sys.stderr = open(os.devnull, "w")
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), Gestion)
    except OSError:  # déjà ouvert : on rouvre juste la fenêtre
        url = f"http://127.0.0.1:{port}/"
        if ouvrir_fenetre and not _fenetre_native(url):
            _fenetre(url)
        return 0
    t = charger_textures()
    print("Blocs : " + (f"textures de {t['source']}" if t["actif"] else f"couleurs approchées ({t['erreur']})"))
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"Atelier {maj.VERSION} ouvert sur {url}  (Ctrl+C pour quitter)")
    if ouvrir_fenetre:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        if _fenetre_native(url):  # fenêtre fermée = application fermée
            srv.shutdown()
            return 0
        threading.Timer(0.4, _fenetre, (url,)).start()
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            print("au revoir")
        return 0
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("au revoir")
    return 0

if __name__ == "__main__":
    sys.exit(lancer())
