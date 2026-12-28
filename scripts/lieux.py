"""Lieux à visiter, classés par le nombre de lectures de leur page Wikipédia en français sur douze mois. Écrit v1/visiter.json.
Wikidata (CC0) dit ce qu'est le lieu ; DATAtourisme (Licence Ouverte) prouve qu'il se visite et donne sa présentation et son site."""
import collections, concurrent.futures as cf, csv, datetime, html, io, json, math, os, re, sys, time, unicodedata, urllib.parse, urllib.request
csv.field_size_limit(10**9)
UA = {'User-Agent': 'KoiKan/1.0 (https://github.com/geny-agencement/mairia-donnees)'}
COMMUNES = json.load(open('v1/index.json'))['communes']; MARGE = 40
def lire(u, t=120, essais=4, entetes={}):
    for i in range(essais):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={**UA, **entetes}), timeout=t).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if i == essais - 1: print('!', u[:90], e.code, flush=True)
            time.sleep(8 * (i + 1))
        except Exception as e:
            if i == essais - 1: print('!', u[:90], repr(e)[:90], flush=True)
            time.sleep(8 * (i + 1))
    return None
def plat(s): return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', (s or '').replace('œ', 'oe')).encode('ascii', 'ignore').decode().lower()).strip()
def km(a, b): return 111.2 * math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1])
def proche(p): return min(((km(p, (c[3], c[4])), c) for c in COMMUNES), key=lambda x: x[0])
def texte(s, n=240):
    s = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s or '')).split())
    if len(s) <= n: return s
    c = s[:n]; i = max(c.rfind('. '), c.rfind('! ')); return c[:i + 1] if i > n / 3 else c.rsplit(' ', 1)[0] + '…'
# Genre affiché, types Wikidata, visitable sans autre preuve.
TYPES = [('Musée', ['Q33506'], 1), ('Parc animalier', ['Q43501', 'Q2281788'], 1), ("Parc d'attractions", ['Q2416723', 'Q194195'], 1), ('Cathédrale', ['Q2977'], 1), ('Abbaye', ['Q160742', 'Q44613'], 0), ('Château', ['Q751876', 'Q23413', 'Q16560'], 0),
         ('Église', ['Q16970', 'Q108325'], 1), ('Jardin', ['Q1107656', 'Q22698', 'Q167346'], 1), ('Site naturel', ['Q179049', 'Q4421', 'Q23397'], 1), ('Site historique', ['Q839954', 'Q474', 'Q57821', 'Q12518', 'Q12280', 'Q4989906', 'Q38723'], 0), ('Monument', ['Q570116', 'Q2319498'], 0)]
la, lo = [c[4] for c in COMMUNES], [c[3] for c in COMMUNES]; S, N, O, E = min(la) - MARGE / 111, max(la) + MARGE / 111, min(lo) - MARGE / 73, max(lo) + MARGE / 73
W = {}; HORS = set(json.load(open('sources/visiter.json'))['exclure'])
for genre, qs, libre in TYPES:
    for a in range(2):
        for b in range(2):
            s, n, o, e = S + (N - S) * a / 2, S + (N - S) * (a + 1) / 2, O + (E - O) * b / 2, O + (E - O) * (b + 1) / 2
            q = f'''SELECT ?x ?xLabel ?xDescription ?c ?art ?site ?fin (GROUP_CONCAT(DISTINCT ?t;separator=",") AS ?ts) WHERE {{ SERVICE wikibase:box {{ ?x wdt:P625 ?c . bd:serviceParam wikibase:cornerSouthWest "Point({o:.4f} {s:.4f})"^^geo:wktLiteral ; wikibase:cornerNorthEast "Point({e:.4f} {n:.4f})"^^geo:wktLiteral . }} VALUES ?k {{ {' '.join('wd:' + q for q in qs)} }} ?x wdt:P31 ?t . ?t wdt:P279* ?k . ?art schema:about ?x ; schema:isPartOf <https://fr.wikipedia.org/> . OPTIONAL {{ ?x wdt:P856 ?site }} OPTIONAL {{ ?x wdt:P576|wdt:P3999|wdt:P582 ?fin }} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr". }} }} GROUP BY ?x ?xLabel ?xDescription ?c ?art ?site ?fin'''
            r = lire('https://query.wikidata.org/sparql?format=json&query=' + urllib.parse.quote(q), 90); time.sleep(1.5)
            if not r: print('@ Wikidata ECHEC', genre, a, b); continue
            for y in json.loads(r)['results']['bindings']:
                i = y['x']['value'].rsplit('/', 1)[-1]
                if i in W or 'fin' in y: continue
                m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', y['c']['value'])
                W[i] = {'n': y['xLabel']['value'], 'g': genre, 'v': libre, 'p': (float(m[1]), float(m[2])), 'a': urllib.parse.unquote(y['art']['value'].rsplit('/', 1)[-1]), 'o': y.get('xDescription', {}).get('value', ''), 'u': y.get('site', {}).get('value', '')}
    print('@ Wikidata', genre, len(W), flush=True)
