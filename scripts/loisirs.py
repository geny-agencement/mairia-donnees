"""Piscines, baignades, activités nautiques, bases de loisirs, parcs d'attractions et animaliers. Écrit v1/loisirs.json.
Sources : Data ES (ministère des Sports), qualité des eaux de baignade (ministère de la Santé), DATAtourisme, OpenStreetMap (ODbL), sources/loisirs.json (à la main)."""
import collections, csv, datetime, html, io, json, math, os, re, sys, time, unicodedata, urllib.parse, urllib.request, zlib
csv.field_size_limit(10**9)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
COMMUNES = json.load(open('v1/index.json'))['communes']
# Distance maximale à une commune couverte : on va plus loin pour un grand parc que pour une piscine.
PORTEE = {'piscine': 20, 'nautique': 25, 'salle': 20, 'accro': 40, 'base': 50, 'baignade': 50, 'animaux': 70, 'parc': 90}
def lire(u, data=None, t=240, essais=3):
    for i in range(essais):
        try: return urllib.request.urlopen(urllib.request.Request(u, data=data, headers=UA), timeout=t).read()
        except Exception as e: print('!', u[:90], repr(e)[:100], flush=True); time.sleep(12 * (i + 1))
    return None
def plat(s): return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', (s or '').replace('œ', 'oe')).encode('ascii', 'ignore').decode().lower()).strip()
def km(a, b): return 111.2 * math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1])
def proche(p): return min(((km(p, (c[3], c[4])), c) for c in COMMUNES), key=lambda x: x[0])
PETITS = {'de', 'du', 'des', 'la', 'le', 'les', 'et', 'en', 'sur', 'sous', 'aux', 'au', 'a', 'l', 'd', 'lès', 'les', 'un', 'une'}
def titre(s):
    s = ' '.join(html.unescape(s or '').split()).strip(' -')
    if s.upper() != s or len(s) < 5: return s[:1].upper() + s[1:]
    s = re.sub(r"[^\W\d_]+", lambda m: m[0].lower() if m.start() and m[0].lower() in PETITS else m[0].capitalize(), s)
    return s
def site(u):
    u = re.split(r'[;|]', (u or '').strip())[0].split(' ')[0]
    if not u or '@' in u or not re.search(r'\w\.\w{2,}', u): return ''
    return u if u.startswith('http') else 'https://' + u
def texte(s, n=260):
    s = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s or '')).split())
    if len(s) <= n: return s
    c = s[:n]; i = max(c.rfind('. '), c.rfind('! ')); return c[:i + 1] if i > n / 3 else c.rsplit(' ', 1)[0] + '…'
X = []
def ajouter(g, n, p, s, **k):
    p = (round(p[0], 5), round(p[1], 5)); d = proche(p)[0]
    if d <= PORTEE[g] and n: X.append({'g': g, 'n': n[:90], 'p': list(p), 's': s, **{a: b for a, b in k.items() if b}})
bb = lambda m: (min(c[4] for c in COMMUNES) - m / 111, min(c[3] for c in COMMUNES) - m / 73, max(c[4] for c in COMMUNES) + m / 111, max(c[3] for c in COMMUNES) + m / 73)

# --- 1. Data ES : piscines ouvertes au public, sites nautiques -----------------------------------------------------------
s, o, n, e = bb(25)
q = urllib.parse.urlencode({'where': f'equip_type_famille in ("Bassin de natation","Site d\'activités aquatiques et nautiques") and in_bbox(equip_coordonnees,{s:.3f},{o:.3f},{n:.3f},{e:.3f})'})
b = lire('https://equipements.sports.gouv.fr/api/explore/v2.1/catalog/datasets/data-es/exports/json?' + q)
if not b: sys.exit('Data ES injoignable : rien n\'est écrit.')
E = json.loads(b); print('@ Data ES', len(E), collections.Counter((x['equip_type_name'], x['equip_ouv_public_bool']) for x in E).most_common(40))
vrai = lambda v: str(v).lower() in ('true', 'oui', '1')
insts = collections.defaultdict(list)
for x in E:
    if x.get('equip_coordonnees'): insts[x['inst_numero']].append(x)
