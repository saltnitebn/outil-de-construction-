"""Mise à jour de l'application Windows (Atelier.exe) depuis les GitHub Releases.

À chaque lancement, l'interface demande /api/maj : s'il existe une version plus récente,
un bandeau propose « Mettre à jour » ; on télécharge le nouvel exe, un petit script
remplace l'ancien une fois l'application fermée, puis la relance.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

from .version import VERSION

DEPOT = "saltnitebn/outil-de-construction-"
API = f"https://api.github.com/repos/{DEPOT}/releases/latest"
LIEN = f"https://github.com/{DEPOT}/releases/latest/download/Atelier.exe"


def fige():
    return getattr(sys, "frozen", False)


def _num(v):
    return [int(n) for n in re.findall(r"\d+", v or "")] or [0]


def verifier():
    """{actuelle, nouvelle, url, lien} ; nouvelle = None si à jour ou hors ligne."""
    res = {"actuelle": VERSION, "nouvelle": None, "url": None, "lien": LIEN, "auto": fige(), "notes": ""}
    if VERSION == "dev":
        return res
    try:
        req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": "atelier-construction"})
        with urllib.request.urlopen(req, timeout=4) as r:
            d = json.load(r)
    except Exception:  # noqa: BLE001 — hors ligne, dépôt privé… : on n'insiste pas
        return res
    tag = d.get("tag_name", "")
    if _num(tag) > _num(VERSION):
        res["nouvelle"] = tag.lstrip("v")
        corps = (d.get("body") or "").strip().splitlines()
        res["notes"] = corps[0][:200] if corps else ""
        res["url"] = next((a["browser_download_url"] for a in d.get("assets", [])
                           if a.get("name") == "Atelier.exe"), LIEN)
    return res


def installer(url):
    """Télécharge le nouvel exe et programme le remplacement + relance. Renvoie True si lancé."""
    if not fige() or os.name != "nt":
        return False
    exe = sys.executable
    neuf = os.path.join(tempfile.gettempdir(), "Atelier_nouveau.exe")
    req = urllib.request.Request(url, headers={"User-Agent": "atelier-construction"})
    with urllib.request.urlopen(req, timeout=120) as r, open(neuf, "wb") as f:
        while True:
            bloc = r.read(1 << 16)
            if not bloc:
                break
            f.write(bloc)
    bat = os.path.join(tempfile.gettempdir(), "atelier_maj.bat")
    with open(bat, "w", encoding="mbcs") as f:
        f.write(f"""@echo off
:attente
ping -n 2 127.0.0.1 >nul
move /y "{neuf}" "{exe}" >nul 2>&1 || goto attente
start "" "{exe}"
del "%~f0"
""")
    subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000)  # CREATE_NO_WINDOW
    return True