W = {k: x for k, x in W.items() if proche(x['p'])[0] <= MARGE}
if len(W) < 200: sys.exit('Wikidata incomplet : rien n\'est écrit.')
# Preuve de visite : le lieu figure chez un office de tourisme.
DT = []; jeu = next(d for d in json.loads(lire('https://www.data.gouv.fr/api/1/datasets/?q=datatourisme&page_size=10'))['data'] if (d.get('organization') or {}).get('name') == 'ADN Tourisme')
BON = {'CulturalSite', 'Museum', 'Castle', 'ParkAndGarden', 'RemarkableBuilding', 'NaturalHeritage', 'ReligiousSite', 'Church', 'Abbey', 'Cathedral', 'ArcheologicalSite', 'ThemePark', 'ZooAnimalPark', 'RemarkableHouse', 'CityHeritage', 'Palace', 'InterpretationCentre', 'TechnicalHeritage', 'Forest'}
for r in jeu['resources']:
    if r['title'] not in ('datatourisme-reg-idf.csv', 'datatourisme-reg-cvl.csv', 'datatourisme-reg-nor.csv'): continue
    for x in csv.DictReader(io.StringIO(lire(r['url'], 500).decode('utf8', 'ignore'))):
        k = {c.rsplit('#', 1)[-1].rsplit('/', 1)[-1] for c in x['Categories_de_POI'].split('|')}
        if not k & BON or k & {'Accommodation', 'Hotel', 'Restaurant', 'Store', 'RentalAccommodation'}: continue
        try: p = (float(x['Longitude']), float(x['Latitude']))
        except ValueError: continue
        l = [u.split('|')[0] for u in re.split(r'<>|#', x['Contacts_du_POI']) if u.startswith('http') and not re.search(r'facebook|instagram|twitter|youtube|tiktok|linkedin|pinterest', u)]
        DT.append((p, set(plat(x['Nom_du_POI']).split()), x['Nom_du_POI'], texte(x['Description']), l[0] if l else '', x['Code_postal_et_commune'].partition('#')[2]))
print('@ DATAtourisme', len(DT))
VIDES = {'le', 'la', 'les', 'de', 'du', 'des', 'l', 'd', 'et', 'en', 'a', 'au', 'saint', 'sainte', 'notre', 'dame', 'chateau', 'musee', 'eglise', 'parc', 'domaine', 'national', 'departemental', 'jardin', 'jardins', 'abbaye'}
grille = collections.defaultdict(list)
for d in DT: grille[round(d[0][0], 1), round(d[0][1], 1)].append(d)
def preuve(x):
    m = set(plat(x['n']).split()); f = m - VIDES; best = None
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for d in grille.get((round(round(x['p'][0], 1) + i / 10, 1), round(round(x['p'][1], 1) + j / 10, 1)), ()):
                q = km(x['p'], d[0])
                if q > 2.5: continue
                c = len(m & d[1]) / max(1, len(m | d[1])); ok = f and f <= d[1] and q < 1.5 or c >= .6
                if ok and (not best or c > best[0]): best = (c, d)
    return best and best[1]