PRIVE = re.compile(r'\b(camping|hotel|residence|club med|college|lycee|ecole|institut|caserne|militaire|gendarmerie|police|hopital|clinique|thalasso|ehpad|ime|cfa|creps|insep|universite|polytechnique|hec|coproprie\w*|villa|gite|fitness|club house|kine\w*|bebes?)\b')
NAUT = [(r'kayak|canoe|eaux? vives?', 'canoë-kayak'), (r'voile', 'voile'), (r'aviron', 'aviron'), (r'ski nautique|tele ?ski|wake', 'ski nautique et wakeboard'), (r'plongee', 'plongée'), (r'baignade', 'baignade'), (r'surf|paddle', 'paddle')]
for num, l in insts.items():
    nom = titre(l[0]['inst_nom']); co = [(x['equip_coordonnees']['lon'], x['equip_coordonnees']['lat']) for x in l]; p = (sum(a for a, _ in co) / len(co), sum(b for _, b in co) / len(co))
    u = next((site(x.get('equip_url')) for x in l if site(x.get('equip_url'))), ''); v = l[0].get('new_name') or ''
    B = [x for x in l if x['equip_type_famille'] == 'Bassin de natation' and vrai(x.get('equip_ouv_public_bool')) and 'plongee' not in plat(x['equip_type_name'])]
    usage = ' '.join(str(x.get('equip_utilisateur') or '') for x in B)
    if B and not PRIVE.search(plat(nom)) and ('Individuel' in usage or not usage.strip()):
        connu = re.search(r'piscine|aqua|nauti|bassin|bain|natation|baignade', plat(nom)); lon = max((x.get('equip_bassin_long') or 0 for x in B), default=0)
        if not connu and lon < 15: continue # petits bassins de clubs privés
        if plat(nom).startswith('bassin'): nom = 'Piscine'
        elif not connu and 'loisirs' not in plat(nom): nom = f'Piscine, {nom}'
        nature = ' '.join(str(x.get('equip_nature') or '') for x in B); f = []
        if 20 <= lon <= 50: f.append(f'bassin de {lon:g} m'.replace('.', ','))
        if len(B) > 1: f.append(f'{len(B)} bassins')
        if any('ludique' in plat(x['equip_type_name']) for x in B): f.append('bassin ludique')
        ext = re.search(r'ext[ée]rieur|d[ée]couvert(?!able)', nature, re.I); cou = re.search(r'int[ée]rieur|d[ée]couvrable', nature, re.I)
        if ext and not cou: f.append('en plein air')
        elif ext and cou: f.append('intérieur et extérieur')
        if all(vrai(x.get('equip_saison')) for x in B): f.append('ouverture en saison')
        ajouter('piscine', nom, p, 'es', c=v, u=u, f=', '.join(f))
    N = [x for x in l if x['equip_type_famille'] != 'Bassin de natation']
    if N and not PRIVE.search(plat(nom)):
        t = plat(' '.join(x['equip_type_name'] + ' ' + str(x.get('equip_aps_name') or x.get('aps_name') or '') for x in N)); f = list(dict.fromkeys(b for a, b in NAUT if re.search(a, t)))
        if f and f != ['baignade'] and all(str(x.get('equip_ouv_public_bool')).lower() != 'false' for x in N): ajouter('nautique', nom, p, 'es', c=v, u=u, f=', '.join(f))
print('@ Après Data ES', collections.Counter(x['g'] for x in X))

