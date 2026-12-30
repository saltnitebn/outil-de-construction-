"""Vérifie qu'on peut vraiment entrer et circuler : parcours à pied d'un joueur dans un volume."""
from collections import deque

LIBRE = ("air", "carpet", "torch", "potted", "wheat", "carrots", "potatoes", "banner", "rail", "button", "plate",
         "short_grass", "tulip", "ladder", "vine", "candle", "snow")


def libre(b):
    if b is None:
        return True
    n = b.name
    if n.endswith("_door") and n != "iron_door":
        return True
    return any(t in n for t in LIBRE) and "stairs" not in n


def accessible(v, depart=None):
    """Cases (x, y, z) où le joueur peut se tenir en partant de `depart` (défaut : devant la façade sud)."""
    X, Y, Z = v.size
    get = v.cells.get

    def tient(x, y, z):
        if not (0 <= x < X and 0 <= z < Z and y >= 0) or not libre(get((x, y, z))) or not libre(get((x, y + 1, z))):
            return False
        b = get((x, y, z))
        if b is not None and b.name == "ladder":
            return True
        s = get((x, y - 1, z))
        if s is not None and s.name == "ladder":
            return True
        return s is not None and not libre(s) and not any(s.name.endswith(t) for t in ("_fence", "_wall", "_pane", "water", "bars"))
    if depart is None:
        depart = next((x, y, z) for z in range(Z - 1, -1, -1) for d in range(X // 2) for x in (X // 2 + d, X // 2 - d)
                      for y in (1, 2, 3) if tient(x, y, z))
    vus, file = {depart}, deque([depart])
    while file:
        x, y, z = file.popleft()
        suite = []
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if tient(x + a, y, z + b):
                suite.append((x + a, y, z + b))
            elif tient(x + a, y + 1, z + b) and libre(get((x, y + 2, z))):
                suite.append((x + a, y + 1, z + b))
            elif libre(get((x + a, y, z + b))) and libre(get((x + a, y + 1, z + b))):
                for d in (1, 2, 3):
                    if tient(x + a, y - d, z + b):
                        suite.append((x + a, y - d, z + b))
                        break
                    if not libre(get((x + a, y - d, z + b))):
                        break
        for d in (1, -1):  # échelles
            for p in ((x, y, z), (x, y + d, z)):
                b = get(p)
                if b is not None and b.name == "ladder" and tient(x, y + d, z):
                    suite.append((x, y + d, z))
        for p in suite:
            if p not in vus:
                vus.add(p); file.append(p)
    return vus
