"""Calendriers de ramassage, lus chez ceux qui collectent : syndicats et intercommunalités.
Sortie : v1/collectes/<code>.json, {source, secteurs, collectes}. Une ligne donne les dates officielles (dates),
puis le rythme (debut, intervalle) pour la suite, que l'appli signale « à confirmer » après confirmeJusque.
Un calendrier douteux n'est pas publié : la commune n'a alors que le lien officiel."""
import collections, datetime as dt, html, io, json, os, re, sys, threading, time, traceback, unicodedata, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urljoin, urlsplit, unquote
import pdfplumber
from regles import Regles
import difflib, grilles

AGENT = 'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees)'
AUJ = dt.date.today()
JOURS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
MOIS = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre', 'octobre', 'novembre', 'decembre']
NOM_DU_JOUR = '|'.join(JOURS)
JOUR = dt.timedelta(1)

def plat(s):
    s = unicodedata.normalize('NFD', html.unescape(s or '')).encode('ascii', 'ignore').decode() if s else ''
    return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9]+", ' ', re.sub(r"[’']", ' ', s.lower()))).strip()
sansaccent = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.replace('’', "'")) if not unicodedata.combining(c)).lower()

COMMUNES = json.load(open('sources/communes.json'))['communes']
PAR_NOM = collections.defaultdict(list)
for c in COMMUNES: PAR_NOM[re.sub(r'\b(le|la|les|l)\b ?', '', plat(c['nom'])).strip()].append(c['code'])
NOM = {c['code']: c['nom'] for c in COMMUNES}
FUSIONS = {**{x: '28103' for x in ['autheuil', 'charray', 'cloyes sur loir', 'douy', 'ferte villeneuil', 'mee', 'montigny gannelon', 'romilly sur aigre', 'saint hilaire sur yerre']}, **{x: '28012' for x in ['arrou', 'boisgasson', 'chatillon en dunois', 'courtalain', 'langey', 'saint pellerin']}, 'lanneray': '28334', 'saint denis ponts': '28334', 'bleury saint symphorien': '28015', 'allainville aux bois': '78009', 'bazoche en dunois': '28028', 'auteuil roi': '78034', 'queue lez yvelines': '78513'}
# Parties d'une commune nouvelle ramassées par un syndicat différent : elles restent proposées, avec le seul lien.
AUTRES_SECTEURS = {'28015': ['Auneau'], '28218': ['Secteurs collectés en sacs']}
def code(nom, cp=''):
    n = re.sub(r'\bste?\b', lambda m: 'sainte' if m[0] == 'ste' else 'saint', plat(nom))
    n = re.sub(r'\b(le|la|les|l)\b ?', '', n).strip()
    l = PAR_NOM.get(n) or []
    return l[0] if len(l) == 1 else FUSIONS.get(n) if FUSIONS.get(n) in NOM else None

VERROU = threading.Lock()
ROBOTS, DERNIER, ATTENTE = {}, {}, {'www.ccpif.fr': 12}
def lire(url):
    """Contenu de la page, ou None. Respecte robots.txt et attend entre deux pages du même site."""
    hote = urlsplit(url).netloc
    def va(u, delai=60):
        r = urllib.request.Request(quote(u, safe="%/:=&?~#+!$,;'@()*[]"), headers={'User-Agent': AGENT})
        with urllib.request.urlopen(r, timeout=delai) as x: return x.read()
    if hote not in ROBOTS:
        try:
            t = va(f'https://{hote}/robots.txt', 20).decode('utf8', 'ignore'); p = Regles('' if '<html' in t.lower() else t)
        except urllib.error.HTTPError as e: p = Regles('' if e.code in (404, 410) else 'User-agent: *\nDisallow: /')
        except Exception: p = Regles('User-agent: *\nDisallow: /')
        ROBOTS[hote] = p
    if not ROBOTS[hote].permis(url): print('@ refusé', url); return None
    for essai in range(2):
        with VERROU: quand = max(time.time(), DERNIER.get(hote, 0) + ATTENTE.get(hote, 1.2)); DERNIER[hote] = quand
        time.sleep(max(0, quand - time.time()))
        try: return va(url)
        except Exception as e:
            print('@ échec', url, e)
            if getattr(e, 'code', 0) in (403, 404, 410): return None
            time.sleep(20)
