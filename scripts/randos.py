"""Randonnées et promenades : OpenStreetMap (tracés), DATAtourisme, Département d'Eure-et-Loir. Altitudes : IGN.
Écrit v1/randos.json (liste) et v1/randos/<id>.json (tracé, étapes). Les sites qui réservent leurs droits (parcs naturels, Visorando,
FFRandonnée…) ne sont pas recopiés : l'appli y renvoie par un lien. Les tracés suspendus par le Département ne sont pas repris."""
import collections, csv, datetime, html, io, json, math, os, re, shutil, subprocess, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
csv.field_size_limit(10**9)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
COMMUNES = json.load(open('v1/index.json'))['communes'] # code, nom, cp, lon, lat
BBOX = (min(c[4] for c in COMMUNES) - .12, min(c[3] for c in COMMUNES) - .18, max(c[4] for c in COMMUNES) + .12, max(c[3] for c in COMMUNES) + .18)
MARGE = 12 # km autour des communes couvertes

def lire(u, data=None, t=240, essais=3):
    for i in range(essais):
        try: return urllib.request.urlopen(urllib.request.Request(u, data=data, headers={**UA, **({'Content-Type': 'application/json'} if data and data[:1] == b'{' else {})}), timeout=t).read()
        except Exception as e:
            print('!', u[:80], repr(e)[:120], flush=True); time.sleep(15 * (i + 1))
    return None
def plat(s): return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()).strip()
def km(a, b): # lon, lat
    x = (a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)); return 111.2 * math.hypot(x, a[1] - b[1])
def proche(p): return min(((km(p, (c[3], c[4])), c) for c in COMMUNES), key=lambda x: x[0])
def niveau(l, d): return 1 if l <= 5 and d <= 80 else 2 if l <= 10 and d <= 200 else 3 if l <= 17 and d <= 400 else 4
NIVEAUX = {'tres facile': 1, 'facile': 2, 'moyen': 3, 'moyenne': 3, 'difficile': 4, 'tres difficile': 4}
def texte(s, n=600):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', (s or '').replace('|', ' '))); s = ' '.join(s.split())
    if len(s) <= n: return s
    c = s[:n]; i = max(c.rfind('. '), c.rfind('! ')); return c[:i + 1] if i > n / 3 else c.rsplit(' ', 1)[0] + '…'
def overpass(q):
    A, B, C = 'https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'
    for s in (A, B, C, A, B, C, A, B):
        b = lire(s, urllib.parse.urlencode({'data': q}).encode(), 300, 1)
        if b and b[:1] == b'{':
            x = json.loads(b)
            if not x.get('remark'): return x['elements']
            print('! Overpass', x['remark'][:150])
        time.sleep(45)
    sys.exit('OpenStreetMap injoignable : les fichiers précédents sont conservés.')

# --- 1. OpenStreetMap ---------------------------------------------------------------------------------------------
Z = ','.join(f'{x:.3f}' for x in BBOX)
def simplifier(l, tol): # Douglas-Peucker, tolérance en mètres
    if len(l) < 3: return l
    k = math.cos(math.radians(l[0][1])); garde = {0, len(l) - 1}; pile = [(0, len(l) - 1)]
    P = [(x * 111200 * k, y * 111200) for x, y in l]
    while pile:
        a, b = pile.pop(); (ax, ay), (bx, by) = P[a], P[b]; n = math.hypot(bx - ax, by - ay); m = 0; mi = 0
        for i in range(a + 1, b):
            x, y = P[i]; t = 0 if not n else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / n / n))
            d = math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))
            if d > m: m, mi = d, i
        if m > tol: garde.add(mi); pile += [(a, mi), (mi, b)]
    return [l[i] for i in sorted(garde)]
def enchainer(ways):
    """Met les chemins bout à bout. Rend les morceaux continus."""
    reste = [w[:] for w in ways if len(w) > 1]; morceaux = []
    while reste:
        c = reste.pop(0)
        while True:
            for i, w in enumerate(reste):
                if w[0] == c[-1]: c += w[1:]
                elif w[-1] == c[-1]: c += w[::-1][1:]
                elif w[-1] == c[0]: c = w[:-1] + c
                elif w[0] == c[0]: c = w[::-1][:-1] + c
                else: continue
                reste.pop(i); break
            else: break
        morceaux.append(c)
    return morceaux
