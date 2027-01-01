"""Laveries : OpenStreetMap (ODbL), complétée par Acceslibre et DATAtourisme (Licence Ouverte), puis par la base Sirene de l'Insee quand le nom est bien celui d'une laverie. Écrit v1/laveries.json.
s : 1 libre-service ; b : pressing aussi ; c : carte bancaire ; h : horaires au format OpenStreetMap ; q : 1 à confirmer (Sirene seule) ;
m : supermarché ou centre commercial voisin. La carte de Wash.ME, l'exploitant des laveries de parking, interdit la reprise de ses données : l'appli y renvoie, sans la copier."""
import collections, datetime, html, json, math, os, re, sys, time, unicodedata, urllib.parse, urllib.request
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import zones
COMMUNES = json.load(open('v1/index.json'))['communes']; NOMS = {c[0]: c[1] for c in COMMUNES}
COPIE = 'sources/laveries-osm.json'
SERVEURS = ('https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter')
def lire(u, data=None, t=100):
    try: return urllib.request.urlopen(urllib.request.Request(u, data=data, headers=UA), timeout=t).read()
    except Exception as e: print('!', u[:80], repr(e)[:100], flush=True)
def overpass(q):
    for k in range(3):
        for u in SERVEURS:
            b = lire(u, urllib.parse.urlencode({'data': q}).encode())
            if b and b[:1] == b'{' and not json.loads(b).get('remark'): return json.loads(b)['elements']
        time.sleep(30 * (k + 1))
def plat(s): return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()).strip()
def km(a, b): return 111.2 * math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1])
oui = lambda v: (v or '') in ('yes', 'only')
LAVERIE = re.compile(r'laverie|lavomat|lavoir|\bwash|wash\b|laundr|speed queen|\blav (rive|express|o)|lavoland|lavecity|lav city|lav matic|libre service')
def titre(s): return re.sub(r"[^\W\d_]+", lambda m: m[0].lower() if m.start() and m[0].lower() in ('de', 'du', 'des', 'la', 'le', 'les', 'and', 'n', 'libre', 'service') else m[0].capitalize(), s) if s.upper() == s else s
def voie(s): # « Rue D'ANGIVILLER » -> « Rue d'Angiviller »
    s = re.sub(r"[^\W\d_]{2,}|[A-Z](?=')", lambda m: m[0] if not m[0].isupper() else m[0].lower() if m[0] in ('DE', 'DU', 'DES', 'LA', 'LE', 'LES', 'ET', 'EN', 'SUR', 'AUX', 'D', 'L') else 'ZA' if m[0] == 'ZA' else m[0].capitalize(), s)
    return re.sub(r"\b[DL]'", lambda m: m[0].lower(), s)
def site(u):
    u = (u or '').split(';')[0].strip(); return '' if not re.search(r'\w\.\w{2,}', u) or 'facebook' in u else u if u.startswith('http') else 'https://' + u

M = 8 # km au-delà des communes couvertes

O = zones.par_boite(overpass, '[out:json][timeout:80][bbox:{Z}];(nwr[shop=laundry];nwr[shop=dry_cleaning][self_service~"^(yes|only)$"];nwr[amenity=vending_machine][vending~"laundry|washing"];nwr[amenity=washing_machine];nwr[~"^(name|brand|operator)$"~"laverie|lavomat|revolution laundry|wash[. ]?me$",i][!highway][!photo_booth][amenity!=photo_booth];nwr[shop][~"^(service:laundry|laundry|self_service_laundry|laundry_service)$"~"^(yes|only|self_service)$"];);out tags center;', M)
if O: json.dump(sorted(O, key=lambda x: (x['type'], x['id'])), open(COPIE, 'w'), ensure_ascii=False, separators=(',', ':'))
elif os.path.exists(COPIE): O = json.load(open(COPIE)); print('@ OpenStreetMap injoignable : copie précédente')
else: sys.exit('OpenStreetMap injoignable et aucune copie.')
print('@ OSM', len(O), collections.Counter(k + '=' + x['tags'][k] for x in O for k in x['tags'] if k in ('shop', 'self_service', 'dry_cleaning', 'laundry_service', 'amenity', 'payment:cards', 'payment:credit_cards', 'dryer')))
def ville(p):
    b = lire(f'https://data.geopf.fr/geocodage/reverse?lon={p[0]}&lat={p[1]}&index=address&limit=1', t=30); time.sleep(.1)
    try: q = json.loads(b)['features'][0]['properties']; return q['city'], q.get('name', ''), q.get('distance', 999)
    except Exception: return '', '', 999
