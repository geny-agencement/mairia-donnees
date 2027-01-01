import sys, os, re, json, html, urllib.parse, urllib.request
sys.path.insert(0, 'scripts')
import collectes as C
for d in ('web', 'brut'): os.makedirs('sortie/' + d, exist_ok=True)
def garde(nom, u):
    b = C.lire(u); print('@brut', nom, u, len(b or b''), flush=True)
    if b: open('sortie/' + nom, 'wb').write(b)
    return b or b''
garde('brut/morlaix.png', 'https://www.morlaix-communaute.bzh/fileadmin/mediatheque/Pole_environnement/Dechets/Horaires_decheteries.PNG')
for f in ('dechetterie_jours_feries_generateur', 'season_switch'): garde(f'brut/{f}.js', f'https://www.sirmotom.fr/sirmotom/js/{f}.js')
garde('web/sirmotom.html', 'https://www.sirmotom.fr/?horaires-dechetteries')
h = garde('web/sdomode.html', 'https://www.sdomode.fr/decheteries/').decode('utf8', 'ignore'); h += garde('web/sdomode2.html', 'https://www.sdomode.fr/decheteries/espace-particuliers/').decode('utf8', 'ignore')
for t, u in dict.fromkeys(C.liens(h, 'https://www.sdomode.fr/')):
    if re.search(r'decheterie-d|tab_horaires', u): garde('web/sd-' + u.rstrip('/').split('/')[-1].replace('.pdf', '') + ('.pdf' if '.pdf' in u else '.html'), u)
garde('web/roumois.html', 'https://www.roumoiseine.fr/dechetteries/')
garde('web/smitomnord.html', 'https://www.smitom-nord77.fr/les-decheteries/horaires-et-localisation-des-decheteries/')
garde('web/landerneau.html', 'https://www.pays-landerneau-daoulas.fr/decheteries-horaires-et-acces/')
h = garde('web/landerneau0.html', 'https://www.pays-landerneau-daoulas.fr/nos-dechets-nos-ressources/').decode('utf8', 'ignore')
for t, u in dict.fromkeys(C.liens(h, 'https://www.pays-landerneau-daoulas.fr/')):
    if re.search(r'(?i)d[ée]ch[èe]ter', t + u): print('   LAND', t[:60], u); garde('web/land-' + u.rstrip('/').split('/')[-1][:60] + '.html', u)
def geo(q):
    u = 'https://data.geopf.fr/geocodage/search?' + urllib.parse.urlencode({'q': q, 'limit': 2})
    for f in json.load(urllib.request.urlopen(u, timeout=30))['features']: print('GEO', q, '|', f['geometry']['coordinates'], f['properties'].get('label'), f['properties'].get('type'), round(f['properties'].get('score', 0), 2))
for q in ['831 rue Guillaume Le Conquérant 27160 Breteuil', 'Le Boulay Mesnils-sur-Iton 27240', 'ZA du Petit Hanoy 27250 Rugles', "Rue Marie Harel 27130 Verneuil d'Avre et d'Iton", 'Saint-Roch 29830 Ploudalmézeau', 'Gavré 29810 Plouarzel', 'Toulibil 29217 Plougonvelin', 'Keryar 29830 Plourin', 'Bel-Air 29290 Milizac-Guipronvel', '11 rue des Prés Saint-Martin 77130 Montereau-Fault-Yonne', 'Route de Saint-Ange 77940 Voulx', 'Rue du Cocheret 77520 Montigny-Lencoup']: 
    try: geo(q)
    except Exception as e: print(q, e)
for dep in ('27', '29', '77'):
    q = f'[out:json][timeout:120];area["ref:INSEE"="{dep}"][admin_level=6]->.a;nwr(area.a)[amenity=recycling][recycling_type=centre];out tags center;'
    try: open(f'sortie/brut/osm-{dep}.json', 'wb').write(urllib.request.urlopen(urllib.request.Request('https://overpass-api.de/api/interpreter', data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': C.AGENT}), timeout=150).read()); print('OSM', dep)
    except Exception as e: print('OSM', dep, e)
