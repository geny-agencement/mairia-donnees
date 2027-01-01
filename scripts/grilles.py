"""Calendriers annuels en PDF : retrouve la case de chaque jour, puis sa couleur sur la page dessinée.
Chaque date est vérifiée par le nom du jour imprimé à côté (listes) ou par sa place dans la semaine (grilles). Un doute : None, et rien n'est publié."""
import collections, datetime as dt, re, unicodedata
MOIS = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre', 'octobre', 'novembre', 'decembre']
plat = lambda s: re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
E = 3  # pixels par point
def dessin(p):
    im = p.to_image(resolution=72 * E).original.convert('RGB'); im.coin = p.bbox[:2]  # l'origine de la page n'est pas toujours zéro
    return im
def dans_annee(a): d = dt.date(a, 1, 1); return [d + dt.timedelta(i) for i in range((dt.date(a + 1, 1, 1) - d).days)]
def part(im, boite, couleur):
    """Part des pixels d'une case qui ont cette couleur."""
    c = im.crop(tuple(int((v - im.coin[i % 2]) * E) for i, v in enumerate(boite))); l = list(c.getdata())
    return sum(1 for q in l if couleur(*q)) / max(1, len(l))
def entetes(p):
    """Un mot par mois : titre de colonne ou de grille."""
    l = collections.defaultdict(list)
    for w in p.extract_words():
        if plat(w['text']) in MOIS: l[MOIS.index(plat(w['text'])) + 1].append(w)
    return l
def listes(p, annee):
    """Un mois par colonne, une ligne par jour : {date: (droite du libellé, haut, droite de la colonne, bas)}."""
    T = entetes(p); mots = p.extract_words(x_tolerance=1.5); haut = collections.Counter(round(w['top'] / 6) for l in T.values() for w in l).most_common(1)[0][0]
    T = {m: next((w for w in l if abs(w['top'] / 6 - haut) < 1.6), None) for m, l in T.items()}; T = {m: w for m, w in T.items() if w}
    if len(T) != 6: return None
    cx = {m: (w['x0'] + w['x1']) / 2 for m, w in T.items()}; ms = sorted(T); pas = (cx[ms[-1]] - cx[ms[0]]) / 5; R = {}
    for m in ms:
        g, d = cx[m] - pas / 2, cx[m] + pas / 2; col = [w for w in mots if g - 3 <= w['x0'] and w['x1'] <= d + 3 and w['top'] > T[m]['top'] + 4]
        j = dt.date(annee, m, 1); y = T[m]['top']
        while j.month == m:
            n = ['lu', 'ma', 'me', 'je', 've', 'sa', 'di'][j.weekday()]; bon = []
            for w in col:
                if w['text'] != str(j.day): continue
                for v in col:
                    t = plat(v['text'])
                    if t and abs(v['top'] - w['top']) < 4 and abs(v['x0'] - w['x0']) < 30 and (t[:2] == n and len(t) <= 3 or t == n[0]): bon.append((min(w['x0'], v['x0']), w, v))
            bon = [q for q in bon if q[1]['top'] > y + 2]  # un numéro de semaine peut imiter un jour : on prend la ligne qui suit la veille
            if not bon: return None
            _, w, v = min(bon, key=lambda q: (round(q[1]['top'] / 3), q[0])); y = w['top']; R[j] = (max(w['x1'], v['x1']), min(w['top'], v['top']), d, max(w['bottom'], v['bottom'])); j += dt.timedelta(1)
    return R