# Supermarchés et centres commerciaux, pour dire sur quel parking se trouve la laverie.
MAG = [(q['lon'], q['lat'], x['tags']) for x in zones.par_boite(overpass, '[out:json][timeout:80][bbox:{Z}];nwr[shop~"^(supermarket|mall)$"][name];out tags center;', M) or [] for q in [x if 'lat' in x else x.get('center')] if q]
print('@ Magasins', len(MAG))
def voisin(p):
    l = sorted((km(p, m) - (.08 if m[2]['shop'] == 'mall' else 0), m[2]['name']) for m in MAG if abs(m[1] - p[1]) < .003 and abs(m[0] - p[0]) < .004)
    return ' '.join(l[0][1].split()) if l and l[0][0] < .15 else ''
U = []
for x in O:
    t = x['tags']; q = x if 'lat' in x else x.get('center'); n = ' '.join(html.unescape(t.get('name') or t.get('brand') or t.get('operator') or '').split())
    if not q or t.get('access') in ('private', 'no', 'customers') or any(k.startswith(('disused', 'abandoned')) for k in t) or t.get('opening_hours') in ('closed', 'off'): continue
    p = [round(q['lon'], 5), round(q['lat'], 5)]
    if zones.proche(p)[0] > M: continue
    # Un pressing classé « laundry » sans libre-service n'aide pas un vacancier.
    libre = oui(t.get('self_service')) or t.get('shop') != 'laundry' or bool(LAVERIE.search(plat(n)))
    if not libre and (t.get('self_service') == 'no' or re.search(r'pressing|nettoyage|repassage|teinturerie|(5|cinq) ?a ?sec|blanchisserie', plat(n))): continue
    if t.get('highway') or t.get('public_transport') or t.get('place') or t.get('landuse') or t.get('historic') or t.get('waterway') or (t.get('tourism') and not t.get('shop')): continue
    service = t.get('shop') not in (None, 'laundry', 'dry_cleaning') and not LAVERIE.search(plat(n)) # le magasin annonce lui-même une laverie
    if t.get('shop') is None and t.get('amenity') not in (None, 'vending_machine', 'washing_machine', 'laundry') and not service: continue
    v, rue, d = ville(p); a = ' '.join(y for y in (t.get('addr:housenumber'), t.get('addr:street')) if y) or (rue if d <= 25 else '')
    U.append({'i': x['type'][0] + str(x['id']), 'n': f'Laverie, {n}' if service or re.match(r'(intermarche|super u|hyper u|u express|carrefour|leclerc|e leclerc|auchan|casino|netto|lidl|total|esso|avia)', plat(n)) else n or 'Laverie', 'p': p, 'v': v or t.get('addr:city', ''), **{k: y for k, y in {'a': a, 't': (t.get('phone') or t.get('contact:phone') or '').split(';')[0].strip(), 'u': site(t.get('website') or t.get('contact:website')), 'h': t.get('opening_hours', ''), 's': int(libre), 'c': int(any(oui(t.get('payment:' + m)) for m in ('cards', 'credit_cards', 'debit_cards', 'visa', 'mastercard', 'contactless'))), 'b': int(oui(t.get('dry_cleaning')))}.items() if y}})