# --- 2. Baignades contrôlées ---------------------------------------------------------------------------------------------
j = json.loads(lire('https://www.data.gouv.fr/api/1/datasets/qualite-des-sites-de-baignade-1/') or b'{"resources":[]}')
for r in j['resources']:
    if r['format'] != 'csv': continue
    t = lire(r['url']).decode('utf8', 'ignore')
    for x in csv.DictReader(io.StringIO(t), delimiter=';' if t[:300].count(';') > 5 else ','):
        if x['type_eau_norm'] != 'INTERIEURE' or not x['latitude'] or re.search(r'\bCAMPING\b', x['nom_site']) or x['departement'] in ('75', '92', '93', '94') and False: continue
        if x['qualite'] == 'Insuffisant': continue # on n'envoie personne s'y baigner
        q = x['qualite'] if x['qualite'] in ('Excellent', 'Bon', 'Suffisant', 'Insuffisant') else ''
        ajouter('baignade', titre(re.sub(r'\s*No\d+\s+ZONE \w+| +$', '', x['nom_site'])).replace('Etang', 'Étang').replace('  ', ' '), (float(x['longitude']), float(x['latitude'])), 'eb', c=titre(x['libelle_geographique']) if x['libelle_geographique'].isupper() else x['libelle_geographique'], q=q)

# --- 3. DATAtourisme --------------------------------------------------------------------------------------------------------
SALLE = re.compile(r'quiz|escape|laser|gulli|jeux pour enfants|toumini|royaume des enfants|parkids|crazy|koezio|nikito|youpi|super ?kid|kidy|bowling|karting|circuits?\b|mysterland|kawatee|trampoline|jump|ligaya|dundee|aventures? indoor|virtuel|realite|fort boyard|adventure inside|ninja|go park|paradis des enfants|adventure land')
ACCRO = re.compile(r'accro|acro ?branche|parc aventure|atout branches|floreval|xtrem|branches|arbre en arbre|tyrolienne')
BASE = re.compile(r'(ile|base|parc|zone|plan d eau|domaine) .{0,20}(de|et|des) loisirs?|iles? de loisirs')
SANS = re.compile(r'cirque|chateau|cinema|kinepolis|savoir faire|spa\b|foire|escalade|poney|equestre|cre actifs|loge|wow safari|restaurant|musee|labyrinthe|enclos|clairieres|urban ?soccer|le five|foot max|newtown|environnement|perray vaucluse|bergerie des malassis|autour du grain|wampark|petits jeux d eau|zone\b|plages, car|espace de remise')
def genre(n, k=''):
    n = plat(n)
    if SANS.search(n): return ''
    return 'base' if BASE.search(n) else 'accro' if ACCRO.search(n) else 'salle' if SALLE.search(n) else k
jeu = next(d for d in json.loads(lire('https://www.data.gouv.fr/api/1/datasets/?q=datatourisme&page_size=10'))['data'] if (d.get('organization') or {}).get('name') == 'ADN Tourisme')
for r in jeu['resources']:
    if r['title'] not in ('datatourisme-reg-idf.csv', 'datatourisme-reg-cvl.csv'): continue
    for x in csv.DictReader(io.StringIO(lire(r['url'], t=400).decode('utf8', 'ignore'))):
        k = {c.rsplit('#', 1)[-1].rsplit('/', 1)[-1] for c in x['Categories_de_POI'].split('|')}
        if not k & {'ThemePark', 'ZooAnimalPark', 'AdventurePark', 'NauticalCentre', 'SwimmingPool'} or k & {'Hotel', 'Camping', 'Accommodation', 'RentalAccommodation', 'Cinema', 'Restaurant', 'Castle', 'Event'}: continue
        if x['Date_de_mise_a_jour'] < str(datetime.date.today().year - 2): continue
        nom = titre(x['Nom_du_POI']); g = genre(nom, 'animaux' if 'ZooAnimalPark' in k else 'accro' if 'AdventurePark' in k else 'piscine' if 'SwimmingPool' in k and 'ThemePark' not in k else 'parc' if 'ThemePark' in k else 'nautique')
        if g == 'parc' and x['Code_postal_et_commune'][:2] in ('75', '77', '92', '93', '94', '95'): x['a_confirmer'] = 1 # la catégorie y mêle jeux en salle et visites : OpenStreetMap doit confirmer
        if not g or g == 'piscine' and re.search(r'\bspa|corniche', plat(nom)): continue
        try: p = (float(x['Longitude']), float(x['Latitude']))
        except ValueError: continue
        l = [u for u in re.split(r'<>|#', x['Contacts_du_POI']) if u.startswith('http') and not re.search(r'facebook|instagram|twitter|youtube|tiktok|linkedin|pinterest|hotelmania', u)]
        o = texte(x['Description']); ajouter(g, nom, p, 'dt', c=x['Code_postal_et_commune'].partition('#')[2], u=l[0].split('|')[0] if l else '', o=o if len(o) > 40 else '', z=x.get('a_confirmer'))
