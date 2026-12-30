"""Laveries : OpenStreetMap (ODbL), complétée par la base Sirene de l'Insee quand le nom est bien celui d'une laverie. Écrit v1/laveries.json.
s : 1 libre-service ; b : pressing aussi ; c : carte bancaire ; h : horaires au format OpenStreetMap ; q : 1 à confirmer (Sirene seule)."""
import collections, datetime, html, json, math, os, re, sys, time, unicodedata, urllib.parse, urllib.request
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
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
bb = f'{min(c[4] for c in COMMUNES) - M / 111:.3f},{min(c[3] for c in COMMUNES) - M / 73:.3f},{max(c[4] for c in COMMUNES) + M / 111:.3f},{max(c[3] for c in COMMUNES) + M / 73:.3f}'
O = overpass(f'[out:json][timeout:80][bbox:{bb}];(nwr[shop=laundry];nwr[shop=dry_cleaning][self_service~"^(yes|only)$"];nwr[amenity=vending_machine][vending~"laundry|washing"];nwr[amenity=washing_machine];);out tags center;')
if O: json.dump(sorted(O, key=lambda x: (x['type'], x['id'])), open(COPIE, 'w'), ensure_ascii=False, separators=(',', ':'))
elif os.path.exists(COPIE): O = json.load(open(COPIE)); print('@ OpenStreetMap injoignable : copie précédente')
else: sys.exit('OpenStreetMap injoignable et aucune copie.')
print('@ OSM', len(O), collections.Counter(k + '=' + x['tags'][k] for x in O for k in x['tags'] if k in ('shop', 'self_service', 'dry_cleaning', 'laundry_service', 'amenity', 'payment:cards', 'payment:credit_cards', 'dryer')))
def ville(p):
    b = lire(f'https://data.geopf.fr/geocodage/reverse?lon={p[0]}&lat={p[1]}&index=address&limit=1', t=30); time.sleep(.1)
    try: q = json.loads(b)['features'][0]['properties']; return q['city'], q.get('name', ''), q.get('distance', 999)
    except Exception: return '', '', 999
U = []
for x in O:
    t = x['tags']; q = x if 'lat' in x else x.get('center'); n = ' '.join(html.unescape(t.get('name') or t.get('brand') or t.get('operator') or '').split())
    if not q or t.get('access') in ('private', 'no', 'customers') or any(k.startswith(('disused', 'abandoned')) for k in t) or t.get('opening_hours') in ('closed', 'off'): continue
    p = [round(q['lon'], 5), round(q['lat'], 5)]
    if min(km(p, (c[3], c[4])) for c in COMMUNES) > M: continue
    # Un pressing classé « laundry » sans libre-service n'aide pas un vacancier.
    libre = oui(t.get('self_service')) or t.get('shop') != 'laundry' or bool(LAVERIE.search(plat(n)))
    if not libre and (t.get('self_service') == 'no' or re.search(r'pressing|nettoyage|repassage|teinturerie|(5|cinq) ?a ?sec|blanchisserie', plat(n))): continue
    v, rue, d = ville(p); a = ' '.join(y for y in (t.get('addr:housenumber'), t.get('addr:street')) if y) or (rue if d <= 25 else '')
    U.append({'i': x['type'][0] + str(x['id']), 'n': f'Laverie, {n}' if re.match(r'(intermarche|super u|hyper u|u express|carrefour|leclerc|e leclerc|auchan|casino|netto|lidl|total|esso|avia)', plat(n)) else n or 'Laverie', 'p': p, 'v': v or t.get('addr:city', ''), **{k: y for k, y in {'a': a, 't': (t.get('phone') or t.get('contact:phone') or '').split(';')[0].strip(), 'u': site(t.get('website') or t.get('contact:website')), 'h': t.get('opening_hours', ''), 's': int(libre), 'c': int(any(oui(t.get('payment:' + m)) for m in ('cards', 'credit_cards', 'debit_cards', 'visa', 'mastercard', 'contactless'))), 'b': int(oui(t.get('dry_cleaning')))}.items() if y}})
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
for x in V: pass
avant = len(json.load(open('v1/laveries.json'))['lieux']) if os.path.exists('v1/laveries.json') else 0
if len(V) < max(40, .7 * avant): sys.exit(f'Trop peu : {len(V)} (avant : {avant})')
json.dump({'date': str(datetime.date.today()), 'lieux': V}, open('v1/laveries.json', 'w'), ensure_ascii=False, separators=(',', ':'))
