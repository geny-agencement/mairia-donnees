"""Découpe le territoire par département : un seul rectangle engloberait tout ce qui sépare la Bretagne de l'Île-de-France."""
import json, math
C = json.load(open('v1/index.json'))['communes'] # code, nom, cp, lon, lat
def km(a, b): return 111.2 * math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1])
def boites(marge, reunir=False):
    """Rectangles (sud, ouest, nord, est), un par département, élargis de `marge` km. `reunir` : ceux qui se recouvrent n'en font qu'un."""
    B = {}
    for c in C:
        s, o, n, e = B.get(c[0][:2], (90, 180, -90, -180)); B[c[0][:2]] = (min(s, c[4]), min(o, c[3]), max(n, c[4]), max(e, c[3]))
    L = [(s - marge / 111, o - marge / 73, n + marge / 111, e + marge / 73) for s, o, n, e in B.values()]
    while reunir:
        for a in L:
            b = next((b for b in L if b is not a and a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]), None)
            if b: L.remove(a); L.remove(b); L.append((min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))); break
        else: break
    return L
def dans(p, B): return any(s < p[1] < n and o < p[0] < e for s, o, n, e in B)
def texte(b): return ','.join(f'{x:.3f}' for x in b)
_g = {}
for c in C: _g.setdefault((math.floor(c[3] * 5), math.floor(c[4] * 5)), []).append(c)
def proche(p):
    """(distance en km, commune la plus proche)."""
    x, y = math.floor(p[0] * 5), math.floor(p[1] * 5); m = (1e9, None)
    for r in range(0, 9): # une case : environ 14 km sur 22
        for i in range(x - r, x + r + 1):
            for j in ((y - r, y + r) if abs(i - x) != r else range(y - r, y + r + 1)):
                for c in _g.get((i, j), ()):
                    d = km(p, (c[3], c[4]))
                    if d < m[0]: m = (d, c)
        if m[0] < r * 13: return m
    return min(((km(p, (c[3], c[4])), c) for c in C), key=lambda z: z[0])
def par_boite(lire, requete, marge):
    """Une demande OpenStreetMap par département, sans doublon. None si l'une échoue."""
    R = {}
    for b in boites(marge):
        l = lire(requete.replace('{Z}', texte(b)))
        if l is None: return None
        for x in l: R[x['type'], x['id']] = x
    return list(R.values())