print('@ Après DATAtourisme', collections.Counter(x['g'] for x in X))

# --- 4. OpenStreetMap : grands parcs et parcs animaliers -------------------------------------------------------------------
COPIE = 'sources/loisirs-osm.json' # dernière lecture réussie : les serveurs publics sont parfois saturés
SERVEURS = ('https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter')
def overpass(q, tours=3):
    for k in range(tours):
        for u in SERVEURS:
            b = lire(u, urllib.parse.urlencode({'data': q}).encode(), 100, 1)
            if b and b[:1] == b'{' and not json.loads(b).get('remark'): return json.loads(b)['elements']
        time.sleep(30 * (k + 1))
    return None
s, o, n, e = bb(92); O = {}; N = 3
for a in range(N):
    for b in range(N): # neuf petites demandes passent mieux qu'une grande
        z = f'{s + (n - s) * a / N:.3f},{o + (e - o) * b / N:.3f},{s + (n - s) * (a + 1) / N:.3f},{o + (e - o) * (b + 1) / N:.3f}'
        r = overpass(f'[out:json][timeout:80][bbox:{z}];(nwr[tourism~"^(theme_park|zoo|aquarium)$"][name];nwr[leisure=water_park][name][website];);out tags center;') if O is not None else None
        O = None if r is None else {**O, **{x['type'] + str(x['id']): x for x in r}}
if O is not None:
    O = sorted(O.values(), key=lambda x: (x['type'], x['id'])); json.dump(O, open(COPIE, 'w'), ensure_ascii=False, separators=(',', ':')); print('@ OpenStreetMap', len(O))
elif os.path.exists(COPIE): O = json.load(open(COPIE)); print('@ OpenStreetMap injoignable : copie précédente,', len(O))
else: sys.exit('OpenStreetMap injoignable et aucune copie : rien n\'est écrit.')
for x in O:
    t = x['tags']; w = site(t.get('website') or t.get('contact:website')); k = t.get('tourism') or 'water_park'; p = x if 'lat' in x else x['center']
    if not w and 'wikidata' not in t or t.get('access') in ('customers', 'private', 'no') or t.get('zoo') in ('enclosure', 'zone', 'birds') and 'wikidata' not in t or any(a.startswith(('disused', 'abandoned')) for a in t): continue
    g = genre(t['name'], {'theme_park': 'parc', 'water_park': 'piscine'}.get(k, 'animaux'))
    if g: ajouter(g, titre(t['name']), (p['lon'], p['lat']), 'osm', c=t.get('addr:city', ''), u=w, w=1 if 'wikidata' in t else 0)