longueur = lambda l: sum(km(a, b) for a, b in zip(l, l[1:]))
def denivele(morceaux):
    pts, coupes = [], []
    for l in morceaux:
        d = 0; n = [l[0]]
        for a, b in zip(l, l[1:]):
            d += km(a, b)
            if d >= .05: n.append(b); d = 0
        coupes.append(len(n)); pts += n
    z = []
    for i in range(0, len(pts), 2000):
        p = pts[i:i + 2000]
        b = lire('https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json', json.dumps({'lon': '|'.join(f'{x[0]:.6f}' for x in p), 'lat': '|'.join(f'{x[1]:.6f}' for x in p), 'resource': 'ign_rge_alti_wld', 'delimiter': '|', 'indent': 'false', 'measures': 'false', 'zonly': 'true'}).encode(), 60)
        if not b: return None
        z += json.loads(b)['elevations']; time.sleep(.25)
    if len(z) != len(pts) or min(z) < -50: return None
    total = 0; i = 0
    for n in coupes:
        s = z[i:i + n]; i += n; s = [sum(s[max(0, j - 1):j + 2]) / len(s[max(0, j - 1):j + 2]) for j in range(len(s))]
        bas = s[0]
        for v in s: # on ne compte que les montées d'au moins 4 m, pour ne pas additionner le bruit
            if v > bas + 4: total += v - bas; bas = v
            elif v < bas: bas = v
    return round(total)