for x in W.values():
    d = preuve(x)
    if d: x['v'] = 2; x['u'] = d[4] or x['u']; x['d'] = d[3] if len(d[3]) > 50 else ''; x['c'] = d[5]
C = [x for x in W.values() if x['v'] and not re.search(r'cimeti[eè]re|h[oô]pital|clinique|prison|stade\b|gare |hippodrome|universit|lyc[ée]e|ambassade|minist[eè]re|mosqu[ée]e (en|du) projet', x['n'], re.I)]
fin = datetime.date.today().replace(day=1); debut = fin.replace(year=fin.year - 1)
def vues(x):
    r = lire(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/fr.wikipedia/all-access/user/{urllib.parse.quote(x['a'], safe='')}/monthly/{debut:%Y%m%d}00/{fin:%Y%m%d}00", 30); time.sleep(.05)
    x['w'] = sum(i['views'] for i in json.loads(r)['items']) if r else 0
print('@ À mesurer', len(C), flush=True)
with cf.ThreadPoolExecutor(6) as t: list(t.map(vues, C))
C.sort(key=lambda x: -x['w']); C = [x for x in C if x['w'] >= 120 and x['a'] not in HORS]
def ville(p):
    b = lire(f'https://data.geopf.fr/geocodage/reverse?lon={p[0]}&lat={p[1]}&index=address&limit=1', 30, 2)
    try: return json.loads(b)['features'][0]['properties']['city']
    except Exception: return ''
U = []
for x in C:
    for d, g in (('chateau', 'Château'), ('musee', 'Musée'), ('abbaye', 'Abbaye'), ('eglise', 'Église'), ('foret', 'Site naturel'), ('france miniature', "Parc d'attractions")):
        if plat(x['n']).startswith(d): x['g'] = g
    if any(km(x['p'], y['q']) < .4 and y['g'] == 'Cathédrale' and 'cathedrale' in plat(x['n']) for y in U): continue # une chapelle de la cathédrale
    if any(km(x['p'], y['q']) < .25 and (plat(x['n']) == plat(y['n']) or x['g'] == y['g'] and x['g'] != 'Musée') for y in U): continue # le château et son musée : une seule fois
    if proche(x['p'])[0] > 1.5 or not x.get('c'): x['c'] = ville(x['p']) or x.get('c', '')
    if x['c']: U.append({'i': 'v' + format(len(U), 'x'), 'q': x['p'], 'n': x['n'][:1].upper() + x['n'][1:], 'g': x['g'], 'c': x['c'], 'p': [round(x['p'][0], 5), round(x['p'][1], 5)], 'w': x['w'], 'a': x['a'], 'o': x.get('d') or x['o'][:1].upper() + x['o'][1:], 'u': x['u']})
print('@ Retenus', len(U), collections.Counter(x['g'] for x in U))
for nom, p in {'Saint-Hilarion': (1.7306, 48.6178), 'Chartres': (1.489, 48.446), 'Mantes': (1.717, 48.99), 'Nogent-le-Rotrou': (.821, 48.32)}.items():
    for r in (15, 30): print('@T', nom, r, [f"{x['n']} ({x['c']}, {x['g']}, {x['w']})" for x in U if km(x['q'], p) <= r][:9])
if os.path.exists('v1/visiter.json') and len(U) < .7 * len(json.load(open('v1/visiter.json'))['lieux']): sys.exit('Chute anormale : rien n\'est écrit.')
if len(U) < 100: sys.exit('Trop peu de résultats : rien n\'est écrit.')
json.dump({'date': str(datetime.date.today()), 'lieux': [{k: v for k, v in x.items() if v and k != 'q'} for x in U]}, open('v1/visiter.json', 'w'), ensure_ascii=False, separators=(',', ':'))
