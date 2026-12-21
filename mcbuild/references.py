"""Base de bâtisses de référence (references/batisses.yaml).

Bâtiments réels validés par Nathan : seuls ceux en statut « valide » servent
d'inspiration pour les plans et les générateurs.
"""
import os

import yaml

FICHIER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "references", "batisses.yaml")


def charger(statut=None, famille=None, region=None):
    with open(FICHIER, encoding="utf-8") as f:
        tout = yaml.safe_load(f)["batisses"]
    return [b for b in tout
            if (statut is None or b["statut"] == statut)
            and (famille is None or b["famille"] == famille)
            and (region is None or b["region"] == region)]


def valides(**filtres):
    return charger(statut="valide", **filtres)