def grilles(p, annee):
    """Un mois par grille, du lundi au dimanche : {date: case}."""
    T = entetes(p); mots = p.extract_words(); R = {}; faux = 0
    nombres = [w for w in mots if re.fullmatch(r'\d{1,2}\*?', w['text'])]
    for m in range(1, 13):
        ok = None
        for t in T.get(m, []):
            c = (t['x0'] + t['x1']) / 2; l = [w for w in mots if 2 < w['top'] - t['bottom'] + 4 < 30 and plat(w['text']) in ('l', 'm', 'j', 'v', 's', 'd', 'lu', 'ma', 'me', 'je', 've', 'sa', 'di') and abs(w['x0'] - c) < 90]
            if not l: continue
            y = min(w['top'] for w in l); l = sorted((w for w in l if w['top'] - y < 4), key=lambda w: w['x0'])
            for i in range(len(l) - 6):
                s = l[i:i + 7]
                if [plat(w['text'])[0] for w in s] == list('lmmjvsd') and s[0]['x0'] - 12 <= c <= s[6]['x1'] + 12: ok = (s, y)
        if not ok: return None
        s, y = ok; xs = [(w['x0'] + w['x1']) / 2 for w in s]; pas = (xs[6] - xs[0]) / 6
        n = [w for w in nombres if xs[0] - pas / 2 < (w['x0'] + w['x1']) / 2 < xs[6] + pas / 2 and y + 4 < w['top'] < y + 130]; rangs = []
        for w in sorted(n, key=lambda w: w['top']):
            if not rangs or w['top'] - rangs[-1] > 6: rangs.append(w['top'])
        premier = dt.date(annee, m, 1); fin = (dt.date(annee + m // 12, m % 12 + 1, 1) - dt.timedelta(1)).day; semaines = (premier.weekday() + fin + 6) // 7; rangs = rangs[:semaines]
        if len(rangs) < semaines: return None
        h = (rangs[-1] - rangs[0]) / (semaines - 1); bas = n[0]['bottom'] - n[0]['top']
        for k in range(fin):
            r, q = divmod(premier.weekday() + k, 7); milieu = rangs[r] + bas / 2
            if not any(w['text'].strip('*') == str(k + 1) and abs(w['top'] - rangs[r]) < 3 and abs((w['x0'] + w['x1']) / 2 - xs[q]) < pas / 2 for w in n): faux += 1
            R[premier + dt.timedelta(k)] = (xs[q] - pas / 2, milieu - h / 2, xs[q] + pas / 2, milieu + h / 2)
    return R if faux <= 25 else None

# ---------- Couleurs ----------
jaune = lambda r, v, b: r > 200 and v > 150 and b < 170 and r - b > 80
violet = lambda r, v, b: 85 < r < 170 and v < 75 and b < 110
sarcelle = lambda r, v, b: r < 110 and v > 140 and b > 120
gris = lambda r, v, b: max(r, v, b) - min(r, v, b) < 12 and 190 < r < 225
ardoise = lambda r, v, b: max(r, v, b) - min(r, v, b) < 16 and 90 < r < 135
vert = lambda r, v, b: v > 150 and v - r > 25 and v - b > 60
feuille = lambda r, v, b: v > 110 and v - r > 40 and v - b > 40
def evreux(pdf, annee):
    """Des bacs et une feuille dessinés dans la case du jour."""
    R = collections.defaultdict(set)
    for p in pdf.pages[:2]:
        L = listes(p, annee); im = dessin(p)
        if not L: return None
        for i in p.images:
            if not 7 < i['width'] < 24 or not 7 < i['height'] < 24: continue
            x, y = (i['x0'] + i['x1']) / 2, (i['top'] + i['bottom']) / 2
            d = [j for j, (g, h, r, b) in L.items() if g - 2 < x < r and h - 3 < y < b + 3]
            if not d: continue
            j = min(d, key=lambda q: abs((L[q][1] + L[q][3]) / 2 - y)); c = (i['x0'], i['top'], i['x1'], i['bottom'])
            R['vegetaux' if part(im, c, feuille) > .12 else 'jaune' if part(im, c, jaune) > .05 else 'ordures'].add(j)
    return R
def bandes(pdf, annee, ordures, recyclables):
    """La case entière est colorée."""
    R = collections.defaultdict(set); n = 0
    for p in pdf.pages[:2]:
        L = listes(p, annee)
        if not L: continue
        n += 1; im = dessin(p)
        for j, (g, h, d, b) in L.items():
            m = (h + b) / 2; c = (g + .7, m - 2.5, g + 3.4, m + 2.5)
            if part(im, c, ordures) > .5: R['ordures'].add(j)
            elif part(im, c, recyclables) > .5: R['jaune'].add(j)
    return R if R else None
def sirmotom(pdf, annee):
    L = grilles(pdf.pages[0], annee); R = collections.defaultdict(set)
    if not L: return None
    im = dessin(pdf.pages[0])
    for j, c in L.items():
        if part(im, c, violet) > .5: R['ordures'].add(j)
        elif part(im, c, jaune) > .5: R['jaune'].add(j)
    return R
def hautleon(pdf, annee):
    """Case pleine : premier jour de tournée ; case hachurée : second. Renvoie {secteur: séries}."""
    L = grilles(pdf.pages[0], annee); R = {'plein': collections.defaultdict(set), 'hachure': collections.defaultdict(set)}
    if not L: return None
    im = dessin(pdf.pages[0])
    for j, (g, h, d, b) in L.items():
        c = (g + 3, h + 3, d - 3, b - 3); k, v = part(im, c, jaune), part(im, c, violet)
        if k > .55 or v > .55: R['plein']['jaune' if k > v else 'ordures'].add(j)
        elif k > .12 or v > .06: R['hachure']['jaune' if k > v else 'ordures'].add(j)
    return R
def seineeure(pdf, annee):
    """Le calendrier est une image, toujours au même endroit."""
    im = dessin(pdf.pages[0]); R = collections.defaultdict(set)
    for j in dans_annee(annee):
        r, q = divmod(j.replace(day=1).weekday() + j.day - 1, 7)
        x = 246.4 + 142 * ((j.month - 1) % 4) + 17.9 * q; y = 142.4 + 133.3 * ((j.month - 1) // 4) + 13.8 * r
        c = (x - 7, y - 5.5, x + 7.5, y + 5.5)
        if part(im, (x - 9, y - 5, x - 4, y + 5), gris) > .4: R['ordures'].add(j)
        if part(im, c, jaune) > .15: R['jaune'].add(j)
        if part(im, c, sarcelle) > .12: R['vegetaux'].add(j)
    return R