rel = overpass(f'[out:json][timeout:280][bbox:{Z}];relation[type=route][route~"^(hiking|foot|walking)$"];out geom qt;')
print('@ OpenStreetMap', len(rel), 'itinéraires dans la zone')
R, details, motifs = [], {}, collections.Counter()
SAUTER = re.compile(r'\b(acces|liaison|variante)\b')
for r in rel:
    t = r['tags']; nom = ' '.join((t.get('name') or '').split()); ref = (t.get('ref') or '').strip()
    if t.get('state') in ('proposed', 'disused') or t.get('access') in ('no', 'private'): motifs['fermé'] += 1; continue
    ways = [[(round(p['lon'], 6), round(p['lat'], 6)) for p in m['geometry'] if p] for m in r.get('members', []) if m['type'] == 'way' and m.get('geometry') and m.get('role', '') in ('', 'main', 'forward', 'backward')]
    ways = [w for w in ways if len(w) > 1]
    if not ways: motifs['sans tracé'] += 1; continue
    M = enchainer(ways); L = sum(map(longueur, M)); grand = t.get('network') in ('nwn', 'iwn', 'rwn') or L > 45
    if grand and (SAUTER.search(plat(nom)) or (not ref and plat(t.get('from', '')).startswith('gare'))): motifs['accès ou variante'] += 1; continue
    if L < .8: motifs['trop court'] += 1; continue
    P = [p for l in M for p in l]; boucle = len(M) == 1 and km(M[0][0], M[0][-1]) < .15
    d, c = min((proche(p) for p in P[::max(1, len(P) // 60)]), key=lambda x: x[0])
    if d > MARGE: motifs['hors zone'] += 1; continue
    dep = min(P, key=lambda p: km(p, (c[3], c[4]))) if boucle or grand or len(M) > 1 else M[0][0]
    com = c if boucle or grand else proche(dep)[1]
    if re.fullmatch(r'(PR ?)?\d+[a-z]?|PR', nom or ref or '-', re.I): n = re.sub(r'\D', '', nom or ref); nom = f'Circuit {com[1]}' + (f' (PR {n})' if n else '')
    if grand:
        base = re.sub(r'^GR®?\s*', 'GR ', ref); trajet = f"{t['from']} – {t['to']}" if t.get('from') and t.get('to') else ''
        if not nom: nom = trajet
        if not (nom or base): motifs['sans nom'] += 1; continue
        if not base.startswith('GR'): base = ''
        nom = nom[:1].upper() + nom[1:]
        if not (nom or base): continue
        if base and plat(base) not in plat(nom): nom = f'{base} : {nom}' if nom else base
    elif not nom:
        if t.get('from') and t.get('to') and t['from'] != t['to']: nom = f"{t['from']} – {t['to']}"
        elif boucle and L >= 2: nom = f'Boucle balisée de {com[1]}'
        else: motifs['sans nom'] += 1; continue
    try: annonce = float(t.get('distance', '').replace('km', '').replace(',', '.').strip())
    except ValueError: annonce = 0
    trous = len(M) - 1
    if not grand and annonce and L < .6 * annonce: motifs['tracé incomplet'] += 1; continue
    x = {'i': f"o{r['id']}", 'n': nom[:110], 'c': com[1], 'p': [round(dep[0], 5), round(dep[1], 5)], 's': 'osm', 't': 1}
    if grand:
        x['g'] = 1; pas = [M[0][0]]; d = 0
        for l in M:
            for a, b in zip(l, l[1:]):
                d += km(a, b)
                if d >= 2.5: pas.append(b); d = 0
        x['v'] = [[round(a, 3), round(b, 3)] for a, b in pas if BBOX[0] < b < BBOX[2] and BBOX[1] < a < BBOX[3]]
        if not x['v']: continue
    else:
        x['l'] = round(annonce if annonce and .75 < L / annonce < 1.35 else L, 1)
        h = denivele(M)
        if h is not None: x['h'] = h
        x['d'] = niveau(x['l'], h or 0); x['e'] = 1
        if boucle or t.get('roundtrip') == 'yes': x['b'] = 1
    u = t.get('website') or t.get('url') or ''
    if u.startswith('http'): x['u'] = u
    o = texte(t.get('description:fr') or t.get('description') or '')
    if len(o) > 40: x['o'] = o
    details[x['i']] = {'trace': [[[round(a, 5), round(b, 5)] for a, b in simplifier(l, 60 if grand else 8)] for l in M if not grand or longueur(l) > .3]}
    R.append(x)
print('@ OSM gardés', len(R), 'dont grands itinéraires', sum('g' in x for x in R), 'écartés', dict(motifs))

DIT = re.compile(r'(?:circuit|boucle|parcours|itineraire|itinéraire|balade|randonnée|sentier|promenade|longueur|distance)[^.!?]{0,40}?(\d{1,2}(?:[.,]\d)?) ?km|^(\d{1,2}(?:[.,]\d)?) ?km', re.I)
def dites(o): return [float((a or b).replace(',', '.')) for a, b in DIT.findall(o)]

# --- 2. DATAtourisme ----------------------------------------------------------------------------------------------
DT = []
jeu = next(d for d in json.loads(lire('https://www.data.gouv.fr/api/1/datasets/?q=datatourisme&page_size=10'))['data'] if (d.get('organization') or {}).get('name') == 'ADN Tourisme')
fichier = {r['title']: r for r in jeu['resources']}
for x in csv.DictReader(io.StringIO(lire(fichier['datatourisme-tour.csv']['url'], t=600).decode('utf8'))):
    k = set(c.rsplit('#', 1)[-1].rsplit('/', 1)[-1] for c in x['Categories_de_POI'].split('|'))
    if not k & {'WalkingTour', 'EducationalTrail'} or k & {'Store', 'Rental', 'TouristInformationCenter', 'ServiceProvider', 'FluvialTour'}: continue
    try: p = (float(x['Longitude']), float(x['Latitude']))
    except ValueError: continue
    if not (BBOX[1] < p[0] < BBOX[3] and BBOX[0] < p[1] < BBOX[2]) or proche(p)[0] > MARGE: continue
    x['p'] = p; x['k'] = k; DT.append(x)
print('@ DATAtourisme', len(DT), collections.Counter(x['Createur_de_la_donnee'] for x in DT).most_common(12))
# Longueur et durée ne figurent que dans le fichier complet (2 Go compressés) : on ne garde que les lignes utiles.
props = collections.defaultdict(dict); GPX = {}
def fichiers_gpx():
    """Tracés joints aux fiches : on remonte du fichier .gpx ou .kml jusqu'au parcours."""
    def chercher(motif, fixe=False):
        if fixe: open('/tmp/motifs', 'w').write('\n'.join(motif))
        p = subprocess.Popen('unzip -p /tmp/dt.zip | LC_ALL=C ' + ('grep -F -f /tmp/motifs' if fixe else f"grep -iE '{motif}'"), shell=True, stdout=subprocess.PIPE, text=True, errors='ignore')
        return [m.groups() for l in p.stdout if (m := re.match(r'<([^>]+)> <([^>]+)> (?:<([^>]+)>|"([^"]*)")', l))]
    vers = {a: v for a, _, _, v in chercher(r'\.(gpx|kml)"') if v and v.startswith('http')}; ids = {x['URI_ID_du_POI'] for x in DT}
    for _ in range(3):
        neuf = {a: vers[o] for a, _, o, _ in chercher(['<' + k + '>' for k in vers], True) if o in vers}
        for a, u in neuf.items():
            if a in ids and (a not in GPX or u.lower().endswith('.gpx')): GPX[a] = u
        vers = {a: u for a, u in neuf.items() if a not in ids}
        if not vers: break
    print('@ Tracés joints', len(GPX))
try:
    subprocess.run(['curl', '-sSfL', '--retry', '3', '-o', '/tmp/dt.zip', fichier['datatourisme.nt.zip']['url']], check=True, timeout=1500)
    ids = {x['URI_ID_du_POI'] for x in DT}
    s = subprocess.Popen("unzip -p /tmp/dt.zip | LC_ALL=C grep -E '#(tourDistance|duration|hasTourType|highDifference|hasDifficultyLevel)>'", shell=True, stdout=subprocess.PIPE, text=True, errors='ignore'); n = 0
    for l in s.stdout:
        n += 1; m = re.match(r'<([^>]+)> <[^>]*#(\w+)> (?:"([^"]*)"|<([^>]+)>)', l)
        if m and m[1] in ids: props[m[1]][m[2]] = m[3] or m[4]
    fichiers_gpx()
    os.remove('/tmp/dt.zip'); print('@ DATAtourisme complet', n, 'lignes ;', len(props), 'itinéraires renseignés', collections.Counter(k for p in props.values() for k in p), [props[k] for k in list(props)[:6]])
except Exception as e: print('! fichier complet', repr(e)[:200])
MARQUE = re.compile(r'\s*[-–]?\s*n° ?\d+$', re.I)
dt = []
for x in DT:
    q = props.get(x['URI_ID_du_POI'], {}); c = proche(x['p'])[1]; cp, _, ville = x['Code_postal_et_commune'].partition('#')
    titre = ' ' + re.sub(r'\bst\b', 'saint', plat(x['Nom_du_POI'])) + ' '; pres = [k for k in COMMUNES if km(x['p'], (k[3], k[4])) < 7]
    cite = next((k for k in sorted(pres, key=lambda k: -len(k[1])) if len(k[1]) > 3 and ' ' + plat(k[1]) + ' ' in titre), None); v = next((k for k in COMMUNES if plat(k[1]) == plat(ville)), None)
    if cite: ville = cite[1]
    elif v and km(x['p'], (v[3], v[4])) > 9: ville = c[1]
    gr = bool(re.match(r'GRP?\b|GR®|GR ', x['Nom_du_POI'].strip()))
    y = {'i': 'd' + x['URI_ID_du_POI'].rsplit('/', 1)[-1][:13], 'n': ' '.join(x['Nom_du_POI'].split())[:110], 'c': ville or c[1], 'p': [round(x['p'][0], 5), round(x['p'][1], 5)], 's': 'dt', 'q': x['Createur_de_la_donnee'][:60]}
    if gr: y['g'] = 1; y['v'] = [[round(a, 3) for a in x['p']]]
    try: l = float(q.get('tourDistance', 0)) / 1000
    except ValueError: l = 0
    o = texte(x['Description'])
    if not l and not gr:
        m = dites(o)
        if len(m) == 1: l = m[0]
    if .5 <= l and (l <= 45 or gr): y['l'] = round(l, 1)
    try: m = round(float(q.get('duration', 0)))
    except ValueError: m = 0
    if 15 <= m <= 900: y['m'] = m
    if 'Loop' in q.get('hasTourType', ''): y['b'] = 1
    if len(o) > 40: y['o'] = o
    lien = [u for u in re.split(r'<>|#', x['Contacts_du_POI']) if u.startswith('http') and not re.search(r'facebook|instagram|twitter|youtube|tiktok|linkedin|pinterest', u)]
    lien = lien or re.findall(r'https?://(?!\S*(?:facebook|instagram|twitter|youtube))[^\s<>]+', x['Contacts_du_POI'])
    if lien: y['u'] = lien[0]
    y['_uri'] = x['URI_ID_du_POI']
    if 'EducationalTrail' in x['k']: y['j'] = 1
    dt.append(y)

# --- 3. Fiches du Département d'Eure-et-Loir (textes en Licence Ouverte ; tracés suspendus, donc non repris) -------------
par_code = {c[0]: c for c in COMMUNES}; cd = []
base = 'https://data.eurelien.fr/api/explore/v2.1/catalog/datasets/eure-et-loir-randonnees/records?limit=100&offset='
fiches = [f for o in (0, 100, 200) for f in json.loads(lire(base + str(o)) or b'{"results":[]}')['results']]
for f in fiches:
    c = par_code.get(str(f.get('d_lieudedepart') or ''))
    if not c: v = plat(f.get('d_villededepart')); c = next((k for k in COMMUNES if plat(k[1]) == v), None)
    if not c or 'dest' not in plat(f.get('d_type')).replace('pedestre', 'dest'): continue
    y = {'i': 'e' + re.sub(' ', '-', plat(f['title']))[:40], 'n': f['title'].strip()[:110], 'c': c[1], 'p': [c[3], c[4]], 'a': 1, 's': 'cd28', 'b': 1 if f.get('d_villededepart') == f.get('d_villedarrivee') else 0}
    if not y['b']: del y['b']
    n = NIVEAUX.get(plat(f.get('d_difficultes')))
    if n: y['d'] = n
    m = re.match(r'(\d+):(\d+)', f.get('d_dureemoyenne') or '')
    if m and int(m[1]) * 60 + int(m[2]) >= 15: y['m'] = int(m[1]) * 60 + int(m[2])
    o = texte(f.get('d_descriptionweb')); y['o'] = o
    if not o: del y['o']
    pas = [' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s)).split()) for s in (f.get('d_depart') or '').split('\n')]; pas = [s for s in pas if len(s) > 3]
    k = [float(a.replace(',', '.')) for a in re.findall(r'(\d{1,2}(?:[.,]\d+)?) ?km\s*:', '\n'.join(pas))]; mini = max((a for a in k if a <= y.get('m', 240) / 60 * 6), default=0)
    dit = dites(o)
    if len(dit) == 1 and dit[0] >= mini: y['l'] = dit[0]
    elif 'm' in y: y['l'] = float(round(max(y['m'] / 60 * 4, mini))); y['le'] = 1 # à défaut, 4 km/h
    if pas: details[y['i']] = {'etapes': pas}
    cd.append(y)
print('@ Eure-et-Loir', len(cd), 'fiches')

# --- 4. Réunion ---------------------------------------------------------------------------------------------------
VIDES = {'le', 'la', 'les', 'de', 'du', 'des', 'l', 'd', 'a', 'au', 'aux', 'et', 'en', 'sur', 'n', 'circuit', 'sentier', 'boucle', 'randonnee', 'balade', 'promenade', 'autour', 'pr'}
mots = lambda s: {m for m in plat(MARQUE.sub('', s)).split() if m not in VIDES}
def meme(a, b):
    if bool(a.get('g')) != bool(b.get('g')): return False
    if a.get('g'): r = [re.findall(r'\bgrp? ?(\d+[a-z]?)', plat(x['n'])) for x in (a, b)]; return bool(r[0] and r[0] == r[1])
    d = km(a['p'], b['p'])
    if d > (12 if a.get('a') or b.get('a') else 6): return False
    x, y = mots(a['n']), mots(b['n'])
    if not x or not y or len(x & y) / len(x | y) < .6: return False
    return not (a.get('l') and b.get('l') and not a.get('le') and not b.get('le')) or .6 < a['l'] / b['l'] < 1.6
fusions = 0
for y in dt + cd: # OSM apporte le tracé, DATAtourisme les faits à jour, le Département les étapes
    commun = lambda x: len(mots(x['n']) & mots(y['n'])) / max(1, len(mots(x['n']) | mots(y['n'])))
    x = max((x for x in R if y['s'] not in x['s'].split('+') and meme(x, y)), key=commun, default=None)
    if not x: R.append(y); continue
    fusions += 1; x['s'] += '+' + y['s']
    for k in ('o', 'u', 'm', 'q', 'j', 'b'):
        if k in y and (k not in x or k == 'o' and len(y['o']) > len(x['o'])): x[k] = y[k]
    if 'l' in y and ('l' not in x or x.get('le')) and not y.get('le'): x['l'] = y['l']; x.pop('le', None)
    elif 'l' in y and 'l' not in x: x['l'] = y['l']; x['le'] = 1
    if y['s'] == 'cd28' and 'd' in y: x['d'] = y['d']; x.pop('e', None)
    if y['i'] in details: details.setdefault(x['i'], {})['etapes'] = details.pop(y['i']).get('etapes')
vus = set(); U = []
for x in R:
    if 'd' not in x and 'l' in x and not x.get('g'): x['d'] = niveau(x['l'], x.get('h', 0)); x['e'] = 1
    if 'm' not in x and 'l' in x and not x.get('g'): x['m'] = round((x['l'] / 4 + x.get('h', 0) / 600) * 4) * 15; x['me'] = 1
    k = (plat(x['n']), x['c'], x.get('l'))
    if k in vus or not (x.get('l') or x.get('m') or x.get('g') or x.get('o')): continue
    vus.add(k); x['x'] = 1 if x['i'] in details else 0
    if not x['x']: del x['x']
    U.append(x)
# --- 4 bis. Tracés des offices de tourisme (Licence Ouverte). Ceux d'Eure-et-Loir Tourisme et du Département sont suspendus
# « pour des raisons de propriété intellectuelle » : l'appli mène à leur page.
hotes = {}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regles import Regles
def permis(u):
    h = urllib.parse.urlsplit(u).netloc
    if h not in hotes:
        try: hotes[h] = Regles(urllib.request.urlopen(urllib.request.Request(f'https://{h}/robots.txt', headers=UA), timeout=20).read().decode('utf8', 'ignore'))
        except urllib.error.HTTPError as e: hotes[h] = Regles('' if e.code in (404, 410) else 'User-agent: *\nDisallow: /')
        except Exception: hotes[h] = Regles('User-agent: *\nDisallow: /')
        print('@ robots', h, hotes[h].permis(u))
    return hotes[h].permis(u)
def lire_trace(b):
    t = b.decode('utf8', 'ignore'); M = []
    for seg in re.findall(r'<trkseg\b.*?</trkseg>|<rte\b.*?</rte>', t, re.S):
        M.append([(float(m[1]), float(m[0])) for m in ((re.search(r'lat="([-\d.]+)"', a)[1], re.search(r'lon="([-\d.]+)"', a)[1]) for a in re.findall(r'<(?:trkpt|rtept)\b[^>]*>', seg))])
    if not M: M = [[tuple(map(float, c.split(',')[:2])) for c in l.split()] for l in re.findall(r'<LineString>.*?<coordinates>(.*?)</coordinates>', t, re.S)]
    return [l for l in M if len(l) > 5]
pris = refus = 0; secours = {}
for x in U:
    uri = x.pop('_uri', '')
    if uri: secours[x['i']] = uri
    if x.get('t') or x.get('g'): continue
    u = GPX.get(uri)
    if u and x['s'] == 'dt' and 'Eure-et-Loir' not in x.get('q', '') and 'eurelien.fr' not in x.get('u', '') and permis(u):
        b = lire(u, t=60, essais=2); M = lire_trace(b) if b else []; L = sum(map(longueur, M)); time.sleep(.5)
        pres = min((km(p, x['p']) for l in M for p in l), default=99)
        if not M or not .5 <= L <= 45 or pres > 4 or 'l' in x and not .55 < L / x['l'] < 1.8: refus += 1; x.setdefault('u', uri); print('@ tracé écarté', x['n'], round(L, 1), x.get('l'), round(pres, 1)); continue
        P = [p for l in M for p in l]; details.setdefault(x['i'], {})['trace'] = [[[round(a, 5), round(c, 5)] for a, c in simplifier(l, 8)] for l in M]
        x.update(t=1, x=1, p=[round(P[0][0], 5), round(P[0][1], 5)]); x.setdefault('l', round(L, 1)); h = denivele(M); pris += 1
        if h is not None: x['h'] = h
        if km(P[0], P[-1]) < .15: x['b'] = 1
        x['d'] = x.get('d') if 'e' not in x and x.get('d') else niveau(x['l'], h or 0)
        if x.get('me'): x['m'] = round((x['l'] / 4 + (h or 0) / 600) * 4) * 15
    elif 'u' not in x and uri: x['u'] = uri
from liens28 import relier
relier(U)
from liens import completer
completer(U, secours)
print('@ Tracés des offices', pris, 'écartés', refus, '; sans tracé ni lien', sum(not x.get('t') and not x.get('u') for x in U))
R = U; print('@ Réunis', len(R), 'dont', fusions, 'fusions')

# --- 5. Où se promener : parcs, réserves, forêts nommés ----------------------------------------------------------------
lieux = {}
for e in overpass(f'[out:json][timeout:280][bbox:{Z}];(wr[leisure~"^(park|nature_reserve)$"][name];wr[landuse=forest][name];wr[natural=wood][name];wr["garden:type"~"arboretum|botanical"][name];);out tags bb qt;'):
    t, b = e['tags'], e['bounds']; g = 'Parc' if t.get('leisure') == 'park' else 'Réserve naturelle' if t.get('leisure') == 'nature_reserve' else 'Arboretum' if 'garden:type' in t else 'Forêt'
    w = km((b['minlon'], b['minlat']), (b['maxlon'], b['minlat'])); h = km((b['minlon'], b['minlat']), (b['minlon'], b['maxlat']))
    if t.get('access') in ('no', 'private', 'customers') or min(w, h) < (.7 if g == 'Forêt' else .12) or re.search(r'\b(prive|chasse|lotissement|residence|golf|activites)\b', plat(t['name'])): continue
    if g == 'Forêt' and not re.search(r'\b(foret|bois|massif)\b', plat(t['name'])): continue
    p = [round((b['minlon'] + b['maxlon']) / 2, 5), round((b['minlat'] + b['maxlat']) / 2, 5)]; d, c = proche(p)
    if d > MARGE: continue
    y = {'n': t['name'], 'g': g, 'c': c[1], 'p': p, 'r': round(math.hypot(w, h) / 2, 1)}; k = (plat(t['name']), c[1])
    if k not in lieux or lieux[k]['r'] < y['r']: lieux[k] = y
print('@ Lieux', len(lieux), collections.Counter(x['g'] for x in lieux.values()))

# --- Contrôles, puis écriture ----------------------------------------------------------------------------------------
faits = [x for x in R if not x.get('g')]
print('@ Bilan', len(faits), 'circuits,', sum('g' in x for x in R), 'grands itinéraires ; tracé', sum('t' in x for x in R), 'étapes', sum('etapes' in d for d in details.values()), 'sans longueur', sum('l' not in x for x in faits), 'niveaux', collections.Counter(x.get('d') for x in faits), 'sources', collections.Counter(x['s'] for x in R))
pres = [sum(1 for x in faits if km(x['p'], (c[3], c[4])) <= 10) for c in COMMUNES]; print('@ Communes sans circuit à 10 km', sum(n == 0 for n in pres), 'médiane', sorted(pres)[len(pres) // 2])
if os.path.exists('v1/randos.json'):
    avant = len(json.load(open('v1/randos.json'))['randos'])
    if len(R) < .7 * avant: sys.exit(f'Chute anormale : {avant} puis {len(R)}. Rien n\'est écrit.')
if len(faits) < 60 or not lieux: sys.exit('Trop peu de résultats. Rien n\'est écrit.')
for x in sorted(faits, key=lambda x: km(x['p'], (1.7306, 48.6178)))[:45]: print('@F', f"{km(x['p'], (1.7306, 48.6178)):.1f}", json.dumps({k: (v[:60] if isinstance(v, str) else v) for k, v in x.items() if k not in ('p', 'v')}, ensure_ascii=False))
for x in R:
    if x.get('g'): print('@G', x['n'], x['s'])
shutil.rmtree('v1/randos', ignore_errors=True); os.makedirs('v1/randos')
ecrire = lambda f, x: open(f, 'w').write(json.dumps(x, ensure_ascii=False, separators=(',', ':')))
garder = {x['i'] for x in R}
for i, d in details.items():
    if i in garder: ecrire(f'v1/randos/{i}.json', {k: v for k, v in d.items() if v})
ecrire('v1/randos.json', {'date': str(datetime.date.today()), 'randos': R, 'lieux': sorted(lieux.values(), key=lambda x: x['n'])})