def page(url): b = lire(url); return b.decode('utf8', 'ignore') if b else ''
def liens(h, base): return list(dict.fromkeys((re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).strip(), urljoin(base, html.unescape(u))) for u, t in re.findall(r'<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', h, re.S)))
def lignes_de(h):
    h = re.sub(r'<(script|style|noscript)\b.*?</\1>', '', h, flags=re.S)
    return [x for x in (re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', y))).strip() for y in re.split(r'<br\s*/?>|</(?:p|li|tr|div|h\d)>', h)) if x]

# ---------- Dates ----------
def paques(a):
    x = a % 19; b, c = divmod(a, 100); d, e = divmod(b, 4); g = (b - (b + 8) // 25 + 1) // 3
    h = (19 * x + b - d - g + 15) % 30; i, k = divmod(c, 4); l = (32 + 2 * e + 2 * i - h - k) % 7; m = (x + 11 * h + 22 * l) // 451
    return dt.date(a, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)
def feries(a): p = paques(a); return {dt.date(a, *x) for x in ((1, 1), (5, 1), (5, 8), (7, 14), (8, 15), (11, 1), (11, 11), (12, 25))} | {p + JOUR, p + 39 * JOUR, p + 50 * JOUR}
def tous(jour, parite, debut, fin):
    """Tous les lundis (ou un sur deux : 0 semaine paire, 1 impaire). La semaine 53 de 2026 est suivie de la semaine 1 de 2027."""
    d, l = debut + ((jour - debut.weekday()) % 7) * JOUR, []
    while d <= fin:
        if parite is None or d.isocalendar()[1] % 2 == parite: l.append(d)
        d += 7 * JOUR
    return l
def reporter(l):
    """Pas de collecte un jour férié : ce jour et les suivants de la semaine glissent d'un jour."""
    return [d + JOUR if any(f.isocalendar()[:2] == d.isocalendar()[:2] and f.weekday() < 5 and f <= d for f in feries(d.year)) else d for d in l]
def ligne(type_, dates, confirme, note='', rythme=None, suite=True, parite=None):
    dates = sorted(set(dates))
    if not rythme:
        e = collections.Counter((b - a).days for a, b in zip(dates, dates[1:])); rythme = min((x for x, n in e.items() if n >= len(dates) * 0.5), default=0)
    base = dates[-1]
    if rythme and len(dates) > 3:  # le dernier passage a pu être décalé : on repart du jour habituel
        h = collections.Counter(d.weekday() for d in dates).most_common(1)[0][0]; base += (((h - base.weekday() + 3) % 7) - 3) * JOUR
    prochain = base + (rythme or 0) * JOUR
    if parite is not None: prochain = tous(base.weekday(), parite, base + JOUR, base + 40 * JOUR)[0]
    if not suite or not rythme: prochain, rythme = base, 0
    return {'type': type_, 'secteur': '', 'debut': str(prochain), 'intervalle': rythme, 'exceptions': {}, 'dates': [str(d) for d in dates if d >= AUJ - 7 * JOUR], 'confirmeJusque': str(confirme), **({'note': note} if note else {})}

# ---------- Lectures ----------
RES = collections.defaultdict(lambda: {'secteurs': [], 'collectes': [], 'source': None})
JOURNAL = collections.defaultdict(lambda: [0, []])
def poser(source, c, secteur, l, url, nom):
    if not c: doute(source, f'{nom} : commune inconnue'); return
    r = RES[c]
    if r['source'] and r['source']['n'] != source: doute(source, f"{nom} : déjà chez {r['source']['n']}"); return
    r['source'] = {'n': source, 'u': url}
    l = [{**x, 'secteur': secteur} for x in l if x['dates'] or x['intervalle']]
    fin = lambda q: max((x['confirmeJusque'] for x in q), default='')
    if fin(r['collectes']) > fin(l) and l: return  # l'année suivante est déjà connue
    deja = [x for x in r['collectes'] if x['secteur'] == secteur]
    if deja:  # le même calendrier publié deux fois, ou deux versions qui se contredisent
        if deja != l: doute(source, f'{nom} {secteur} : deux calendriers différents'); r['collectes'] = [x for x in r['collectes'] if x['secteur'] != secteur]
        return
    if secteur: r['secteurs'].append(secteur)
    r['collectes'] += l; JOURNAL[source][0] += 1
def doute(source, quoi): JOURNAL[source][1].append(quoi)
def reguliere(dates, ecart):
    return len(dates) > 3 and max((b - a).days for a, b in zip(dates, dates[1:])) <= ecart

def ouvrir(url):
    b = lire(url)
    if not b or not b.startswith(b'%PDF'): return None
    return pdfplumber.open(io.BytesIO(b))
teinte = lambda c: tuple(round(float(x), 2) for x in (c if isinstance(c, (tuple, list)) else (c,))) if c is not None else ()

def courville(S='SIRTOM de Courville-sur-Eure', U='https://www.sirtom-courville.fr/mes-dechets/jours-de-collecte/'):
    urls = [u for _, u in liens(page(U), U) if u.endswith('.pdf')]
    annee = max((int(m[1]) for u in urls if (m := re.search(r'_(20\d\d)\.pdf', u))), default=0)
    for u in urls:
        if f'_{annee}.pdf' not in u: continue
        pdf = ouvrir(u)
        if not pdf: doute(S, u); continue
        titre = re.sub(r'\s+', ' ', ' '.join(w['text'] for w in pdf.pages[0].extract_words() if w['top'] < 60 and 230 < w['x0'] < 680)).strip()
        series = {'ordures': [], 'jaune': []}
        for i, p in enumerate(pdf.pages[:2]):
            for r in p.rects:
                if not (5 < r['height'] < 9 and 12 < r['width'] < 20 and 90 < r['top'] < 510 and r['x0'] < 590): continue
                t = {(0.0,): 'ordures', (0.0, 0.0, 0.0): 'ordures', (1.0, 0.75, 0.0): 'jaune'}.get(teinte(r['non_stroking_color']))
                if not t: continue
                m, j = int((r['x0'] - 14) // 95.2) + 1 + 6 * i, round((r['top'] - 96.6) / 13.24) + 1
                try: series[t].append(dt.date(annee, m, j))
                except ValueError: series[t].append(None)
        # Les lettres des jours, imprimées à côté des cases, vérifient la lecture.
        lettres = [(w['text'], round((w['top'] - 98.3) / 13.24) + 1, int((w['x0'] - 14) // 95.2) + 1) for w in pdf.pages[0].extract_words() if w['text'] in 'LMJVSD' and 95 < w['top'] < 510 and w['x0'] < 590]
        ok = len(lettres) > 150 and all('LMMJVSD'[dt.date(annee, m, j).weekday()] == t for t, j, m in lettres)
        bons = all(None not in l and len(set(l)) == len(l) for l in series.values()) and reguliere(sorted(series['ordures']), 9) and reguliere(sorted(series['jaune']), 16) and 50 <= len(series['ordures']) <= 53 and 25 <= len(series['jaune']) <= 27
        if not (ok and bons): doute(S, f"{u.split('/')[-1]} {ok} {len(series['ordures'])} {len(series['jaune'])}"); continue
        nom = re.split(r'_|-exception|-20\d\d', unquote(u.split('/')[-1]).replace('.pdf', ''))[0]
        c = code({'Belhomert': 'Belhomert-Guéhouville'}.get(nom, nom)) or code(re.split(r'\b[Ss]auf\b', titre)[0])
        # Titre moins le nom de la commune : « sauf Les Patis… » ou « Les Hauts Cornets ».
        n = len(plat({'Belhomert': 'Belhomert Guehouville'}.get(nom, nom)).split()); mots, k = titre, 0
        for m in re.finditer(r"[^\s\-’']+", titre):
            k += 1
            if k == n: mots = titre[m.end():]; break
        s = mots.strip(' -')
        s = ('Toute la commune, ' + s[0].lower() + s[1:]) if re.match(r'(?i)sauf', s) else s
        fin = dt.date(annee, 12, 31)
        poser(S, c, s, [ligne(t, l, fin) for t, l in series.items()], U, nom)

def ccpif(S="Communauté de communes Les Portes de l'Île-de-France", U='https://www.ccpif.fr/ccpif-calendrier-des-collectes/'):
    urls = [u for _, u in liens(page(U), U) if re.search(r'Calendrier-collectes-20\d\d', u)]
    annee = max((int(re.search(r'collectes-(20\d\d)', u)[1]) for u in urls), default=0)
    GRIS, JAUNE, VERTS, ROUGE = (0.6, 0.61, 0.62), [(1.0, 0.83, 0.42), (1.0, 0.89, 0.64)], [(0.3, 0.74, 0.6), (0.0, 0.65, 0.32)], [(0.91, 0.53, 0.46), (0.92, 0.62, 0.56), (0.92, 0.62, 0.55)]
    for u in urls:
        if f'collectes-{annee}' not in u: continue
        pdf = ouvrir(u)
        if not pdf: doute(S, u); continue
        nom = re.search(r'20\d\d-(.+?)(-\d)?\.pdf', u)[1]; c = code(nom) or code(nom.replace('bonniere-', 'bonnieres-'))
        series = collections.defaultdict(set); ok = True
        for i, p in enumerate(pdf.pages[:2]):
            mots = p.extract_words()
            entete = {plat(w['text']): w for w in mots if plat(w['text']) in MOIS and 90 < w['top'] < 125}
            if len(entete) != 6: ok = False; break
            for r in p.rects:
                k = teinte(r['non_stroking_color'])
                t = 'ordures' if k == GRIS else 'jaune' if k in JAUNE else 'verre' if k in VERTS else 'encombrants' if k in ROUGE else None
                if not t or not (9 < r['width'] < 16 and 9 < r['height'] < 14 and r['top'] > 120): continue
                m = max((x for x in entete.items() if x[1]['x0'] - 12 < r['x0']), key=lambda x: x[1]['x0'])[0]
                y = (r['top'] + r['bottom']) / 2; x0 = entete[m]['x0']
                num = [w for w in mots if re.match(r'\d\d$', w['text']) and abs((w['top'] + w['bottom']) / 2 - y) < 6 and x0 - 12 < w['x0'] < x0 + 14]
                jl = [w['text'][:2] for w in mots if re.match(r'(LU|MA|ME|JE|VE|SA|DI)', w['text']) and abs((w['top'] + w['bottom']) / 2 - y) < 7 and x0 < w['x0'] < x0 + 40]
                dans = ''.join(q['text'] for q in p.chars if r['x0'] - 1 <= (q['x0'] + q['x1']) / 2 <= r['x1'] + 1 and r['top'] <= (q['top'] + q['bottom']) / 2 <= r['bottom']).strip()
                if len(num) != 1 or not jl: ok = False; continue
                d = dt.date(annee, MOIS.index(m) + 1, int(num[0]['text']))
                if ['LU', 'MA', 'ME', 'JE', 'VE', 'SA', 'DI'][d.weekday()] != jl[0]: ok = False
                series[(t, dans if re.fullmatch(r'A|B|HAM|HB', dans) else '')].add(d)
        lettres = {s for _, s in series if s}
        def secteur(s):
            if 'breval' in plat(nom) and s: return 'Hameaux de Bréval' if s in ('HAM', 'HB') else 'Bréval'
            return f'Secteur {s}' if s else ''
        par = collections.defaultdict(dict)
        for (t, s), l in series.items():
            for z in ([s] if s or not lettres else lettres): par[secteur(z)].setdefault(t, set()).update(l)
        fin = dt.date(annee, 12, 31)
        for s, x in par.items(): ok &= reguliere(sorted(x.get('ordures', [])), 15) and reguliere(sorted(x.get('jaune', [])), 29)
        if not ok or not par: doute(S, f"{nom} {[(k, len(v)) for k, v in series.items()]}"); continue
        for s, x in sorted(par.items()): poser(S, c, s, [ligne(t, l, fin, suite=t != 'encombrants') for t, l in sorted(x.items())], U, nom)

def portes(S='Communauté de communes des Portes Euréliennes', U='https://www.porteseureliennesidf.fr/pages/collecte-et-valorisation-des-dechets'):
    l = [(t, u) for t, u in liens(page(U), U) if re.search(r'service_collecte/20\d\d/.*\.pdf', u) and 'charte' not in u]
    annee = max((int(re.search(r'collecte/(20\d\d)', u)[1]) for _, u in l), default=0)
    lus = {}
    for t, u in l:
        if f'/{annee}/' not in u: continue
        if u not in lus:
            pdf = ouvrir(u); lus[u] = None
            if pdf and re.search('SECTEUR :', x := pdf.pages[0].extract_text() or ''):  # présentation 2027 : pastilles de couleur, et la règle écrite en bas, qui sert de contrôle
                grille = grilles.Pages([p.dedupe_chars() for p in pdf.pages]); T = grilles.pastilles(grille, annee, 6, {'ordures': lambda r, v, b: max(r, v, b) - min(r, v, b) < 16 and 70 < r < 130, 'jaune': grilles.jaune})
                js, _ = regle(m[1]) if (m := re.search(r'Ordures ménagères ?:([^\n]+)', x)) else ([], 0); jt, pt = regle(m[1]) if (m := re.search(r'Tri sélectif[^:]*:([^\n]+)', x)) else ([], 0)
                T = {k: sorted(v) for k, v in (T or {}).items()}; hab = lambda l: {j for j, n in collections.Counter(d.weekday() for d in l).items() if n > 10}
                if len(T) == 2 and hab(T['ordures']) == set(js) and hab(T['jaune']) == set(jt) and reguliere(T['ordures'], 9) and reguliere(T['jaune'], 16) and (pt is None or sum(d.isocalendar()[1] % 2 == pt for d in T['jaune']) > .8 * len(T['jaune'])): lus[u] = T
                elif len(T) == 2 and hab(T['ordures']) == set(js) and hab(T['jaune']) == set(jt) and reguliere(T['ordures'], 9):  # la grille et la phrase se contredisent sur la semaine du tri : on ne tranche pas
                    lus[u] = {'ordures': T['ordures']}; doute(S, f"{u.split('/')[-1]} : semaine du tri contradictoire, ordures seules")
                else: doute(S, f"{u.split('/')[-1]} : couleurs et règle en désaccord {js} {jt} {pt} {[(k, len(v), hab(v)) for k, v in T.items()]}")
            elif pdf:
                mots = pdf.pages[0].extract_words(); tables = {}
                tetes = sorted({round(w['top']) for w in mots if plat(w['text']) == 'janvier'})
                arret = min([w['top'] for w in mots if re.match(r"MÉMO|Collectes|JOURS", w['text']) and tetes and w['top'] > tetes[-1]] or [9e9])
                ok = len(tetes) == 2
                for k, y in enumerate(tetes):
                    cols = {plat(w['text']): (w['x0'] + w['x1']) / 2 for w in mots if abs(w['top'] - y) < 5 and plat(w['text']) in MOIS}
                    bas = tetes[k + 1] - 12 if k + 1 < len(tetes) else arret
                    d = set(); noms = {w['text'].lower()[:3] for w in mots if y < w['top'] < bas and w['text'].lower()[:3] in [j[:3] for j in JOURS]}
                    for w in mots:
                        if y + 5 < w['top'] < bas and re.fullmatch(r'\d\d', w['text']) and cols:
                            m = min(cols, key=lambda q: abs(cols[q] - (w['x0'] + w['x1']) / 2))
                            try: d.add(dt.date(annee, MOIS.index(m) + 1, int(w['text'])))
                            except ValueError: ok = False
                    ok &= len(cols) == 12 and {JOURS[q.weekday()][:3] for q in d} <= noms
                    tables['ordures' if k == 0 else 'jaune'] = sorted(d)
                if ok and reguliere(tables['ordures'], 9) and reguliere(tables['jaune'], 16): lus[u] = tables
                else: doute(S, f"{u.split('/')[-1]} {ok} {[(k, len(v)) for k, v in tables.items()]}")
        if not lus[u]: continue
        for nom in ['Saint-Piat'] if u.endswith('st_piat.pdf') else (['Nogent-le-Roi : zone industrielle, zone du quai, rue Max Cousin, Vaubrun'] if 'zone_industrielle' in u else re.split(r'\s*/\s*', re.sub(r'Bleury ?/ ?Saint-Symphorien', 'Bleury-Saint-Symphorien', t))):
            if nom.startswith('Hameau de') or nom == 'Saint-': continue  # dit dans le nom du secteur ; lien coupé en deux
            nom = {'Nogent-le-Roi secteur 1': 'Nogent-le-Roi : secteur 1, hameau de Chenicourt', 'Nogent-le-Roi C1': 'Nogent-le-Roi : centre-ville', 'Gallardon Centre ville': 'Gallardon : centre-ville', 'Gallardon C2': 'Gallardon : secteur 1'}.get(nom, nom)
            m = re.match(r'(.*?) ?(?:: (.+)|(C\d))$', nom); s = (m[2][0].upper() + m[2][1:] if m[2] else 'Secteur ' + m[3]) if m else ''
            fin = dt.date(annee, 12, 31)
            lg = []
            for t2, d in lus[u].items():
                js = [j for j, n in collections.Counter(x.weekday() for x in d).items() if n > 10] if t2 == 'ordures' else [None]
                # Deux passages par semaine : une ligne par jour, pour que le rythme se prolonge.
                if len(js) > 1:
                    for j in js: lg.append(ligne(t2, [x for x in d if x.weekday() == j or (x.weekday() not in js and min(js, key=lambda q: (x.weekday() - q) % 7) == j)], fin, rythme=7))
                else: lg.append(ligne(t2, d, fin))
            if len(lus[u]) == 1: lg = [{**x, 'note': 'Bac jaune : un jeudi sur deux, mais le calendrier officiel se contredit sur la semaine. Demandez au 02 19 00 45 84'} for x in lg]
            if nom.startswith('Bleury'): s = nom  # une partie seulement de la commune nouvelle
            poser(S, code(m[1] if m else nom), s, lg, U, nom)

def regle(texte): 
    """« le mardi et le vendredi matin semaine paire » → jours, parité."""
    t = sansaccent(texte); return [JOURS.index(j) for j in re.findall(NOM_DU_JOUR, t)], (0 if re.search(r'\bpaire', t) else 1 if 'impaire' in t else None)

def chateaudun(S='SICTOM de Châteaudun', U='https://sictom-chateaudun.com/calendrier-de-collecte'):
    for t, u in liens(page(U), U):
        if 'download=' not in u or not re.search(r'(?i)calendrier|chateaudun', u): continue
        pdf = ouvrir(u)
        if not pdf: doute(S, t); continue
        x = pdf.pages[0].extract_text(layout=False) or ''; a = re.search(r'(2 ?0 ?2 ?\d)\b', x)
        # L'encadré de gauche : « ORDURES MÉNAGÈRES / le jeudi matin semaine paire / EMBALLAGES ET PAPIERS / le jeudi matin ».
        g = '\n'.join(re.sub(r'\s+', ' ', q) for q in (pdf.pages[0].crop((0, 0, pdf.pages[0].width * 0.36, pdf.pages[0].height)).extract_text() or '').split('\n'))
        o = re.search(r'(?is)ORDURES M.NAG.RES\s*\n?(.*?)EMBALLAGES ET PAPIERS\s*\n?(.*?)(?:\n.*?){0,2}(?:Emballages|$)', g)
        if not o or not a: doute(S, f'{t} : encadré illisible {g[:160]!r}'); continue
        annee = int(a[1].replace(' ', '')); debut, fin = dt.date(annee, 1, 1), dt.date(annee, 12, 31); l = []
        for type_, brut in (('ordures', o[1]), ('jaune', o[2])):
            js, par = regle(brut)
            if not js or len(js) > 3 or len(re.findall(r'\ble\b', sansaccent(brut))) != len(js): l = None; break
            for j in js: l.append(ligne(type_, [d for d in tous(j, par, debut, fin) if (d.month, d.day) not in ((1, 1), (12, 25))], fin, rythme=7 if par is None else 14, parite=par))
        if not l: doute(S, f'{t} : {o[1]!r} {o[2]!r}'); continue
        nom = re.sub(r'(?i)^\s*calendrier\s*', '', t).strip(); m = re.match(r'(?i)ch.teaudun\s*[-:]?\s*(.+)', nom)
        c = '28088' if m else code(nom); s = m[1] if m else (nom if c in ('28103', '28012', '28334') else '')
        if c: poser(S, c, s, l, U, nom)
        elif not re.search(r'(?i)br.vainville|raoul|ouzouer|villebout', nom): doute(S, f'{nom} : inconnue')  # Loir-et-Cher

def nogent(S='SICTOM de Nogent-le-Rotrou', U='https://www.sictom-nogentlerotrou.fr/les-collectes-ordures-menageres/'):
    # Règle permanente, sans année : tenue pour sûre jusqu'à la fin de l'année en cours, « à confirmer » ensuite.
    debut, long, fin = AUJ - 7 * JOUR, AUJ + 400 * JOUR, dt.date(AUJ.year, 12, 31); lus = collections.defaultdict(dict)
    for type_, u in (('ordures', U), ('jaune', 'https://www.sictom-nogentlerotrou.fr/les-collectes-selectives/')):
        for x in lignes_de(page(u)):
            m = re.fullmatch(rf'(?i)([^:]{{3,70}}?) ?: ?((?:{NOM_DU_JOUR})(?: semaine (?:im)?paire)?(?: et (?:{NOM_DU_JOUR}))?)', x)
            if m: lus[re.sub(r'\s+', ' ', m[1])][type_] = regle(m[2])
    for nom, r in lus.items():
        m = re.match(r'(.+?) ?\((.+?)\) ?(.*)', nom); neuve = m and m[2].lower() not in ('zone urbaine', 'campagne')
        c = code(m[2] if neuve else m[1]) if m else code(nom) or code(nom.replace('Coutretôt – St Serge', 'Coutretôt-Saint-Serge'))
        s = f"{m[1]} {m[3]}".strip() if neuve else m[2].capitalize() if m else ''
        if len(r) < 2: doute(S, f'{nom} : {r}'); continue
        l = []
        for type_, (js, par) in r.items():
            for j in js: l.append(ligne(type_, reporter(tous(j, par, debut, long)), fin, rythme=7 if par is None else 14, parite=par))
        if c: poser(S, c, s, l, U, nom)
        elif not re.search(r'(?i)val-au-perche|ceton|bellou|erre|coudre|bruy', nom): doute(S, f'{nom} : inconnue')
    # Une commune nouvelle dont une seule partie porte un nom : le reste est le chef-lieu.
    for c, r in RES.items():
        if r['source']['n'] == S and r['secteurs'] and any(not x['secteur'] for x in r['collectes']):
            r['secteurs'].insert(0, NOM[c] + ' (bourg)')
            for x in r['collectes']: x['secteur'] = x['secteur'] or NOM[c] + ' (bourg)'

def artenay(S="SIRTOM de la région d'Artenay", U='https://sirtomra.fr/jours-de-collecte/'):
    debut, long, fin = AUJ - 7 * JOUR, AUJ + 400 * JOUR, dt.date(AUJ.year, 12, 31)
    h = page(U)
    for m in re.finditer(r'<tr[^>]*>(.*?)</tr>', h, re.S):
        t = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip() for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', m[1], re.S)]
        if len(t) < 2 or not (c := code(t[0])): continue
        x = re.match(r'(.*?)(?:\(sauf (.*?) ((?:' + NOM_DU_JOUR + r').*)\))?$', t[1]); js, _ = regle(re.sub(r'\(.*', '', t[1]))
        if len(js) != 1: doute(S, str(t)); continue
        note = 'Collecte du matin' if 'matin' in t[1].split('(')[0] else "Collecte de l'après-midi" if 'midi' in t[1].split('(')[0] else ''
        def serie(j, n): return [ligne(y, reporter(tous(j, None, debut, long)), fin, note=n, rythme=7) for y in ('ordures', 'jaune')]
        if x and x[2] and regle(x[3])[0] != js: poser(S, c, 'Toute la commune, sauf ' + x[2], serie(js[0], note), U, t[0]); poser(S, c, x[2], serie(regle(x[3])[0][0], ''), U, t[0])
        else: poser(S, c, '', serie(js[0], note if not (x and x[2]) else ''), U, t[0])

def houdan(S='Communauté de communes du Pays Houdanais', U='https://www.cc-payshoudanais.fr/gerer-le-quotidien/dechets/'):
    """Un tableau pour toutes les communes. L'année n'est que dans le titre du lien ; les dates d'été vérifient le jour des végétaux."""
    l = [(int(m[1]), u) for t, u in liens(page(U), U) if '.pdf' in u and (m := re.search(r'(?i)calendrier de collecte (20\d\d) par commune', t))]
    pdf = ouvrir(max(l)[1]) if l else None
    if not pdf: doute(S, 'pas de PDF'); return
    texte = '\n'.join(p.extract_text() or '' for p in pdf.pages); annee = max(l)[0]; a, fin = dt.date(annee, 1, 1), dt.date(annee, 12, 31)
    P = re.findall(r'(?i)du (\d\d)/(\d\d) au (\d\d)/(\d\d)', texte); J = NOM_DU_JOUR
    f = parmi('Houdanais'); sans = lambda d: [x for x in d if (x.month, x.day) != (5, 1)]
    for m in re.finditer(rf"(?im)^([A-ZÉÈ'’ ()\-]+?) ?(\*?) ((?:{J})(?: et (?:{J}))?) ({J}) ({J}) (\d+) et (\d+) (\d+) et (\d+)$", texte):
        nom = re.sub(r'(.+) \((LA|LE)\)', r'\2 \1', m[1].strip()).replace(' ET HAMEAU LE BREUIL', '')
        lg = [ligne('ordures', sans(tous(j, None, a, fin)), fin, rythme=7) for j in regle(m[3])[0]] + [ligne('jaune', sans(tous(regle(m[4])[0][0], None, a, fin)), fin, rythme=7)]
        v = regle(m[5])[0][0]; pe = sorted([x for q in P for x in tous(v, None, dt.date(annee, int(q[1]), int(q[0])), dt.date(annee, int(q[3]), int(q[2])))] + [dt.date(annee, 7 + k // 2, int(m[6 + k])) for k in range(4)])
        if len(P) == 2 and all(x.weekday() == v for x in pe): lg.append(ligne('vegetaux', sans(pe), fin, suite=False))
        else: doute(S, f'{nom} : végétaux, jour et dates en désaccord')
        if m[2]: lg = [{**x, 'note': 'Sauf hameaux et voies étroites : voir le calendrier officiel'} for x in lg]
        poser(S, f(nom.replace(' ', '-')) or code(nom), '', lg, U, nom)

def affiche_sudyvelines(pdf, nom, U, c=None, S='SICTOM Sud Yvelines'):
    for _ in (0,):
        t = ''.join(q['text'] for q in pdf.pages[0].chars); p = sansaccent(t); a = re.search(r'01/01/(20\d\d)', t)
        om = re.findall(rf'(?<!cteurs )tous les ({NOM_DU_JOUR})s', p); jaune = re.search(rf'un ({NOM_DU_JOUR}) sur deux', p); verre = re.search(rf'un ({NOM_DU_JOUR}) sur six', p)
        tab = [x.extract() for x in pdf.pages[0].find_tables()]; tab = [x for x in tab if x and plat(x[0][0] or '').startswith('janv') and len(x[0]) == 12]
        ex = re.search(rf'ordures menageres ?tous les ({NOM_DU_JOUR})s ?tri selectif - emballages - papiers ?tous les ({NOM_DU_JOUR})s', p)
        if a and ex and len(om) == 2 and not tab and not re.search(r'zone \d|grands collectifs|secteur', p):
            annee = int(a[1]); fin = dt.date(annee, 12, 31)
            sauf = lambda j: [d for d in tous(JOURS.index(j), None, dt.date(annee, 1, 1), fin) if (d.month, d.day) != (5, 1)]
            poser(S, c or code({'Saint-lambert-des-bois': 'Saint-Lambert'}.get(nom, nom)), '', [ligne('ordures', sauf(ex[1]), fin, rythme=7), ligne('jaune', sauf(ex[2]), fin, rythme=7)], U, nom); continue
        if not a or len(om) != 1 or not jaune or not verre or len(tab) != 2 or re.search(r'zone \d|centre-ville|grands collectifs|secteur', p): doute(S, f'{nom} : cas particulier (lien seul)'); continue
        annee = int(a[1]); fin = dt.date(annee, 12, 31)
        def dates(x): return sorted(dt.date(annee, k + 1, int(n)) for r in x[1:] for k, y in enumerate(r) for n in re.findall(r'\d+', y or ''))
        # « Jours fériés décalés : 01/05/2026 = 02/05/2026 »
        dec = {dt.date(int(q[2]), int(q[1]), int(q[0])): dt.date(int(q[5]), int(q[4]), int(q[3])) for q in re.findall(r'(\d\d)/(\d\d)/(\d{4}) ?= ?(\d\d)/(\d\d)/(\d{4})', t)}
        j, v = dates(tab[0]), dates(tab[1]); jo, jj, jv = JOURS.index(om[0]), JOURS.index(jaune[1]), JOURS.index(verre[1])
        o = [dec.get(d, d) for d in tous(jo, None, dt.date(annee, 1, 1), fin)]
        juste = lambda l, k: sum(d.weekday() == k for d in l) >= len(l) * 0.85
        if not (reguliere(j, 16) and reguliere(v, 44) and juste(j, jj) and juste(v, jv)): doute(S, f'{nom} : dates incohérentes {len(j)} {len(v)}'); continue
        poser(S, c or code(nom), '', [ligne('ordures', o, fin, rythme=7, note='Couvercle vert ou gris'), ligne('jaune', j, fin, rythme=14, note='Couvercle bleu ou jaune'), ligne('verre', v, fin, rythme=42, note='Couvercle vert, marqué recyclage')], U, nom)

def sudyvelines(S='SICTOM Sud Yvelines', U='https://www.sictomsudyvelines.fr/date-des-collectes/'):
    for _, u in liens(page(U), U):
        if not re.search(r'/uploads/20\d\d/\d\d/[^/]+\.pdf$', u) or 'vegetaux' in u: continue
        nom = re.sub(r'(-\d)?\.pdf$|-site-internet', '', unquote(u.split('/')[-1])).replace('-site-internet', ''); pdf = ouvrir(u)
        if pdf: affiche_sudyvelines(pdf, nom, U)
        else: doute(S, nom)

def coeuryvelines(S="Communauté de communes Cœur d'Yvelines", U='https://www.coeur-yvelines.fr/environnement/calendriers-de-collecte-des-dechets/'):
    h = page(U); a = re.search(r'Calendrier (20\d\d)', h)
    if not a: doute(S, 'page changée'); return
    annee = int(a[1]); fin = dt.date(annee, 12, 31)
    for v, nom in re.findall(r'<option value="(\d+)"[^>]*>\s*([^<>]*?)\s*</option>', h[h.find('id="Informations_collectes"'):]):
        x = page(f'{U}?commune={v}'); l, ailleurs, hameau, bon = [], [], '', True
        for bloc in re.split(r'<div class="tpl_Jours_ramassage">', x)[1:]:
            quoi = plat((re.search(r'<h3>(.*?)</h3>', bloc, re.S) or ['', ''])[1]); brut = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', (re.search(r'class="periode">(.*?)</p>', bloc, re.S) or ['', ''])[1]))); periode = plat(brut)
            jours = [i for i, y in enumerate(re.findall(r'<span( class="checked")?>[LMJVSD]</span>', bloc)[:7]) if y]
            texte = sansaccent(html.unescape(re.sub(r'<[^>]+>', ' ', (re.search(r'</div>\s*<p>(.*?)</p>', bloc, re.S) or ['', ''])[1])))
            t = 'ordures' if 'menagers' in quoi and 'emballage' not in quoi else 'jaune' if 'emballage' in quoi else 'encombrants' if 'encombrant' in quoi else None
            if t in ('ordures', 'jaune'):
                # « Tous les mardis et les lundis pour les habitants du hameau La Haute Perruche »
                h2 = re.match(r'\s*tous les (.+?) et les (\w+) pour les habitants (.+?)\s*$', sansaccent(brut), re.S)
                if h2 and len(re.findall(NOM_DU_JOUR, h2[1])) == len(jours):
                    hameau = re.sub(r'(?i)^(du |de la |de l.)', '', re.search(r'(?i)pour les habitants (.+)', brut)[1].strip()); hameau = hameau[0].upper() + hameau[1:]
                    ailleurs.append(ligne(t, tous(JOURS.index(h2[2].rstrip('s')), None, dt.date(annee, 1, 1), fin), fin, rythme=7)); periode = 'toute l annee'
                if periode != 'toute l annee' or not jours or len(jours) > 3 or re.search(r'secteur|zone|paire|quinz|sauf|hameau|semaine|une fois sur', texte): bon = False; doute(S, f'{nom} {t} : {periode} {jours} {re.sub(chr(10), " ", texte)[:120]}'); continue
                l += [ligne(t, tous(j, None, dt.date(annee, 1, 1), fin), fin, rythme=7) for j in jours]
            elif t == 'encombrants' and len(jours) == 1:
                d = [dt.date(annee, [sansaccent(y) for y in MOIS].index(m[2]) + 1, int(m[1])) for m in re.finditer(r'- ?(\d{1,2}) (' + '|'.join(MOIS) + ')', texte)]
                if d and all(y.weekday() == jours[0] for y in d) and max(d) >= AUJ: l.append(ligne(t, d, fin, suite=False))
        if bon and {'ordures', 'jaune'} <= {y['type'] for y in l}:
            if ailleurs: poser(S, code(nom), 'Toute la commune, sauf ' + hameau, l, U, nom); poser(S, code(nom), hameau, ailleurs, U, nom)
            else: poser(S, code(nom), '', l, U, nom)
        elif bon: doute(S, f'{nom} : page incomplète')

# Affiches 2027 de Saint-Quentin-en-Yvelines, relues à l'œil : leur mise en page ne se lit pas par programme.
# ordures pavillons, ordures immeubles, tri, végétaux (premier, dernier, tous les 15 jours), sapins, verre et encombrants (secteur : rang, jour du mois)
SQY = {
    'Coignières': ('lun', 'lun ven', 'jeu', '04-05 11-29', '01-15', {}, {'': '3 jeu'}), 'Élancourt': ('mer', 'mar ven', 'jeu', '03-31 11-24', '01-06', {}, {'': '4 mar'}),
    'Guyancourt': ('mar', 'mar ven', 'jeu', '04-05 11-29', '01-15', {}, {'1': '1 jeu', '2': '3 mer', '3': '4 mer'}), 'La Verrière': ('mer', 'lun ven', 'jeu', '04-05 11-29', '01-15', {'': '1 ven'}, {'': '3 jeu'}),
    'Les Clayes-sous-Bois': ('ven', 'mar ven', 'jeu', '04-07 12-01', '01-06', {}, {'': '1 mer'}), 'Magny-les-Hameaux': ('mar', 'mar ven', 'lun', '03-29 11-22', '01-08', {'1': '1 lun', '2': '2 lun'}, {'': '1 jeu'}),
    'Maurepas': ('mer', 'mar ven', 'jeu', '04-05 11-29', '01-11', {}, {'1': '3 mar', '2': '4 mar'}), 'Montigny-le-Bretonneux': ('jeu', 'lun jeu', 'mer', '03-30 11-23', '01-05', {'1': '2 ven', '2': '3 ven'}, {'1': '1 mer', '2': '2 mer'}),
    'Plaisir': ('lun', 'lun ven', 'mar', '04-01 11-25', '01-07', {}, {'1': '1 mar', '2': '2 mar'}), 'Trappes': ('ven', {'1': 'lun jeu', '2': 'mar ven', '3': 'mar ven', '4': 'lun jeu'}, 'mer', '04-05 11-29', '01-08', {}, {'1': '1 mar', '2': '3 mar', '3': '2 mar', '4': '3 mar'}),
    'Villepreux': ('jeu', {'2': 'mar ven', '3': 'mar ven'}, 'mer', '03-29 11-22', '01-11', {'3': '1 ven'}, {'2': '2 mer', '3': '2 mer'}), 'Voisins-le-Bretonneux': ('mar', 'mar ven', 'mer', '03-29 11-22', '01-12', {'': '4 ven'}, {'': '2 jeu'}),
}
SQY_PLUS = {'La Verrière': ('Résidences Bois de l\'Étang et Orly Parc', 'lun mer ven', 'jeu', {'': '1 ven'}, {'': '3 jeu'}), 'Plaisir': ('Quartier du Valibout', 'lun mer ven', 'mar', {}, {})}
def saintquentin(S='Saint-Quentin-en-Yvelines', U='https://saint-quentin-en-yvelines.fr/vivre-ici/dechets/calendriers-de-collectes/', annee=2027):
    pdf = {code(t): u for t, u in liens(page(U), U) if u.endswith('.pdf') and f'collecte-{annee}' in u}
    if not pdf: doute(S, 'affiches 2027 introuvables : une nouvelle année est à relire'); return
    a, fin = dt.date(annee, 1, 1), dt.date(annee, 12, 31); court = [j[:3] for j in JOURS]
    def rang(x):
        n, j = x.split(); return [[d for d in tous(court.index(j), None, dt.date(annee, m, 1), dt.date(annee, m, 28) + 3 * JOUR) if d.month == m][int(n) - 1] for m in range(1, 13)]
    def jour(md): return dt.date(annee, *map(int, md.split('-')))
    sem = lambda t, js: [ligne(t, tous(court.index(j), None, a, fin), fin, rythme=7) for j in js.split()]
    mois = lambda t, d, s: [ligne(t, rang(d.get(s) or d['']), fin, suite=False)] if s in d or '' in d else []
    for nom, (op, oi, tri, vege, sapin, verre, enc) in SQY.items():
        c = code(nom); u = pdf.get(c, U); x, z = map(jour, vege.split())
        verts = [ligne('vegetaux', tous(x.weekday(), None, x, z)[::2], fin, suite=False), ligne('vegetaux', [jour(sapin)], fin, note='Sapins de Noël, sans sac et non floqués', suite=False)]
        for s in sorted(verre) or ['']: poser(S, c, 'Pavillon' + (f', secteur {s}' if s else ''), sem('ordures', op) + sem('jaune', tri) + mois('verre', verre, s) + verts, u, nom)
        if nom == 'Villepreux': poser(S, c, 'Pavillon, secteurs 1 et 2', sem('ordures', op) + sem('jaune', tri) + verts, u, nom)
        for s in sorted({*verre, *enc, *(oi if isinstance(oi, dict) else [])} - {''}) or ['']:
            poser(S, c, 'Immeuble' + (f', secteur {s}' if s else ''), sem('ordures', oi[s] if isinstance(oi, dict) else oi) + sem('jaune', tri) + mois('verre', verre, s) + mois('encombrants', enc, s) + verts[1:], u, nom)
        if nom in SQY_PLUS: q, o, t, v, e = SQY_PLUS[nom]; poser(S, c, q, sem('ordures', o) + sem('jaune', t) + mois('verre', v, '') + mois('encombrants', e, '') + verts[1:], u, nom)

# ---------- Calendriers annuels des départements 27, 29 et 77 ----------
EPCI_DE = {c: x.get('epci') or '' for c, x in json.load(open('sources/rubriques.json'))['communes'].items()}
def parmi(epci):
    """Retrouve une commune de l'intercommunalité à partir d'un nom de fichier (« ST-GERMAIN-S-AVRE »)."""
    def serre(n):
        n = re.sub(r'\bst\b', 'saint', plat(n)); n = re.sub(r'\bste\b', 'sainte', n)
        return re.sub(r'\b(le|la|les|l|d|de|du|des|en|sur|sous|s|aux|au)\b', '', n).replace(' ', '')
    T = {serre(NOM[c]): c for c, e in EPCI_DE.items() if c in NOM and re.search(epci, e)}
    def f(n):
        k = serre({'Lorrez-le-Bocage': 'Lorrez-le-Bocage-Préaux', 'Le-Manoir-sur-Seine': 'Le Manoir', 'Vimpelles-Cutrelles': 'Vimpelles'}.get(n, n)); l = [k] if k in T else difflib.get_close_matches(k, T, 1, .88); return T[l[0]] if l else None
    return f
def lignes_lues(R, annee, ecart=16):
    """Contrôle les dates lues, puis en fait des lignes. None si quelque chose cloche."""
    fin, l = dt.date(annee, 12, 31), []
    if not R or not R.get('ordures'): return None
    for t in ('ordures', 'jaune', 'vegetaux'):
        x = sorted(R.get(t, ()))
        if not x: continue
        if any(d.weekday() == 6 for d in x): return None
        if t == 'vegetaux':
            if collections.Counter(d.weekday() for d in x).most_common(1)[0][1] < .7 * len(x): return None
            l.append(ligne(t, x, fin, suite=False)); continue
        if len(x) < 24 or not reguliere(x, ecart) or x[0] > dt.date(annee, 1, 22) or x[-1] < dt.date(annee, 12, 12): return None
        h = collections.Counter(d.weekday() for d in x); forts = sorted(j for j, n in h.items() if n >= 30) if len(x) > 80 else []
        if len(forts) > 1:  # deux ou trois passages par semaine : une ligne par jour habituel
            g = collections.defaultdict(list)
            for d in x: g[d.weekday() if d.weekday() in forts else max([j for j in forts if j < d.weekday()] or forts[-1:])].append(d)
            l += [ligne(t, g[j], fin, rythme=7) for j in forts]
        else:
            if h.most_common(1)[0][1] < .7 * len(x): return None
            l.append(ligne(t, x, fin, rythme=7 if len(x) > 40 else 14))
    return l
def annuels(S, U, motif, lecteur, nommer, ecart=16):
    """Un PDF par commune ou par secteur ; nommer(titre, adresse) -> [(commune, secteur)]. Plusieurs communes peuvent partager un PDF."""
    L = [(t, u) for t, u in liens(page(U), U) if re.search(motif, unquote(u)) and '.pdf' in u.lower()]
    an = max((int(m[0]) for _, u in L if (m := re.search(r'20\d\d(?!/)(?=[^/]*$)', u))), default=0); lus = {}
    if an < AUJ.year: doute(S, 'aucun calendrier de cette année'); return
    for t, u in sorted(L, key=lambda q: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', q[1])]):
        if str(an) not in u.split('/')[-1]: continue
        ou = nommer(t, unquote(u.split('/')[-1]))
        if not ou: doute(S, f'{t} {u.split("/")[-1]} : commune inconnue'); continue
        if u not in lus:
            pdf = ouvrir(u)
            try: lus[u] = lecteur(pdf, an) if pdf else None
            except Exception as e: lus[u] = None; print('@ lecture', u, repr(e)[:120])
        for c, s in ou:
            r = lus[u]; r = r if isinstance(r, list) else [('', r)]
            for s2, x in r:
                x = lignes_lues(x, an, ecart) if isinstance(x, dict) else x
                if not x: doute(S, f'{NOM[c]} {s}{s2} : calendrier illisible'); continue
                poser(S, c, s + s2, x, U, NOM[c])
ACCENTS = {'cavee': 'cavée', 'censuriere': 'censurière', 'leveque': "l'Évêque", 'francois': 'françois', 'foret': 'forêt', 'lepouze': 'lépouzé'}
beau = lambda s: ' '.join(m if m in ('de', 'du', 'des', 'la', 'le', 'les', 'au', 'aux') and i else m[0].upper() + m[1:] for i, m in enumerate(ACCENTS.get(y, y) for y in re.sub(r'[-_ ]+', ' ', s).strip().lower().split()))
def evreux(S='Évreux Portes de Normandie', U='https://www.evreuxportesdenormandie.fr/les-services-et-equipements/environnement/prevention-et-gestion-des-dechets/faire-collecter-mes-dechets/collecte-en-porte-a-porte/'):
    f = parmi('Evreux Portes')
    def n(t, u):
        u = re.sub(r'-20\d\d.*', '', u); m = re.match(r'(?i)evreux-(.+)', u); c = f('Évreux') if m else f(u); return [(c, beau(m[1]) if m else '')] if c else None
    annuels(S, U, r'20\d\d\.pdf', grilles.evreux, n, 21)  # le 9 décembre 2027 manque sur deux calendriers officiels
def seineeure(S='Agglomération Seine-Eure', U='https://www.agglo-seine-eure.fr/calendriers-collectes/'):
    f = parmi('Seine-Eure')
    def n(t, u):
        u = re.sub(r'.*20\d\d[_-]|\.pdf', '', u); a, _, s = u.partition('-secteur-'); c = f(a); return [(c, f'Secteur {s}' if s else '')] if c else None
    annuels(S, U, r'Calendrier-collectes', grilles.seineeure, n)
def sirmotom(S='SIRMOTOM', U='https://www.sirmotom.fr/?Calendriers-de-collecte-2027'):
    U = f'https://www.sirmotom.fr/?Calendriers-de-collecte-{AUJ.year}'; f = parmi('Montereau|Bassée|Moret|Nemours|Nangis|Gâtinais|Brie'); mt = f('Montereau-Fault-Yonne')
    def n(t, u):
        t = re.sub(r'\s*[–-]\s*PDF.*', '', t); z = t.lower().startswith('zone'); c = mt if z else f(t); return [(c, t if z else '')] if c else None
    annuels(S, U, r'calendrier_20\d\d', grilles.sirmotom, n)
def hautleon(S='Haut-Léon Communauté', U='https://www.hautleoncommunaute.bzh/environnement/gestion-des-dechets/collecte-des-dechets-menagers/'):
    f = parmi('Haut-Léon')
    def lire2(pdf, an):
        R = grilles.hautleon(pdf, an); R = {k: x for k, x in (R or {}).items() if x}
        if len(R) < 2: return next(iter(R.values()), None)
        return [(f"Collecte du {JOURS[collections.Counter(d.weekday() for d in x['ordures'] | x['jaune']).most_common(1)[0][0]]}", x) for x in R.values()]
    annuels(S, U, r'calendrier-de-collecte-20\d\d', lire2, lambda t, u: [(c, '')] if (c := f(re.sub(r'.*20\d\d-|\.?V\d+\.pdf|\.pdf', '', u))) else None, 30)  # « pas de collecte » la semaine de l'Ascension
def landerneau(S='Pays de Landerneau-Daoulas', U='https://www.pays-landerneau-daoulas.fr/collecte-des-dechets/'):
    ici = [c for c, e in EPCI_DE.items() if 'Landerneau' in e and c in NOM]
    annuels(S, U, r'SECTEUR-\d+_20\d\d', lambda p, a: grilles.bandes(p, a, grilles.ardoise, grilles.jaune), lambda t, u: [(c, f"Secteur {int(re.search(r'SECTEUR-([0-9]+)', u)[1])}") for c in ici], 20)
def crozon(S="Presqu'île de Crozon-Aulne maritime", U='https://www.comcom-crozon.com/environnement/collecte-des-dechets/calendrier-2027/'):
    U = f'https://www.comcom-crozon.com/environnement/collecte-des-dechets/calendrier-{AUJ.year}/'; ici = [c for c, e in EPCI_DE.items() if 'Crozon' in e and c in NOM]
    def lire2(pdf, an):
        x = grilles.bandes(pdf, an, grilles.vert, grilles.jaune); return [(f" : {JOURS[collections.Counter(d.weekday() for d in x['ordures']).most_common(1)[0][0]]}", x)] if x else None
    annuels(S, U, r'Calendrier-20\d\d_A4_Secteur', lire2, lambda t, u: [(c, 'Secteur ' + re.search(r'Secteur-([0-9]+)', u)[1]) for c in ici])
def geeode(S='SMETOM-GEEODE', U='https://smetom-geeode.fr/'):
    f = parmi('Provinois|Nangis|Bassée|Brie|Morin|Briard'); D = {}
    for u0 in (U, U + 'vos-dechets/', U + 'services/'):
        for t, u in liens(page(u0), u0):
            if 'memo_de_collecte' in u and t: D.setdefault(u, set()).add(t)
    for u, noms in D.items():
        m = re.search(r'collecte_(20\d\d)-(20\d\d)', u); pdf = ouvrir(u)
        if not pdf or not m or not int(m[1]) <= AUJ.year <= int(m[2]): doute(S, u.split('/')[-1]); continue
        x = sansaccent(re.sub(r'\s+', ' ', pdf.pages[0].extract_text() or '')); a, l = AUJ.year, []
        for t, mot in (('ordures', 'ordures menageres'), ('jaune', 'collecte selective')):
            j = re.findall(rf'tous les ((?:{NOM_DU_JOUR})s?(?: et (?:les )?(?:{NOM_DU_JOUR})s?)*)', x)
            l.append(j)
        # Colonne de droite : sélective puis ordures, chacune suivie de son jour. Toute autre mise en page est écartée.
        pv = re.search(rf'provins collecte selective tous les ({NOM_DU_JOUR})s collecte ordures menageres .*?tous les ({NOM_DU_JOUR})s pour toute la ville .*?tous les ({NOM_DU_JOUR})s uniquement pour les', x)
        k = re.search(rf'collecte selective.{{0,60}}?tous les ({NOM_DU_JOUR})s?(.*?)collecte ordures menageres.{{0,60}}?tous les ((?:{NOM_DU_JOUR})s?(?: et (?:les )?(?:{NOM_DU_JOUR})s?)*)', x)
        if not pv and (not k or len(l[0]) != 2 or 'semaine' in x.split('les jours feries')[0]): doute(S, f"{u.split('/')[-1]} : {x[:200]}"); continue
        fetes = {dt.date(a, 1, 1), dt.date(a, 5, 1), dt.date(a, 12, 25)}
        def s(jour): return [d + ((5 - d.weekday()) % 7 or 7) * JOUR if d in fetes else d for d in tous(JOURS.index(jour), None, dt.date(a, 1, 1), dt.date(a, 12, 31))]
        fin = dt.date(a, 12, 31)
        if pv:
            e = lambda j, t='ordures': ligne(t, s(j), fin, rythme=7)
            for nom, js in (('Toute la ville', [pv[2]]), ('Rues du mémo collectées deux fois', [pv[2], pv[3]])): poser(S, f('Provins'), nom, [e(j) for j in js] + [e(pv[1], 'jaune')], u, 'Provins')
            continue
        r = [ligne('ordures', s(j), fin, rythme=7) for j in re.findall(NOM_DU_JOUR, k[3])] + [ligne('jaune', s(k[1]), fin, rythme=7)]
        for n in noms:
            c = f(n)
            if c: poser(S, c, '', r, U, n)
            else: doute(S, f'{n} : commune inconnue')

# ---------- Syndicats qui publient un PDF par commune ou par groupe de communes ----------
def nommees(epci):
    """Communes citées dans un texte : [(commune, précision entre parenthèses)]. Les noms longs d'abord, pour ne pas confondre Nassandres et Nassandres-sur-Risle."""
    serre = lambda n: re.sub(r'\b(le|la|les|l) ', '', re.sub(r'\bst\b', 'saint', re.sub(r'\bste\b', 'sainte', plat(n.replace('’', "'"))))).strip()
    T = sorted(((serre(NOM[c]), c) for c, e in EPCI_DE.items() if c in NOM and re.search(epci, e)), key=lambda x: -len(x[0]))
    AUTRES = {'monfort sur risle': 'montfort sur risle', 'flancourt cresy': 'flancourt crescy', 'nassandre ': 'nassandres '}
    def f(texte):
        details = []
        def mettre(m): details.append(m[1].strip()); return f' zz{len(details) - 1}zz '
        t = re.sub(r'\(((?:[^()]|\([^()]*\))*)\)', mettre, texte); t = ' ' + ' '.join(serre(x) if not re.fullmatch(r'zz\d+zz', x) else x for x in re.split(r'(zz\d+zz)', t)) + ' '
        for a, b in AUTRES.items(): t = t.replace(a, b)
        R = []
        for n, c in T:
            m = re.search(rf' {re.escape(n)}(?: zz(\d+)zz)?(?= )', t)
            if m: R.append((c, details[int(m[1])] if m[1] else '')); t = t[:m.start()] + ' ¤' + t[m.end():]
        return R, re.sub(r'zz\d+zz|¤|\s+', ' ', t).strip()
    return f
def precoval(S='PRÉCOVAL'):
    """Affiches datées en toutes lettres ; chacune nomme ses communes. Bernay, Brionne et Mesnil-en-Ouche ont un livret par secteur."""
    an, vues = AUJ.year, collections.defaultdict(list)
    for s, epci in (('ibtn', 'Bernay Terres'), ('ccrs', 'Roumois Seine'), ('lpa', "Lieuvin Pays"), ('ccpavr', 'Pont-Audemer')):
        U = f'https://www.precoval.fr/calendrier-de-collecte-{an}-{s}/'; f = nommees(epci); ici = parmi(epci)
        for t, u in liens(page(U), U):
            n = unquote(u.split('/')[-1])
            if not n.lower().endswith('.pdf') or str(an) not in n or u.count('http') > 1: continue
            pdf = ouvrir(u); blocs = grilles.textes(pdf, an) if pdf else None
            if 'livret-pont-audemer' in n: continue  # relu à l'œil dans transcrits()
            if not blocs: doute(S, f'{n} : illisible'); continue
            def jours2(d, sect=None):
                l = lignes_lues({'ordures': d, 'jaune': d}, an)
                if not l: doute(S, f'{n} {sect or ""} : dates irrégulières')
                return l
            if 'livret' in n:
                if 'mesnil' in n:
                    for x, d in blocs:
                        if not d: continue
                        x = re.sub(r'Votre BAC.*|Pour afficher.*?concernent|LE MÊME JOUR|Une fois.*|je rentre.*', '', x).strip(' ,'); l = jours2(d, x[:60])
                        if l and x: vues[ici('Mesnil-en-Ouche'), U].append((re.sub(r'\s*\(.*', '', x), l))
                        if l and 'La Soudière' in x: vues[ici('Beaumont-le-Roger'), U].append(('La Soudière', l))
                else:
                    c = ici('Bernay' if 'bernay' in n else 'Brionne'); R = collections.defaultdict(dict)
                    for x, d in blocs:
                        m = re.search(r'SECTEUR(?: (ROUGE|BLEU)|.{0,12}?(\d))|(\d) SECTEUR', x); k = (m[1] or m[2] or m[3]) if m else None
                        if not k or 'GP' in x: continue
                        for q in (['ordures', 'jaune'] if 'VOTRE BAC' in x else ['jaune'] if 'JAUNE' in x else ['ordures']): R[k].setdefault(q, d)
                    for k, x in R.items():
                        l = lignes_lues(x, an) if len(x) == 2 else None
                        if l: vues[c, U].append((f'Secteur {k.lower()}', l))
                        else: doute(S, f'{n} secteur {k} : illisible')
                continue
            p = pdf.pages[0]; w = p.extract_words(); g = p.bbox[0] + p.width * .36
            h = max([q['bottom'] for q in w if q['text'].lower().startswith('recyclables') and q['top'] < p.height * .3] or [0]); b = min([q['top'] for q in w if q['text'] == 'sors'] or [0]); L = collections.defaultdict(list)
            for q in w:
                if h - 1 < q['top'] < b + 3 and q['x0'] > g: L[round(q['top'] / 5)].append(q)
            x = re.sub(r'PAS DE SAC.*|collecté comme.*', '', ' '.join(q['text'] for k in sorted(L) for q in sorted(L[k], key=lambda q: q['x0']) if not re.fullmatch(r'[\d:]+', q['text'])))
            if 'uniquement pour' in x: x = "Les Préaux (Route des Moulins, route des Trois Cheminées, chemin du Mont les Mares, ancienne route de Cormeilles, route du Hameau Morel)"
            r, reste = f(x); l = jours2(blocs[0][1])
            if re.sub(r'[, ]', '', reste): doute(S, f'{n} : reste « {reste} »')
            if not l: continue
            for c, d in r: vues[c, U].append((re.sub(r'^avec .*', '', d), l))
            for d in re.findall(r'avec ([^:()]+?) :? ?Communes? de Beaumont', x): vues[ici('Beaumont-le-Roger'), U].append((d.strip(), l))
    for (c, U), v in vues.items():
        uniques = {json.dumps(l) for _, l in v}
        if len(uniques) == 1: poser(S, c, '', v[0][1], U, NOM[c]); continue
        for s, l in v: poser(S, c, s or ('Autres rues' if c == code('Les Préaux') else 'Bourg et autres hameaux'), l, U, NOM[c])
def covaltri(S='COVALTRI 77', U='https://covaltri77.fr/calendrier'):
    f = parmi("Coulommiers|Briard|Deux Morin|Ourcq|Meaux|Provinois|Val d'Europe|Brie|Roissy")
    COULEURS = {'ordures': grilles.noir, 'jaune': grilles.citron, 'vegetaux': grilles.feuille}
    for x in json.loads(lire('https://covaltri77.fr/get-calendar-cities') or b'[]'):
        d = {y['slug']: y['value'] for y in x}; n, p = d.get('name', ''), d.get('pdf', ''); c = f({'SANCY LES MEAUX': 'Sancy'}.get(n, n).replace(' ', '-')); m = re.search(r'-(20\d\d)-', p.split('/')[-1][4:])
        if not c: doute(S, f'{n} : commune inconnue'); continue
        if not m or int(m[1]) < AUJ.year: doute(S, f'{n} : pas de calendrier de cette année'); continue
        pdf = ouvrir('https://covaltri77.fr/download-calendar/' + p.replace('.pdf', '').replace('calendriers/', '', 1)); l = None
        if pdf:
            an = int(m[1]); R = grilles.pastilles(pdf, an, 3, COULEURS); l = R and lignes_lues(R, an, 29)
            if R and not l:  # deux pastilles dans la même case : on regarde de plus près, sans croire aux ombres
                R = grilles.pastilles(pdf, an, 3, COULEURS, .08); n_ = collections.Counter(d.weekday() for d in R['ordures']); R['ordures'] = {d for d in R['ordures'] if n_[d.weekday()] > 20 or d.weekday() == 5}; l = lignes_lues(R, an, 29)
        if l: poser(S, c, '', l, U, n)
        else: doute(S, f'{n} : illisible')
def sudeure(S='Interco Normandie Sud Eure', U='https://www.normandiesudeure.fr/calendriers-de-collecte/'):
    """Chaque PDF nomme ses communes ; la page n'en liste que six, les autres portent le nom de leur première commune."""
    an, f = AUJ.year, nommees('Normandie Sud Eure'); V = 'https://www.normandiesudeure.fr/systeme/documentheque/?documents_category=198'
    L = [u for t, u in liens(page(V), V) if re.search(rf'Calendrier-de-collecte-{an}-[^/]+\.pdf', u)]; L = list(dict.fromkeys(L)); faits = set()
    base = L[0].rsplit('/', 1)[0] if L else None
    if not base: doute(S, 'aucun calendrier de cette année'); return
    def un(u):
        pdf = ouvrir(u)
        if not pdf: return
        p = pdf.pages[0]; x = p.crop((p.bbox[0], p.bbox[1], p.bbox[0] + p.width * .45, p.bbox[1] + p.height * .2)).extract_text() or ''; r, reste = f(re.sub(r'(?s).*d[ée]chets', '', x, count=1).replace('∙', ', ')); R = grilles.pastilles(pdf, an, 6, {'ordures': grilles.noir, 'jaune': grilles.citron}, .25); l = R and lignes_lues(R, an, 16)
        if not l or not r: doute(S, f"{u.split('/')[-1]} : illisible"); return
        for c, d in r:
            faits.add(c); poser(S, c, d, l, U, NOM[c])
    for u in L: un(u)
    for n in ('Verneuil', 'Sainte-Marie-dAttez', 'Le-Lesme', 'Rugles'): un(f'{base}/Calendrier-de-collecte-{an}-{n}.pdf')  # absents de la page
    for c, e in EPCI_DE.items():
        if 'Normandie Sud Eure' in e and c in NOM and c not in faits:
            un(f"{base}/Calendrier-de-collecte-{an}-{re.sub(r'[^A-Za-z]+', '-', ''.join(x for x in unicodedata.normalize('NFD', NOM[c]) if not unicodedata.combining(x)))}.pdf")
def morlaix(S='Morlaix Communauté', U='https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/dechets'):
    """Seules les communes en collecte alternée ont un calendrier."""
    f = parmi('Morlaix'); an = AUJ.year
    for t, u in liens(page(U), U):
        m = re.search(r'/calendrier_(.+?)_\d\.pdf', unquote(u))
        if not m: continue
        c = f(m[1].replace('_', '-')); pdf = ouvrir(u); R = None
        if not c or not pdf or not re.search(rf'Calendrier (?:20\d\d-)?{an}|Calendrier {an - 1}-{an % 100}', pdf.pages[0].extract_text() or ''): doute(S, f'{t} : pas de calendrier de cette année'); continue
        R = grilles.bandes(pdf, an, grilles.bordeaux, grilles.jaune); l = R and lignes_lues(R, an, 29)
        if not l: doute(S, f'{t} : illisible'); continue
        seul = not re.search(r'_[12]\.pdf', u) or c in (f('Carantec'), f('Morlaix')); s = re.search(r'\((.+)\)', t); s = s[1].replace(' • ', ', ') if s else 'Campagne' if 'campagne' in t else ''
        deux = sum(1 for _, v in liens(page_morlaix(U), U) if f'calendrier_{m[1]}_' in unquote(v)) > 1
        poser(S, c, s or ('Bourg' if deux else ''), l, U, t)
    for n in ('Carantec', 'Morlaix'):
        if RES.get(f(n)): AUTRES_SECTEURS[f(n)] = ['Autres quartiers']
PAGES = {}
def page_morlaix(u):
    if u not in PAGES: PAGES[u] = page(u)
    return PAGES[u]
def iroise(S="Communauté de communes du Pays d'Iroise", U='https://www.pays-iroise.bzh/mon-quotidien/dechets/collecte-des-dechets-et-consignes-de-tri/'):
    """« Foyers collectés le lundi », « recyclables - semaine paire » : une page par secteur. Collecte assurée les jours fériés, sauf 1er janvier, 1er mai et 25 décembre (décalée au lendemain)."""
    f, an, vues = parmi('Iroise'), AUJ.year, collections.defaultdict(list)
    for t, u in liens(page(U), U):
        if not re.search(r'/[A-Z][A-Z-]+\d?(?:-BIS|-V\d)?\.pdf$', u): continue
        pdf = ouvrir(u)
        for p in pdf.pages if pdf else []:
            x = p.extract_text() or ''; m = re.search(r'(.+?) *- *Foyers collectés le (\w+)(?:\s+Secteur *:? *(.+))?', x); r = re.search(r'recyclables *- *semaine (im)?paire', x); o = re.search(r'ordures ménagères *- *semaine (im)?paire', x)
            if f'janvier {an}' not in x: continue
            if not m:  # titre en image : le nom vient du fichier, le jour des cases jaunes
                k = grilles.cases(p, an, list(range(1, 13))); im = grilles.dessin(p); k = collections.Counter(d.weekday() for d, b in (k or {}).items() if grilles.part(im, b, lambda r, v, b: r > 240 and v > 240 and b < 60) > .4).most_common(1)
                m = (None, re.sub(r'.*/|(-BIS|-V\d)?\.pdf$', '', u), JOURS[k[0][0]] if k and k[0][1] > 20 else '')
            n = re.sub(r' (Sud|Nord)$', '', m[1].strip()); c = f('Milizac-Guipronvel' if n.lower().startswith('milizac') else n.replace(' ', '-'))
            if not c or not r or not o or bool(r[1]) == bool(o[1]) or m[2] not in JOURS: doute(S, f'{m[1]} : illisible'); continue
            fete = {dt.date(an, 5, 1), dt.date(an, 12, 25)}; s = lambda q: [d + JOUR if d in fete else d for d in tous(JOURS.index(m[2]), int(bool(q[1])), dt.date(an, 1, 4), dt.date(an, 12, 31))]
            z = re.search(r'Secteur *:? *(.+)', x); z = re.sub(r'\s*-\s*', ', ', re.sub(r'\d.*', '', z[1])).strip(' ,') if z else m[1].strip().split()[-1] if n != m[1].strip() else ''
            vues[c].append((m[2], z, [ligne(k, s(q), dt.date(an, 12, 31), rythme=14, parite=None) for k, q in (('ordures', o), ('jaune', r))]))
    for c, v in vues.items():
        for j, z, l in v: poser(S, c, '' if len(v) == 1 else f"{z[0].upper() + z[1:]} ({j})" if z else f'Autres rues ({j})', l, U, NOM[c])
    if not vues: doute(S, 'aucun calendrier de cette année')
def lesneven(S='Communauté Lesneven Côte des Légendes', U='https://www.clcl.bzh/environnement/dechets/150-collecte'):
    """Calendrier des bacs individuels 2027, relu à l'œil : une couleur par semaine, paire ou impaire. À refaire chaque année."""
    if AUJ.year != 2027: doute(S, 'calendrier à relire'); return
    f = parmi('Lesneven'); P, I = 0, 1; fin = dt.date(2027, 12, 31); d = lambda t, j, p: ligne(t, tous(j, p, dt.date(2027, 1, 4), fin), fin, rythme=14)
    for n, s, (jo, po), (jj, pj) in (('Goulven', '', (JE, I), (ME, P)), ('Guissény', '', (VE, P), (ME, I)), ('Kerlouan', 'Secteur 1', (VE, P), (ME, P)), ('Kerlouan', 'Secteur 2', (VE, I), (ME, P)), ('Kernilis', '', (VE, I), (VE, I)),
                                     ('Kernouës', '', (MA, P), (VE, I)), ('Lanarvily', '', (LU, P), (JE, P)), ('Le-Folgoët', '', (MA, P), (LU, I)), ('Lesneven', '', (LU, P), (MA, I)), ('Ploudaniel', 'Secteur 1', (LU, P), (ME, I)), ('Ploudaniel', 'Secteur 2', (LU, I), (ME, I)),
                                     ('Plouider', '', (JE, P), (ME, P)), ('Plounéour-Brignogan-plages', 'Plounéour-Trez', (MA, P), (JE, I)), ('Plounéour-Brignogan-plages', 'Brignogan-Plages', (MA, I), (JE, I)), ('Saint-Frégant', '', (MA, P), (LU, I)), ('Saint-Méen', '', (JE, I), (JE, P)), ('Trégarantec', '', (JE, I), (JE, P))):
        poser(S, f(n), s, [d('ordures', jo, po), d('jaune', jj, pj)], U, n)
def chateaulin(S='Communauté de communes Pleyben-Châteaulin-Porzay', U='https://www.ccpcp.bzh/environnement/service-dechets/carte-interactive-de-la-collecte-des-dechets/'):
    """La carte donne, adresse par adresse, le jour et la semaine (paire ou impaire) de chaque bac. Les jours fériés sont travaillés, sauf trois."""
    h = page(U); an = AUJ.year; C2 = collections.defaultdict(lambda: collections.defaultdict(set)); J = [u for u in re.findall(r'src="([^"]+\.js[^"]*)"', h)]
    vu = 0
    for u in J:
        if 'ccpcp' not in urljoin(U, u) or re.search(r'jquery|leaflet|plugins/(?!.*carte)|wp-includes', u): continue
        t = page(urljoin(U, html.unescape(u)))
        for m in re.finditer(r'"address": ?"([^"]*)", ?"jouromr": ?"(\w*)", ?"semaineomr": ?"([\w ]*)", ?"jourcs": ?"(\w*)", ?"semainecs": ?"([\w ]*)".{0,400}?"id": ?"(29\d{3})_', t, re.S):
            a, jo, so, jc, sc, c = m.groups(); vu += 1; q = tuple(sansaccent(x).strip() for x in (jo, so, jc, sc))
            if c not in NOM or q[0] not in JOURS or q[2] not in JOURS: continue
            rue = re.sub(r'^\s*\d+\s*(?:bis|ter|quater|[a-z])?\b\s*', '', re.sub(r'\s*29\d{3}\b.*', '', a), flags=re.I).strip()
            if rue: C2[c][rue].add(q)
    if not vu: doute(S, 'carte illisible'); return
    def s(j, sem):
        p = None if 'toutes' in sem or not sem else 1 if 'impair' in sem else 0
        fetes = {dt.date(an, 1, 1), dt.date(an, 5, 1), dt.date(an, 12, 25)}; l = []
        for d in tous(JOURS.index(j), p, dt.date(an, 1, 4), dt.date(an, 12, 31)):
            k = [x for x in fetes if x.isocalendar()[:2] == d.isocalendar()[:2] and x <= d and x.weekday() < 5]; l.append(d + JOUR if k else d)
        return ligne('', l, dt.date(an, 12, 31), rythme=7 if p is None else 14)
    for c, R in C2.items():
        cas = [q for q, _ in collections.Counter(q for v in R.values() for q in v).most_common()]; dit = lambda j, sem: j + ('' if 'toutes' in sem or not sem else ' (impaires)' if 'impair' in sem else ' (paires)')
        nom = {q: f"Ordures {dit(q[0], q[1])}, tri {dit(q[2], q[3])}" for q in cas}
        for q in cas: poser(S, c, nom[q] if len(cas) > 1 else '', [{**s(q[0], q[1]), 'type': 'ordures'}, {**s(q[2], q[3]), 'type': 'jaune'}], U, NOM[c])
        if len(cas) > 1: RES[c]['rues'] = rues({r: [nom[q] for q in v] for r, v in R.items()}, [nom[q] for q in cas])
def regle_lombric(t):
    """« Votre bac gris est collecté : PAVILLONS…, le MARDI, excepté rue X, le VENDREDI COLLECTIFS…, le MARDI et le VENDREDI ». Rend {secteur: [(type, jours)]}, ou None."""
    J = 'LUNDI|MARDI|MERCREDI|JEUDI|VENDREDI|SAMEDI'; jl = lambda x: tuple(JOURS.index(j.lower()) for j in re.findall(J, x))
    g = re.search(r"Votre bac gris est collecté(.+?)(?:\+ d|Collecte des emballages)", t); e = re.search(r"Votre bac jaune est collecté(.+?)(?:C’est un emballage|C'est un emballage|\+ d|Je dépose)", t)
    if not g or not e or re.search(r'(?i)semaine|quinzaine', g[1] + e[1]): return None
    def lire1(x):  # (jours, [(rues, jours)])
        m = re.match(rf'[^A-Z]*?(?:PAVILLONS[^,]*)?,?\s*:?\s*(?:le )?((?:{J})(?:\s*,?\s*(?:et )?(?:le )?(?:{J}))*)', x.strip(' :,'))
        if not m: return None
        r, ex = x.strip(' :,')[m.end():], []
        for y in re.split(r'(?:,\s*)?(?:excepté|hormis|sauf)\s*(?:pour )?', r)[1:]:
            k = re.match(rf'(.+?)\s*,?\s*(?::\s*PAVILLONS[^,]*,\s*)?(?:le )?({J})\b', y)
            if not k: return None
            if 'COLLECTIFS de plus' in k[1]: ex.append((None, ())); continue
            ex.append((re.sub(r'\s+', ' ', k[1]).strip(' ,'), jl(k[2])))
        return jl(m[1]), ex
    k = re.search(r'COLLECTIFS de plus|PROFESSIONNELS', g[1]); maisons, grands = lire1(g[1][:k.start()] if k else g[1]), g[1][k.start():] if k else ''; tri = lire1(e[1])
    if not maisons or not tri: return None
    if re.search(r'excepté|hormis', grands):
        q = re.findall(rf'(?:excepté|hormis)\s+(?:pour\s+)?([^:]+?)\s*:\s*PAVILLONS[^,]*,\s*le ({J})', grands)
        if not q: return None
        maisons[1].extend((re.sub(r'\s+', ' ', a).strip(' ,'), jl(b)) for a, b in q)
    immeubles = not tri[1]; tri = (tri[0], [x for x in tri[1] if x[0]])
    if m := re.search(r'(?i)collecte des emballages sera réalisée le (\w+) au lieu du (\w+)', t):  # l'annonce passe avant la règle, pas encore corrigée
        if m[1] in JOURS and tri[0] == (JOURS.index(m[2]),): tri = ((JOURS.index(m[1]),), tri[1])
    R = {'': {'ordures': maisons[0], 'jaune': tri[0]}}
    for quoi, l in (('ordures', maisons[1]), ('jaune', tri[1])):
        for rues_, j in l:
            n = next((x for x in R if x and plat(x) == plat(rues_)), rues_); R.setdefault(n, {'ordures': maisons[0], 'jaune': tri[0]})[quoi] = j
    z = re.search(rf'COLLECTIFS de plus[^,]*,\s*(?:le )?((?:{J})(?:\s*,?\s*(?:et )?(?:le )?(?:{J}))*)', grands)
    if z and immeubles: R['immeubles'] = {'ordures': jl(z[1]), 'jaune': tri[0]}
    v = re.search(r'Votre bac marron est collecté (.+?)\+ d', t); veg = None
    if v and (q := re.findall(rf'du (\d\d?)(?:er)? (\w+) au (\d\d?) (\w+)', v[1])) and len(jl(v[1])) == 1:
        try: veg = (jl(v[1])[0], [(int(a), MOIS.index(sansaccent(b)) + 1, int(c), MOIS.index(sansaccent(d)) + 1) for a, b, c, d in q])
        except ValueError: pass
    return R, veg
def lombric(S='SMITOM-LOMBRIC', U='https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/'):
    """Une page par commune, ou par secteur dans cinq villes où le secteur dépend de la rue (sources/rues-lombric.json, relevé une fois : mille rues).
    1er janvier et 25 décembre décalés au lendemain."""
    f, an = parmi('Melun Val|Brie des Rivières|Fontainebleau|Moret|Grand Paris Sud'), AUJ.year; fin = dt.date(an, 12, 31); fetes = {dt.date(an, 1, 1), dt.date(an, 12, 25)}
    try: RUES = json.load(open('sources/rues-lombric.json'))
    except FileNotFoundError: RUES = {}
    def lignes(r, veg):
        l = [ligne(t, [d + JOUR if d in fetes else d for d in tous(j, None, dt.date(an, 1, 1), fin)], fin, rythme=7) for t in ('ordures', 'jaune') for j in r[t]]
        if veg: l.append(ligne('vegetaux', [d for d in tous(veg[0], None, dt.date(an, 1, 1), fin) if any(dt.date(an, b, a) <= d <= dt.date(an, y, x) for a, b, x, y in veg[1])], fin, suite=False))
        return l
    def une(c, u, sect):
        t = re.sub(r'\s+', ' ', ' '.join(lignes_de(page(u)))); r = None
        if 'Votre bac gris' not in t: return []  # collecte confiée à un autre syndicat
        r = regle_lombric(t)
        if not r: doute(S, f'{NOM[c]} {sect} : règle non comprise'); return []
        R, veg = r; noms = []
        for n, x in R.items():
            beau2 = n[:1].upper() + n[1:]
            s = (sect + (' : immeubles de plus de 10 logements' if n == 'immeubles' else f' : {n}' if n else '')) if sect else 'Immeubles de plus de 10 logements' if n == 'immeubles' else beau2 if n else 'Maisons et petits immeubles' if 'immeubles' in R else 'Cas général' if len(R) > 1 else ''
            poser(S, c, s, lignes(x, veg), u, NOM[c]); noms.append(s)
        return noms
    for i, n in re.findall(r'<option value="(\d+)"\s*>\s*([^<]+?)\s*</option>', page(U)):
        n = html.unescape(n); c = f(n.replace(' ', '-'))
        if not c: doute(S, f'{n} : commune inconnue'); continue
        R = RUES.get(n)
        if R:
            noms = {}
            for v in sorted(set(R.values())):
                m = re.search(r'secteur-(.+?)/?$', v); noms[v] = une(c, U + v + '/', 'Secteur ' + (m[1].replace('-', ' ') if m else 'bleu' if 'dammarie' in v else 'principal'))
            if RES.get(c, {}).get('secteurs'): RES[c]['rues'] = rues({re.sub(r'^(.+?) \((.+)\)$', lambda m: voie(f'{m[2]} {m[1]}'), r): noms[v] for r, v in R.items()}, RES[c]['secteurs'])
        else:
            v = json.loads(lire('https://www.lombric.com/ajax/rues.php?commune=' + i) or b'{}').get('url')
            if v: une(c, v, '')
VOIES = {'bd': 'Boulevard', 'bvd': 'Boulevard', 'av': 'Avenue', 'ave': 'Avenue', 'pl': 'Place', 'rte': 'Route', 'che': 'Chemin', 'chem': 'Chemin', 'ch': 'Chemin', 'imp': 'Impasse', 'all': 'Allée', 'ldt': '', 'lieu-dit': '', 'sq': 'Square', 'ven': 'Venelle', 'res': 'Résidence', 'r': 'Rue', 'crs': 'Cours', 'rpt': 'Rond-point', 'ham': 'Hameau', 'pas': 'Passage', 'rle': 'Ruelle', 'esp': 'Esplanade', 'sen': 'Sentier', 'qu': 'Quai'}
def voie(n):
    """« BD DE L'EUROPE » devient « Boulevard de l'Europe »."""
    m = re.sub(r'\s+', ' ', n.strip().lower()).split(' '); m[0] = VOIES.get(m[0], m[0]); petits = ('de', 'du', 'des', 'la', 'le', 'les', 'au', 'aux', 'et', 'en', 'sur', 'sous', 'ar', 'an')
    def g(x, i): return x if i and x in petits else x[:2] + g(x[2:], 0) if x[:2] in ("l'", "d'") and len(x) > 2 else '-'.join(y[:1].upper() + y[1:] for y in x.split('-'))
    return ' '.join(g(x, i) for i, x in enumerate([x for x in m if x]))
def brest(S='Brest métropole', U='https://brest.fr/gerer-mon-quotidien/dechets/la-collecte-des-dechets'):
    """Tournées adresse par adresse (licence ouverte). Une semaine sur deux, la métropole dit « semaine A » ou « B » sans donner de date en clair :
    l'appli connaît alors le jour, et l'habitant indique le bac de la semaine. Jour férié : la collecte glisse au lendemain, et la suite de la semaine avec."""
    champs = 'NOM_VOIE,COMMUNE,FREQUENCE,TEXTE,OM_TEXTE,SE_TEXTE,' + ','.join(f'{k}_{j}' for k in ('OM', 'SE') for j in ('L', 'MA', 'ME', 'J', 'V', 'S'))
    B = 'https://geo.brest-metropole.fr/arcgis/rest/services/public/GPB_ESP/MapServer/1412016/query?where=1%3D1&outFields=' + champs + '&returnDistinctValues=true&returnGeometry=false&orderByFields=COMMUNE,NOM_VOIE&f=json&resultOffset='
    A, k, an = [], 0, AUJ.year
    while True:
        r = json.loads(lire(B + str(k)) or b'{}')
        if 'features' not in r: doute(S, 'carte illisible'); return
        A += [x['attributes'] for x in r['features']]; k += 2000
        if not r.get('exceededTransferLimit'): break
    f, C2, fin = parmi('Brest Métropole'), collections.defaultdict(lambda: collections.defaultdict(list)), dt.date(an, 12, 31)
    N = ('L', 'MA', 'ME', 'J', 'V', 'S'); moment = lambda x: ' matin' if re.search('MATIN', x or '') else ' après-midi' if 'APRES' in (x or '') else ' soir' if 'SOIR' in (x or '') else ''
    for a in A:
        c = f((a['COMMUNE'] or '').strip().replace(' ', '-')); n = voie(a['NOM_VOIE'] or '')
        if not c or not n: continue
        o, e = [[i for i, j in enumerate(N) if a[f'{k}_{j}'] == 'OUI'] for k in ('OM', 'SE')]; fr = (a['FREQUENCE'] or '').replace(',', '.')
        if fr == 'C0.5' and len(o) == 1 and o == e and (m := re.search(r'ménagères en semaine ([AB])', a['TEXTE'] or '')): q = ('alt', o[0], moment(a['TEXTE']), m[1])
        elif fr in ('C1', 'C2') and o: q = ('fixe', tuple(o), moment(a['OM_TEXTE']), tuple(e), moment(a['SE_TEXTE']))
        elif 'apport volontaire' in (a['TEXTE'] or '') or not o: q = ('pav',)
        else: continue
        C2[c][n].append(q)
    liste = lambda l: ' et '.join(JOURS[i] for i in l)
    def titre(q):
        if q[0] == 'pav': return 'Points de collecte, pas de bac à sortir'
        if q[0] == 'alt': return f"{JOURS[q[1]].capitalize()}{q[2]}, une semaine sur deux ({q[3]})"
        return f"Ordures {liste(q[1])}{q[2]}" + (f", tri {liste(q[3])}{q[4]}" if q[3] else '')
    s = lambda t, j: ligne(t, reporter(tous(j, None, dt.date(an, 1, 1), fin)), fin, rythme=7)
    for c, R in C2.items():
        cas = sorted({q for v in R.values() for q in v}, key=lambda q: (q[0] == 'pav', str(q))); x = RES[c]; x['source'] = {'n': S, 'u': U}
        x['secteurs'] = list(dict.fromkeys(titre(q) for q in cas)); x['alternance'] = {titre(q): q[1] for q in cas if q[0] == 'alt'}; JOURNAL[S][0] += 1
        for q in cas:
            if q[0] == 'fixe': x['collectes'] += [{**l, 'secteur': titre(q)} for l in [s('ordures', j) for j in q[1]] + [s('jaune', j) for j in q[3]]]
        x['rues'] = rues({r: [titre(q) for q in v] for r, v in R.items()}, x['secteurs'])
def rues(R, secteurs):
    """Index des rues, en clair : [[nom, [numéros de secteur]]], trié."""
    l = collections.defaultdict(set)
    for r, v in R.items(): l[re.sub(r'\s+', ' ', r).strip()] |= {secteurs.index(x) for x in v}
    return [[r, sorted(v)] for r, v in sorted(((r, v) for r, v in l.items() if v), key=lambda x: plat(x[0]))]

def sna(S='Seine Normandie Agglomération', U='https://www.sna27.fr/'):
    """Un PDF par commune, une page par quartier dans les plus grandes : les jours en clair et le tableau des reports, qui sert de contrôle."""
    an, f, vus = AUJ.year, parmi('Seine Normandie'), set(); mois = [plat(m) for m in MOIS]
    def jours_de(t): return list(dict.fromkeys(JOURS.index(j) for j in re.findall('|'.join(JOURS), t.lower())))
    def une(p):
        t = p.extract_text() or ''
        if not re.search(rf'calendrier {an}', t, re.I) or 'COLLECTE LE' not in t: return None
        titre = re.sub(r'\s*/\s*(/\s*)*', ', ', ' / '.join(x.strip() for x in re.split(r'(?i)calendrier', t)[0].split('\n') if x.strip())).strip(', ')
        y = next(w['top'] for w in p.extract_words() if w['text'] == 'COLLECTE'); fin_ = next((w['top'] for w in p.extract_words() if w['text'] == 'TOUTES'), y + 80)
        g, d = [(p.crop((p.bbox[0] + a * p.width, y - 3, p.bbox[0] + b * p.width, fin_ - 1)).extract_text() or '') for a, b in ((0, .5), (.5, 1))]
        plus = re.search(r"(?is)D[‘’']AVRIL À OCTOBRE\s*:\s*COLLECTE\s*SUPPL[ÉE]MENTAIRE LE (\w+)", g); base = g[:plus.start()] if plus else g
        o, j = jours_de(base), jours_de(d)
        if not o or not j or (not plus and 'SUPPL' in (g + d).upper()): return None
        F, lus = [], []
        for l in t.split('\n'):
            m = re.match(r'(1er|\d\d?) (\w+) (?=/|Collecte maintenue|(?:lun|mar|mer|jeu|ven|sam) )(.*)', l)
            if not m or plat(m[2]) not in mois: continue
            F.append(dt.date(an, mois.index(plat(m[2])) + 1, int(m[1].replace('er', ''))))
            lus += [dt.date(an, mois.index(plat(b)) + 1, int(a.replace('er', ''))) for a, b in re.findall(r'(?:lun|mar|mer|jeu|ven|sam) (1er|\d\d?) (\w+)', m[3])]
        if len(F) < 4: return None
        glisse = lambda l: [x + JOUR if any(h.isocalendar()[:2] == x.isocalendar()[:2] and h <= x for h in F) else x for x in l]
        fin = dt.date(an, 12, 31); an1 = dt.date(an, 1, 1); R = [('ordures', k, glisse(tous(k, None, an1, fin))) for k in o] + [('jaune', k, glisse(tous(k, None, an1, fin))) for k in j]
        ete = glisse(tous(JOURS.index(plus[1].lower()), None, dt.date(an, 4, 1), dt.date(an, 10, 31))) if plus else []
        if set(lus) - {x for _, _, l in R for x in l} - set(ete) or not lus: return None  # un report du tableau que la règle ne donne pas
        L = [ligne(a, l, fin, rythme=7) for a, _, l in R]
        if plus: L.append(ligne('ordures', ete, fin, suite=False, note="Passage en plus, d'avril à octobre"))
        return titre, L
    for t, u in dict.fromkeys(liens(page(U), U)):
        if '/les-61-communes/' not in u or u in vus: continue
        vus.add(u); h = page(u); c = f(u.rstrip('/').split('/')[-1]); i = h.find('Jours de collecte')
        L = [v for v in dict.fromkeys(re.findall(r'href="([^"]+\.pdf)"', h[i:i + 2500])) if i > 0]
        if not c or not L: continue
        P = []
        for v in L:
            pdf = ouvrir(v)
            for p in pdf.pages if pdf else []:
                r = une(p)
                if r: P.append((r[0], r[1], 'collectif' in v.lower()))
                elif re.search('COLLECTE LE', p.extract_text() or ''): doute(S, f"{v.split('/')[-1]} : pas de calendrier {an} lisible")
        for titre, l, coll in P:
            q = [x for x in re.split(r', |(?<=EPTE) ', titre) if x and plat(x.replace('‘', "'")).replace(' ', '') != plat(NOM[c]).replace(' ', '') and f(x.replace(' ', '-')) != c]
            n = ', '.join(re.sub(r"(?<=[ '-])(D'|De|Du|Des|La|Le|Les|L'|En|Et|Sur|Sous)(?=[ -]|(?<=')[^ ])", lambda m: m[0].lower(), re.sub('[‘’]', "'", x).title()) for x in q) if len(P) > 1 else ''
            poser(S, c, ('Immeubles : ' if coll else '') + (n or ('Cas général' if len(P) > 1 else '')), l, u, NOM[c])
def fontainebleau(S='SMICTOM de la région de Fontainebleau', U='https://www.smictom-fontainebleau.fr/la-collecte/calendriers-de-collecte/'):
    """Un calendrier en pastilles de couleur par commune ; Fontainebleau en a quatre, un par zone. Les anciennes communes gardent le leur."""
    an, f = AUJ.year, parmi('Fontainebleau|Moret|Melun Val|Brie des Rivières|Gâtinais'); C4 = {'ordures': lambda r, v, b: 115 < r < 160 and v < 60 and b < 80, 'jaune': grilles.jaune, 'verre': lambda r, v, b: r < 60 and 120 < v < 170 and b < 100, 'vegetaux': lambda r, v, b: 205 < r < 230 and 185 < v < 208 and 170 < b < 195}
    FUSION = {'ecuelles': 'Écuelles', 'episy': 'Épisy', 'montarlot': 'Montarlot', 'moret-sur-loing': 'Moret', 'veneux-les-sablons': 'Veneux-les-Sablons'}
    def lire_page(p):
        c = grilles.cases(p, an, list(range(1, 13))) or grilles.cases(p, an, list(range(1, 13)), 1)
        if not c: return None
        im = grilles.dessin(p); R = collections.defaultdict(set)
        for d, x in c.items():
            for t, g in C4.items():
                if grilles.part(im, x, g) > (.09 if t == 'vegetaux' else .115): R[t].add(d)
        v = sorted(R.pop('verre', ())); l = lignes_lues(R, an)
        if l and v:
            if len(v) < 10 or not reguliere(v, 35): return None
            l.append(ligne('verre', v, dt.date(an, 12, 31)))
        return l
    def notes(l, t):
        """« Avant midi » et passages en plus : dits dans la légende, bac par bac."""
        for x in l:
            b = {'ordures': 'bordeaux', 'jaune': 'jaune', 'verre': 'vert', 'vegetaux': 'marron'}[x['type']]; m = re.search(rf'Bac {b}(.*?)(?=Bac (?:jaune|vert|marron) |POINTS D|$)', t, re.S); m = m[1] if m else ''; n = []
            if 'avant midi' in m: n.append('Sortir le bac avant midi')
            if k := re.search(r'Ramassage supplémentaire (le \w+)(?:\s+(en semaine \w+))?', m): n.append(f"Passage en plus {k[1]}{' ' + k[2] if k[2] else ''} dans certaines rues : voir le calendrier")
            if n: x['note'] = '. '.join(n)
        return l
    for u in dict.fromkeys(re.findall(r"<option value='([^']+)'", page(U))):
        n = u.rstrip('/').split('/')[-1]; c = f('Moret-Loing-et-Orvanne') if n in FUSION else f({'cely-en-biere': 'Cély', 'perthes-en-gatinais': 'Perthes'}.get(n, n)); L = []
        for v in dict.fromkeys(v for _, v in liens(page(u), u) if v.lower().endswith('.pdf') and 'glement' not in v and 'tri' not in v.lower().split('/')[-1][:10]):
            pdf = ouvrir(v); t = (pdf.pages[0].extract_text() or '') if pdf else ''
            if not re.search(rf'\b{an}\b', t[:60]): continue
            k = unquote(v.split('/')[-1]).lower()
            if n == 'fontainebleau' and len(pdf.pages) == 4:
                for p, x, s in ((2, 0, 'Hyper-centre'), (2, 1, 'Centre'), (3, 0, 'Habitat pavillonnaire'), (3, 1, 'Rues Saint-Louis, Magitot, Chapu, Fournel, Bouquet, Merwart, impasses Maire et de l’Aqueduc')):
                    q = pdf.pages[p]; q = q.crop((q.bbox[0] + x * q.width / 2, q.bbox[1], q.bbox[0] + (x + 1) * q.width / 2, q.bbox[3])); l = lire_page(q); h = (q.extract_text() or '')[:400]
                    if l and 'avant midi' in h:
                        for y in l: y['note'] = 'Sortir le bac avant midi'
                    L.append((s, l))
            else:
                w = pdf.pages[0]; leg = w.crop((w.bbox[0] + w.width * .48, w.bbox[1] + 60, w.bbox[0] + w.width * .745, w.bbox[3])).extract_text() or ''; l = lire_page(w)
                L.append(('Immeubles' if 'collectif' in k else 'Rues desservies par la mini-benne' if 'benne' in k else 'Hypercentre' if 'hyper' in k else 'Extra-muros' if 'extra' in k else 'Intra-muros' if 'intra' in k else '', l and notes(l, leg)))
        if not c: doute(S, f'{n} : commune inconnue'); continue
        for s, l in L:
            if not l: doute(S, f'{n} {s} : illisible'); continue
            s = (FUSION[n] + (f' : {s.lower()}' if s else '')) if n in FUSION else s or ('Cas général' if len(L) > 1 else '')
            poser(S, c, s, l, u, NOM[c])

# ---------- Calendriers republiés par les mairies ----------
def serie(jour, pas=7, du=None, annee=2027, sauf=()):
    a = dt.date(annee, 1, 1); d = dt.date.fromisoformat(du) if du else a + ((jour - a.weekday()) % 7) * JOUR; l = []
    assert d.weekday() == jour, (jour, du)
    while d.year == annee: l.append(d); d += pas * JOUR
    return [x for x in l if str(x) not in sauf]
def jours(l, jour=None):
    l = [dt.date.fromisoformat('2027-' + x) for x in l.split()]; assert jour is None or all(x.weekday() == jour for x in l), l; return l
LU, MA, ME, JE, VE = range(5)
def transcrits():
    """Affiches 2027 relues à l'œil sur les sites des mairies. À refaire chaque année ; sans effet ensuite."""
    if AUJ > dt.date(2027, 12, 31): return
    fin = dt.date(2027, 12, 31); CM, SY = 'Chartres Métropole', 'SICTOM Sud Yvelines'
    def p(s, nom, sect, u, **k):
        l = []
        for t, d in k.items():
            t, _, n = t.partition('_'); d = d if isinstance(d, tuple) else (d, 0)
            l.append(ligne(t, d[0], fin, rythme=d[1] or None, suite=bool(d[1])))
        assert code(nom), nom; poser(s, code(nom), sect, l, u, nom)
    h = lambda j, **k: (serie(j, **k), 7); q = lambda j, du, **k: (serie(j, 14, du), 14)
    # SICTOM Sud Yvelines
    p(SY, 'Gazeran', '', 'https://www.sictomsudyvelines.fr/date-des-collectes/', ordures=h(LU), jaune=q(ME, '2027-01-06'), verre=(serie(LU, 42, '2027-02-08'), 42))
    e = 'https://ville-epernon.fr/au-quotidien/proprete-et-dechets/'; v = (serie(ME, 42, '2027-01-20'), 42)
    p(SY, 'Épernon', 'Hors centre-ville', e, ordures=h(MA), jaune=q(JE, '2027-01-07'), verre=v)
    p(SY, 'Épernon', 'Centre-ville et grands collectifs', e, ordures=h(MA), ordures_2=([dt.date(2027, 1, 2)] + serie(VE)[1:], 7), jaune=h(JE), verre=v)
    r = 'https://rambouillet.fr/vie-pratique/espace-public/gestion-des-dechets/'; j1, j2 = q(ME, '2027-01-13'), q(ME, '2027-01-06'); va, vc, ve = [(serie(JE, 42, d), 42) for d in ('2027-01-21', '2027-01-07', '2027-02-04')]; v2 = q(VE, '2027-01-08'); ferie = ('2027-01-01', '2027-05-01', '2027-12-25')
    p(SY, 'Rambouillet', 'A : Bel Air, Racinay, Éveuses, Saint-Hubert', r, ordures=h(LU), jaune=j1, verre=va)
    p(SY, 'Rambouillet', 'B : Centre-ville', r, **{f'ordures_{n}': (([dt.date(2027, 1, 2)] if n == VE else []) + [d for d in serie(n) if str(d) not in ferie and not (n == 5 and str(d) == '2027-01-02')], 7) for n in range(6)}, **{f'jaune_{n}': (([dt.date(2027, 1, 2)] if n == VE else []) + serie(n, sauf=ferie), 7) for n in (MA, ME, JE, VE)}, verre=v2)
    p(SY, 'Rambouillet', 'C : Groussay', r, ordures=h(MA), jaune=j1, verre=vc)
    p(SY, 'Rambouillet', 'D : Grenonvilliers, Beausoleil', r, ordures=h(JE), jaune=j1, verre=vc)
    p(SY, 'Rambouillet', 'E : La Villeneuve, Champ de course, La Croisée des bois', r, ordures=h(JE), jaune=j2, verre=ve)
    p(SY, 'Rambouillet', 'F : La Clairière, Le Pâtis, Château Bazin', r, ordures=h(LU), jaune=j2, verre=(serie(MA, 42, '2027-01-19'), 42))
    p(SY, 'Rambouillet', "G : Zones d'activité et grands collectifs", r, ordures=h(MA), ordures_2=([dt.date(2027, 1, 2)] + serie(VE, sauf=ferie), 7), jaune=h(MA), verre=v2)
    p(SY, 'Rambouillet', 'H : La Louvière', r, ordures=h(JE), jaune=j1, verre=ve)
    # Chartres Métropole : nouvelle organisation au 4 janvier 2027, plus de report les jours fériés
    c = 'https://www.chartres.fr/dechets'; vl = jours('04-05 04-19 05-03 05-17 05-31 06-14 06-28 09-06 09-20 10-04 10-18 11-01 11-15 11-29', LU); vv = jours('04-02 04-16 04-30 05-14 05-28 06-11 06-25 09-03 09-17 10-01 10-15 10-29 11-12 11-26', VE)
    p(CM, 'Chartres', 'Quartiers équipés de bacs', c, ordures=h(JE), jaune=h(ME), vegetaux=vl, encombrants=jours('03-09 06-15 09-07 12-14', MA))
    p(CM, 'Chartres', 'Quartiers collectés en sacs', c, ordures=h(LU), ordures_2=h(JE), jaune=h(ME), vegetaux=vl, encombrants=jours('03-09 06-15 09-07 12-14', MA))
    p(CM, 'Chartres', 'Plateau de Rechèvres', c, ordures=h(LU), jaune=h(ME), vegetaux=vl, encombrants=jours('03-10 06-16 09-08 12-15', ME))
    p(CM, 'Chartres', 'Hypercentre et Basse-ville', c, jaune=h(ME), vegetaux=vv, encombrants=jours('03-10 06-16 09-08 12-15', ME))
    p(CM, 'Lucé', 'Secteurs équipés de bacs', 'https://www.xn--luc-dma.fr/actualites/dechets-ce-qui-change-a-luce-en-janvier-2027/', ordures=h(VE, du='2027-01-08'), jaune=h(MA), encombrants=jours('03-24 06-30 09-22 12-29', ME))
    p(CM, 'Maintenon', '', 'https://www.maintenon.fr/changements-collecte-dechets-2027-_l_FR_r_81_a_2061.html', ordures=h(LU), ordures_2=h(JE), jaune=(jours('01-08') + serie(VE, 14, '2027-01-15'), 14))
    p(CM, 'Nogent-le-Phaye', '', 'https://www.nogent-le-phaye.com/evolution-des-jours-de-collecte-a-partir-du-4-janvier-2027/', ordures=h(VE, du='2027-01-08'), jaune=q(MA, '2027-01-12'))
    p(CM, 'Amilly', '', 'https://www.chartres-metropole.fr/dechets/collectes', ordures=h(ME), jaune=q(MA, '2027-01-05'))
    p(CM, 'Thivars', '', 'https://app.panneaupocket.com/ville/845760970-thivars-28630', ordures=h(ME), jaune=q(VE, '2027-01-15'), encombrants=jours('05-10', LU))
    # Pont-Audemer : livret arrêté au 31 août 2027, la suite est donnée « à confirmer »
    U, aout = 'https://www.precoval.fr/calendrier-de-collecte-2027-ccpavr/', dt.date(2027, 8, 31); pa = lambda t, l, r: ligne(t, [d for d in l if d <= aout], aout, rythme=r)
    v9 = [dt.date(2027, 1, 2)] + serie(VE)[1:]
    for n, j, du, rues_ in ((1, LU, '01-11', ''), (2, LU, '01-04', ''), (3, MA, '01-12', ' (route de Condé, Saint-Paul)'), (4, MA, '01-05', ' (côte de la Justice, le Gibet)'), (5, ME, '01-13', ' (Saint-Germain-Village)'), (6, ME, '01-06', ''), (7, JE, '01-07', ''), (8, JE, '01-14', ' (Doult-Vitran)')):
        poser('PRÉCOVAL', code('Pont-Audemer'), f'Secteur {n}{rues_}', [pa('ordures', serie(j, sauf=('2027-03-29',)), 7), pa('jaune', serie(j, 14, '2027-' + du), 14)], U, 'Pont-Audemer')
    poser('PRÉCOVAL', code('Pont-Audemer'), 'Secteur 9 (côte de la Lorie)', [pa('ordures', v9, 7), pa('jaune', [dt.date(2027, 1, 2)] + serie(VE, 14, '2027-01-15'), 14)], U, 'Pont-Audemer')
    poser('PRÉCOVAL', code('Pont-Audemer'), 'Secteur 11 (hypercentre)', [pa('ordures', serie(LU), 7), pa('ordures', serie(JE), 7), pa('jaune', serie(JE), 7)], U, 'Pont-Audemer')
    # Cœur d'Yvelines : tous les jeudis, sauf le 1er mai (un samedi)
    p("Communauté de communes Cœur d'Yvelines", 'Galluis', '', 'https://galluis.fr/wp-content/uploads/2026/12/GALLUIS-dechet.pdf', ordures=h(JE), jaune=h(JE), vegetaux=[d for d in serie(ME) if '2027-03-22' <= str(d) <= '2027-12-03' and not '2027-07-05' <= str(d) <= '2027-08-27'] + jours('07-14 07-28 08-11 08-25', ME))

QUOI = re.compile(r'(?i)collecte|d[ée]chet|poubelle|ordure|sictom|ramassage|\btri\b'); PASQUOI = re.compile(r'(?i)sanguin|don du sang|v[êe]tement|taxe|t[ée]l[ée]thon|banque alimentaire|sapin')
def regle_chartres(texte):
    """« À PARTIR DU 4 janvier 2027 / Ordures ménagères : jeudi après-midi / Emballages : mardi │ semaine impaire / Encombrants : lundi 15 mars 2027 »."""
    t = re.sub(r'\s+', ' ', sansaccent(texte)); m = re.search(r'a (?:partir|compter) du (?:lundi )?4 janvier 2027', t)
    if not m: return None
    t = t[m.end():]; k = re.search(r"jusqu.au (?:lundi )?4 janvier|avant le (?:lundi )?4 janvier", t); t = t[:k.start()] if k else t[:900]
    J = NOM_DU_JOUR
    o = re.search(rf'ordures menageres ?(?:residuelles)? ?:? ?((?:{J})(?: (?:matin|apres-midi))?(?: et (?:le )?(?:{J}))?)', t); e = re.search(rf'emballages[^:]{{0,40}}:? ?({J})(.{{0,45}})', t)
    if e: suite = re.split(r'sortie|encombrants|vegetaux|verre', e[2])[0]; sem = re.search(r'semaines? (im)?paires?', suite)
    if not o or not e or (not sem and re.search(r'deux|quinz|15|mois|semaine|pair', suite)) or re.search(NOM_DU_JOUR, suite) or re.search(r'secteur|quartier|hameau|zone', t[:max(o.end(), e.end())]): return None
    l = [ligne('ordures', serie(JOURS.index(j)), dt.date(2027, 12, 31), rythme=7) for j in re.findall(J, o[1])]
    j = JOURS.index(e[1]); pair = sem and not sem[1]; d = [x for x in serie(j) if x >= dt.date(2027, 1, 4) and (not sem or (x.isocalendar()[1] % 2 == 0) == pair)]
    l.append(ligne('jaune', d, dt.date(2027, 12, 31), rythme=14 if sem else 7))
    x = re.search(r'encombrants ?:? ?(.{0,160}?)(?:sortie|dechets|$)', t); enc = []
    for q in re.finditer(rf'({J}) (\d{{1,2}}) ({"|".join(MOIS)})', x[1] if x else ''):
        y = dt.date(2027, MOIS.index(q[3]) + 1, int(q[2]))
        if JOURS[y.weekday()] != q[1]: return None
        enc.append(y)
    if enc: l.append(ligne('encombrants', enc, dt.date(2027, 12, 31), suite=False))
    return l
def mairies():
    """Le site du collecteur est fermé aux robots ou en retard : les mairies republient souvent son calendrier."""
    epci = {c: x.get('epci') for c, x in json.load(open('sources/rubriques.json'))['communes'].items()}
    def genre(c): n = (LIENS_COMMUNES.get(c) or LIENS.get(epci.get(c)) or ('',))[0]; return n if n in ('Chartres Métropole', 'SICTOM Sud Yvelines') else ''
    deja = lambda c: any(max(y['dates'] or ['']) >= '2027-06' for y in RES[c]['collectes']) if c in RES else False
    def une(c):
        S, vus, trouve = genre(c['code']), set(), []
        try: f = json.load(open(f"v1/c/{c['code']}.json"))['contenus'].get('rubriques', {})
        except Exception: f = {}
        try: a = [(x['t'], x['u']) for x in json.load(open(f"v1/actus/{c['code']}.json"))['actus']]
        except Exception: a = []
        bon = lambda t, u: u.startswith('http') and QUOI.search(t + ' ' + u.split('/', 3)[-1]) and not PASQUOI.search(t + u) and not re.search(r'(?i)facebook|twitter|linkedin|whatsapp|tumblr|sictomregion|sitreva|chartres-metropole|\.(jpe?g|png|docx?|zip|webp)$', u) and not re.search(r'(?<!\d)20(1\d|2[0-6])(?!\d)', t + u.split('/')[-1])
        note = lambda x: ('2027' in x[0] + x[1]) * 4 + bool(re.search('(?i)calendrier|jour', x[0] + x[1])) * 2 - x[2]
        h = page(c['site']); file = [(t, u.split('#')[0], 0) for t, u in liens(h, c['site']) + a + [(x['nom'], x['url']) for r in f.values() for x in r.get('liens', []) + r.get('docs', [])] if bon(t, u)]
        while file and len(vus) < 14:
            file.sort(key=lambda x: -note(x)); t, u, n = file.pop(0)
            if u in vus: continue
            vus.add(u); b = lire(u)
            if not b: continue
            if b.startswith(b'%PDF'):
                if len(b) > 12e6: continue
                try: pdf = pdfplumber.open(io.BytesIO(b)); x = ''.join(q['text'] for q in pdf.pages[0].chars)
                except Exception: continue
                if S.startswith('SICTOM') and '01/01/2027' in x: return ('sy', pdf, u)
                l = regle_chartres(pdf.pages[0].extract_text() or '') if S.startswith('Chartres') else None
                trouve.append((t, u, len(x))); l or not x.strip() and trouve.append('image')
            else:
                x = b.decode('utf8', 'ignore'); l = regle_chartres(' '.join(lignes_de(x))) if S.startswith('Chartres') else None
                if n < 2: file += [(t2, u2.split('#')[0], n + 1) for t2, u2 in liens(x, u) if bon(t2, u2)][:25]
                # « Calendrier 2027 : Télécharger » : ni le texte ni l'adresse du PDF ne parlent de déchets.
                if '2027' in x: file += [('2027 ' + t2, u2, n + 1) for t2, u2 in liens(x, u) if re.search(r'(?i)\.pdf|/download', u2) and not re.search(r'(?<!\d)20(1\d|2[0-6])(?!\d)', t2 + u2.split('/')[-1])][:8]
            if l: return ('cm', l, u)
        return ('', trouve, len(vus))
    liste = [c for c in COMMUNES if genre(c['code']) and c.get('site') and not deja(c['code'])]
    def sure(c):
        try: return une(c)
        except Exception as e: return ('', [repr(e)[:120]], 0)
    with ThreadPoolExecutor(12) as t:
        for c, (g, x, u) in zip(liste, t.map(sure, liste)):
            if g == 'sy':
                n = JOURNAL['SICTOM Sud Yvelines'][0]; affiche_sudyvelines(x, c['nom'], u, c['code']); print('@M', c['nom'], 'affiche', JOURNAL['SICTOM Sud Yvelines'][0] > n, u)
            elif g == 'cm': poser('Chartres Métropole', c['code'], '', x, u, c['nom']); print('@M', c['nom'], [(y['type'], y['dates'][:2], y['intervalle']) for y in x], u)
            else: print('@M', c['nom'], '-', u, x[:3])

# À défaut de calendrier lisible, le lien vers celui du collecteur : souvent, il faut y donner son adresse.
LIENS = {
    'CA Agglo du Pays de Dreux': ('Agglo du Pays de Dreux', 'https://www.dreux-agglomeration.fr/au-quotidien/gerer-les-dechets/collectes-des-dechets-et-consignes-de-tri/'),
    'CU Grand Paris Seine et Oise': ('Grand Paris Seine et Oise', 'https://gpseo.fr/collecte-dechets'),
    'CA Chartres Métropole': ('Chartres Métropole', 'https://www.chartres-metropole.fr/dechets/collectes'),
    "CC Coeur d'Yvelines": ("Communauté de communes Cœur d'Yvelines", 'https://www.coeur-yvelines.fr/environnement/calendriers-de-collecte-des-dechets/'),
    'CA Saint Germain Boucles de Seine': ('Saint-Germain Boucles de Seine', 'https://www.casgbs.fr/'),
    'CA Versailles Grand Parc (CAVGP)': ('Versailles Grand Parc', 'https://www.versaillesgrandparc.fr/169/au-quotidien-services-et-vie-pratique/gestion-des-dechets-collecte-tri-et-valorisation.htm'),
    'CC Entre Beauce et Perche': ('SICTOM Brou, Bonneval, Illiers-Combray', 'https://sictombbi.fr/'),
    'CC du Bonnevalais': ('SICTOM Brou, Bonneval, Illiers-Combray', 'https://sictombbi.fr/'),
    'CA de Saint Quentin en Yvelines': ('Saint-Quentin-en-Yvelines', 'https://saint-quentin-en-yvelines.fr/vivre-ici/dechets/calendriers-de-collectes/'),
    'CC Gally Mauldre': ('Communauté de communes Gally Mauldre', 'https://cc-gallymauldre.fr/article/collecte-des-dechets'),
    'CC du Grand Châteaudun': ('SICTOM de Châteaudun', 'https://sictom-chateaudun.com/calendrier-de-collecte'),
    'Brest Métropole': ('Brest métropole', 'https://brest.fr/gerer-mon-quotidien/dechets/'),
    'CA Quimper Bretagne Occidentale': ('Quimper Bretagne Occidentale', 'https://www.quimper-bretagne-occidentale.bzh/130-la-collecte-des-dechets.htm'),
    'CC du Pays Fouesnantais': ('Communauté de communes du Pays Fouesnantais', 'https://www.cc-paysfouesnantais.fr/collecte-des-dechets/'),
    'CC du Pays Bigouden Sud': ('Communauté de communes du Pays Bigouden Sud', 'https://www.ccpbs.fr/rubrique-services/dechets-gestion-des-dechets/la-collecte/informations-pratiques/'),
    "CC du Pays d'Iroise": ("Communauté de communes du Pays d'Iroise", 'https://www.pays-iroise.bzh/mon-quotidien/dechets/collecte-des-dechets-et-consignes-de-tri/'),
    'CA Quimperlé Communauté': ('Quimperlé Communauté', 'https://www.quimperle-communaute.bzh/vivre-ici/environnement/la-gestion-des-dechets/les-collectes-de-dechets/'),
    'CC Pleyben-Châteaulin-Porzay': ('Communauté de communes Pleyben-Châteaulin-Porzay', 'https://www.ccpcp.bzh/environnement/service-dechets/carte-interactive-de-la-collecte-des-dechets/'),
    'CC Douarnenez Communauté': ('Douarnenez Communauté', 'https://www.douarnenez-communaute.fr/dechets-et-proprete/dechets/sacs-collectes-et-bornes/'),
    'CA Morlaix Communauté': ('Morlaix Communauté', 'https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/dechets'),
    'CA Evreux Portes de Normandie': ('Évreux Portes de Normandie', 'https://www.evreuxportesdenormandie.fr/les-services-et-equipements/environnement/prevention-et-gestion-des-dechets/faire-collecter-mes-dechets/collecte-en-porte-a-porte/'),
    'CA Seine-Eure': ('Agglomération Seine-Eure', 'https://www.agglo-seine-eure.fr/calendriers-collectes/'),
    'CA Rambouillet Territoires': ('SICTOM Sud Yvelines', 'https://www.sictomsudyvelines.fr/date-des-collectes/'),
}
LIENS_COMMUNES = {**{c: ('SIOM de la Vallée de Chevreuse', 'https://www.siom.fr/infos-pratiques/jours-et-points-de-collecte/') for c in ('78160', '78575')},
    '28140': LIENS['CA Rambouillet Territoires'], '78397': LIENS['CA Rambouillet Territoires'], **{c: LIENS['CC du Bonnevalais'] for c in ('28061', '28123', '28182', '28398', '28424')}}

def intercommunalites():
    """À défaut de lien vers le calendrier : l'intercommunalité, compétente pour les déchets, et son site (annuaire de service-public.fr)."""
    F = 'sources/epci.json'; D = json.load(open(F)) if os.path.exists(F) else {'date': '', 'communes': {}, 'epci': {}}
    if D['date'] >= str(AUJ - 30 * JOUR) and all(c in D['communes'] for c in NOM): return D
    lire = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}), timeout=60).read())
    try:
        C, E = {}, {}
        for d in json.load(open('zone.json'))['departements']:
            for x in lire(f'https://geo.api.gouv.fr/departements/{d}/communes?fields=code,codeEpci'): C[x['code']] = x.get('codeEpci') or ''
        for i in sorted(set(C.values()) - {''}):
            q = urllib.parse.urlencode({'where': f'siren="{i}"', 'select': 'nom,site_internet,pivot', 'limit': '20'})
            l = [(x['nom'], json.loads(x['site_internet'] or '[]')) for x in lire('https://api-lannuaire.service-public.gouv.fr/api/explore/v2.1/catalog/datasets/api-lannuaire-administration/records?' + q)['results']]
            l = [(n, s[0]['valeur']) for n, s in l if s and s[0].get('valeur', '').startswith('http') and re.search(r'communaut|agglom|m[ée]tropole|interco', n, re.I)]
            if l: n, u = min(l, key=lambda x: len(x[0])); E[i] = {'n': re.sub(r'\s+-\s+', ' ', n), 'u': u}
        print('@ Intercommunalités', len(E), 'avec site sur', len(set(C.values()) - {''}), [x['n'] for x in E.values()][:60]); D = {'date': str(AUJ), 'communes': C, 'epci': E}
        json.dump(D, open(F, 'w'), ensure_ascii=False, separators=(',', ':'))
    except Exception as e: print('@ ECHEC intercommunalités', repr(e)[:150])
    return D
SOURCES = ['transcrits', 'mairies', 'courville', 'portes', 'chateaudun', 'nogent', 'artenay', 'houdan', 'sudyvelines', 'coeuryvelines', 'saintquentin', 'ccpif', 'evreux', 'seineeure', 'sirmotom', 'geeode', 'hautleon', 'landerneau', 'crozon', 'precoval', 'covaltri', 'sudeure', 'sna', 'fontainebleau', 'morlaix', 'iroise', 'lesneven', 'chateaulin', 'brest', 'lombric']
AFFICHES = json.load(open('sources/calendriers.json'))
def publier():
    os.makedirs('v1/collectes', exist_ok=True)
    epci = {c: x.get('epci') for c, x in json.load(open('sources/rubriques.json'))['communes'].items()}
    avant = {}; INTER = intercommunalites()
    for c in NOM:
        try: avant[c] = json.load(open(f'v1/collectes/{c}.json'))
        except FileNotFoundError: pass
    # Un collecteur dont la page a changé ou ne répond pas : ses communes gardent leur dernier calendrier.
    combien = lambda d: collections.Counter(x['source']['n'] for x in d.values() if x['collectes'] or x.get('alternance'))
    neuf, vieux = combien(RES), combien(avant); pannes = {s for s, n in vieux.items() if neuf[s] < n * 0.7}
    if pannes: print('@ GARDE', ', '.join(pannes))
    for c in NOM:
        x = RES.get(c); f = f'v1/collectes/{c}.json'
        if (avant.get(c, {}).get('collectes') or avant.get(c, {}).get('alternance')) and avant[c]['source']['n'] in pannes: x = avant[c]
        # En décembre, un collecteur remplace souvent son calendrier par celui de l'année suivante : on garde les dernières dates de l'ancien.
        elif x and x['collectes'] and avant.get(c, {}).get('source', {}).get('n') == x['source']['n']:
            for y in x['collectes']:
                debut = min(y['dates'] or [y['debut']])
                for z in avant[c]['collectes']:
                    if (z['type'], z['secteur']) == (y['type'], y['secteur']) and y['type'] in ('ordures', 'jaune', 'verre') and debut > str(AUJ):
                        y['dates'] = sorted({*y['dates'], *[d for d in z['dates'] if str(AUJ - 7 * JOUR) <= d < debut and d <= z['confirmeJusque']]})
        # Trop vieux pour être prolongé : mieux vaut le lien seul.
        if x and max((y['confirmeJusque'] for y in x['collectes']), default='9') < str(AUJ - 60 * JOUR): x = {'source': x['source'], 'secteurs': [], 'collectes': []}
        if not x:
            n = LIENS_COMMUNES.get(c) or LIENS.get(epci.get(c)); e = INTER['epci'].get(INTER['communes'].get(c)) if not n else None
            if e: n = (e['n'], e['u'])
            if not n:
                if c in avant: os.remove(f)
                continue
            x = {'source': {'n': n[0], 'u': n[1], **({'e': 1} if e else {})}, 'secteurs': [], 'collectes': []}
        if x['collectes']: x['secteurs'] = [*[s for s in x['secteurs'] if s not in AUTRES_SECTEURS.get(c, [])], *AUTRES_SECTEURS.get(c, [])]
        # Affiche recopiée à la main : elle fait foi tant que le collecteur n'a pas publié une période au moins aussi longue.
        main = AFFICHES.get(c)
        for y in x['collectes'] if main else []:
            if y['secteur'] or y['type'] not in main['dates'] or y['confirmeJusque'] >= main['au']: continue
            l = [d for d in y['dates'] if d < main['du']] + [d for d in main['dates'][y['type']] if d >= str(AUJ - 7 * JOUR)]
            prevu, pas = dt.date.fromisoformat(y['debut']), y['intervalle'] * JOUR
            if pas and any((dt.date.fromisoformat(d) - prevu) % pas for d in main['dates'][y['type']]): print('@ AFFICHE', NOM[c], y['type'], "ne suit pas le rythme de l'année passée")
            y.update(dates=l, confirmeJusque=main['au'], debut=str(dt.date.fromisoformat(main['dates'][y['type']][-1]) + pas))
        x['collectes'] = [{'id': f"{y['type']}{i}", **{k: v for k, v in y.items() if k != 'id'}} for i, y in enumerate(sorted(x['collectes'], key=lambda y: (x['secteurs'].index(y['secteur']) if y['secteur'] else 0, y['type'], y['debut'])))]
        open(f, 'w').write(json.dumps(x, ensure_ascii=False, separators=(',', ':')) + '\n')

if __name__ == '__main__':
    for f in sys.argv[1:] or SOURCES:
        try: globals()[f]()
        except Exception as e: print('@ ECHEC', f, e); traceback.print_exc()
    for s, (n, l) in JOURNAL.items():
        print(f'@ {s} : {n} calendriers, {len(l)} écartés')
        for x in l: print('@    ', x[:230])
    publier()
    print('@ Communes avec calendrier', len([c for c, r in RES.items() if r['collectes']]), '; fichiers', len(os.listdir('v1/collectes')))