# --- 5. À la main, puis réunion ------------------------------------------------------------------------------------------------
main = json.load(open('sources/loisirs.json'))
VIDES = {'le', 'la', 'les', 'de', 'du', 'des', 'l', 'd', 'a', 'au', 'aux', 'et', 'en', 'sur', 'piscine', 'centre', 'parc', 'aquatique', 'municipale', 'intercommunale', 'nautique', 'espace', 'complexe', 'base', 'loisirs', 'loisir', 'zoo', 'ferme', 'pedagogique', 'zone'}
mots = lambda x: {m for m in plat(x['n']).split() if m not in VIDES} - set(plat(x.get('c')).split())
def meme(a, b):
    d = km(a['p'], b['p']); m, n = mots(a), mots(b); eau = {'piscine'}
    if a['g'] == b['g'] == 'piscine' and d < .35: return True
    if a['g'] != b['g'] and ({a['g'], b['g']} & {'piscine', 'baignade'}): return False
    if plat(a['n']) == plat(b['n']): return d < 6
    if not m or not n: return d < .6 and a['g'] == b['g'] or (d < 3 and a['g'] == b['g'] and not m and not n and plat(a.get('c')) == plat(b.get('c')))
    return len(m & n) / min(len(m), len(n)) >= .6 and d < 3
rang = {'es': 0, 'eb': 0, 'dt': 1, 'osm': 2}; U = []; X = [x for x in X if 'facebook' not in x.get('u', '')]
for y in sorted(X, key=lambda x: (rang[x['s']], -len(x.get('o', '')))):
    x = next((x for x in U if meme(x, y)), None)
    if not x: U.append(y); continue
    x['s'] += '+' + y['s'] if y['s'] not in x['s'] else ''
    for k in ('u', 'o', 'c', 'w', 'f'):
        if k in y and k not in x: x[k] = y[k]
    if x['g'] != y['g'] and 'dt' in y['s'] and y['g'] in ('accro', 'base'): x['g'] = y['g']
U = [x for x in U if not x.pop('z', 0) or 'osm' in x['s']]
for r in main['retirer']: U = [x for x in U if not (plat(x['n']) == plat(r['n']) and (not r.get('c') or plat(x.get('c')) == plat(r['c'])))]
for r in main['corriger']:
    for x in U:
        if plat(x['n']) == plat(r['n']): x.update(r['par'])
def ville(p):
    b = lire(f'https://data.geopf.fr/geocodage/reverse?lon={p[0]}&lat={p[1]}&index=address&limit=1', t=30, essais=2); time.sleep(.1)
    try: return json.loads(b)['features'][0]['properties']['city']
    except Exception: return ''
for x in U:
    x['c'] = re.sub(r' \d+e Arrondissement$', '', x.get('c', ''))
    if not x.get('c') or 'osm' in x['s'].split('+')[0]:
        v = ville(x['p']) or x.get('c')
        if v: x['c'] = v
    x['i'] = x['g'][0] + format(zlib.crc32(f"{x['p'][0]:.3f},{x['p'][1]:.3f},{plat(x['n'])}".encode()) % 16**6, '06x'); x.pop('w', None)
U = [x for x in U if x.get('c')]; U.sort(key=lambda x: (x['g'], plat(x['n'])))
print('@ Bilan', len(U), collections.Counter(x['g'] for x in U), 'avec site', sum('u' in x for x in U))
moi = (1.7306, 48.6178)
for g in PORTEE:
    for x in sorted((x for x in U if x['g'] == g), key=lambda x: km(x['p'], moi))[:60 if g in ('parc', 'animaux', 'base') else 14]: print('@V', g, f"{km(x['p'], moi):.0f} km |", x['n'], '|', x['c'], '|', x.get('f', ''), x.get('q', ''), '|', x.get('u', '')[:60], '|', x['s'])
if os.path.exists('v1/loisirs.json'):
    avant = len(json.load(open('v1/loisirs.json'))['lieux'])
    if len(U) < .7 * avant: sys.exit(f'Chute anormale : {avant} puis {len(U)}. Rien n\'est écrit.')
c = collections.Counter(x['g'] for x in U)
if c['piscine'] < 40 or c['parc'] < 5: sys.exit('Trop peu de résultats. Rien n\'est écrit.')
open('v1/loisirs.json', 'w').write(json.dumps({'date': str(datetime.date.today()), 'lieux': U}, ensure_ascii=False, separators=(',', ':')))