# Acceslibre : laveries déclarées par les communes et les exploitants.
import csv, io
csv.field_size_limit(10**8); B = []
try:
    R = csv.DictReader(io.TextIOWrapper(urllib.request.urlopen(urllib.request.Request('https://www.data.gouv.fr/fr/datasets/r/5b0f44f2-e6ea-4a58-874d-6fe364b40342', headers=UA), timeout=300), 'utf-8', errors='replace'))
    for x in R:
        if x['activite'] == 'Laverie' and x['longitude'] and not re.search('pressing', plat(x['name'])):
            p = [round(float(x['longitude']), 5), round(float(x['latitude']), 5)]
            if zones.proche(p)[0] <= M: B.append({'i': 'l' + x['id'], 'n': x['name'].strip() or 'Laverie', 'p': p, 'v': x['commune'], 'a': ' '.join(y for y in (x['numero'], x['voie']) if y), 's': 1})
    print('@ Acceslibre', len(B), [(x['n'], x['v']) for x in B])
except Exception as e: print('@ Acceslibre ECHEC', repr(e)[:150]); B = [x for x in (json.load(open('v1/laveries.json'))['lieux'] if os.path.exists('v1/laveries.json') else []) if x['i'][0] == 'l']
try:
    n = len(B)
    for jeu in [d for d in json.loads(lire('https://www.data.gouv.fr/api/1/datasets/?q=datatourisme&page_size=10'))['data'] if (d.get('organization') or {}).get('name') == 'ADN Tourisme'][:1]:
        for f in jeu['resources']:
            if f['title'] not in ('datatourisme-reg-idf.csv', 'datatourisme-reg-cvl.csv', 'datatourisme-reg-nor.csv', 'datatourisme-reg-bre.csv'): continue
            for x in csv.DictReader(io.StringIO(lire(f['url'], t=200).decode('utf-8', 'replace'))):
                if not re.search(r'laverie|lavomat|laundr|wash ?me', plat(x['Nom_du_POI'])) or not x['Longitude']: continue
                p = [round(float(x['Longitude']), 5), round(float(x['Latitude']), 5)]
                if zones.proche(p)[0] <= M: B.append({'i': 't' + re.sub(r'.*/', '', x['URI_ID_du_POI'])[-20:], 'n': x['Nom_du_POI'].strip(), 'p': p, 'v': x['Code_postal_et_commune'].partition('#')[2], 'a': x['Adresse_postale'].strip(), 's': 1})
    print('@ DATAtourisme', len(B) - n, [(x['n'], x['v']) for x in B[n:]])
except Exception as e: print('@ DATAtourisme ECHEC', repr(e)[:150])
U += [{k: v for k, v in x.items() if v} for x in B if not any(km(x['p'], y['p']) < .15 for y in U)]
# Deux fiches du même lieu.
V = []
for x in sorted(U, key=lambda x: -len(x)):
    if not any(km(x['p'], y['p']) < .03 for y in V): V.append(x)
print('@ Laveries OSM', len(V))
S = json.load(open('sources/etablissements.json')); aj = []
for siret, nom, metier, _, com, adr, lon, lat in S['etablissements']:
    if metier != 'Pressing' or not lon or not adr or not LAVERIE.search(plat(nom)): continue
    if any(km((lon, lat), y['p']) < .25 for y in V): continue
    aj.append({'i': 's' + siret, 'n': titre(nom).replace(' Sasu', ''), 'p': [lon, lat], 'v': NOMS.get(com, ''), 'a': voie(adr), 's': 1, 'q': 1})
print('@ Ajouts Sirene', len(aj), [(x['n'], x['v']) for x in aj])
V = sorted(V + aj, key=lambda x: x['i'])
for x in V:
    m = voisin(x['p']) if not x.get('q') else ''
    if m and plat(m) not in plat(x['n']): x['m'] = m
print('@ Près d\'un magasin', sum('m' in x for x in V), [(x['n'], x['m'], x['v']) for x in V if 'm' in x][:60])
avant = len(json.load(open('v1/laveries.json'))['lieux']) if os.path.exists('v1/laveries.json') else 0
if len(V) < max(40, .7 * avant): sys.exit(f'Trop peu : {len(V)} (avant : {avant})')
json.dump({'date': str(datetime.date.today()), 'lieux': V}, open('v1/laveries.json', 'w'), ensure_ascii=False, separators=(',', ':'))
