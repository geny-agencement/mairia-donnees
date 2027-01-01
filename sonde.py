import sys, os, re, json, html, urllib.parse, time
sys.path.insert(0, 'scripts')
import collectes as C
for d in ('pdf', 'web', 'brut', 'sna'): os.makedirs('sortie/' + d, exist_ok=True)
def garde(nom, u, maxi=2e7):
    b = C.lire(u); print('@brut', nom, u[:200], len(b or b''))
    if b and len(b) < maxi: open('sortie/' + nom, 'wb').write(b)
    return b or b''
def page(nom, u):
    h = C.page(u); open(f'sortie/web/{nom}.html', 'w').write(h); print('##', nom, u, len(h)); return h
R = 'https://geo.brest-metropole.fr/arcgis/rest/services/public/'
for s in ('GPB_ESP',):
    b = garde(f'brut/brest-{s}.json', R + s + '/MapServer/layers?f=json') or garde(f'brut/brest-{s}.json', R + s + '/MapServer?f=json')
    try: L = json.loads(b).get('layers', [])
    except Exception: L = []
    for x in L:
        if re.search(r'(?i)d[ée]chet|collecte|tourn|tri|ordure', x['name']): print('   COUCHE', x['id'], x['name'], [f['name'] for f in x.get('fields') or []][:30])
    for x in L:
        if re.search(r'(?i)tourn[ée]e|jour de passage|collecte', x['name']) and x['id'] not in (1412017, 1412005):
            for k in range(0, 14000, 2000):
                b = garde(f"brut/bc-{x['id']}-{k}.json", R + s + f"/MapServer/{x['id']}/query?where=1%3D1&outFields=*&returnGeometry=false&f=json&resultOffset={k}")
                if b'exceededTransferLimit' not in b: break
garde('brut/data-om.json', 'https://www.data.gouv.fr/api/1/datasets/tournees-de-collecte-des-ordures-menageres-jour-de-passage/')
garde('brut/data-se.json', 'https://www.data.gouv.fr/api/1/datasets/tournees-de-collecte-du-tri-selectif-jour-de-passage/')
Q = 'https://arcopole.quimper-bretagne-occidentale.bzh/arcgis/rest/services/extranet/L93_DECHET_APP_COLLECTE/MapServer/21/query?where=1%3D1&outFields=*&returnGeometry=true&f=geojson'
b = garde('brut/quimper-21.geojson', Q); print(b[:200])
garde('pdf/clcl.pdf', 'https://www.clcl.bzh/images/Calendriers_BAC_-_2027.pdf')
for x in json.loads(C.lire('https://covaltri77.fr/get-calendar-cities') or b'[]'):
    d = {y['slug']: y['value'] for y in x}; f = d['pdf'].split('/')[-1].replace('.pdf', '')
    b = garde('pdf/cov-' + f + '.pdf', 'https://covaltri77.fr/download-calendar/' + d['pdf'].replace('.pdf', '').replace('calendriers/', '', 1)) or garde('pdf/cov-' + f + '.pdf', 'https://covaltri77.fr/storage/' + d['pdf'])
b = garde('brut/nse-media.json', 'https://www.normandiesudeure.fr/wp-json/wp/v2/media?search=Calendrier-de-collecte-2027&per_page=100&_fields=source_url')
try:
    for x in json.loads(b): 
        if x['source_url'].endswith('.pdf'): garde('pdf/nse-' + x['source_url'].split('/')[-1], x['source_url'])
except Exception as e: print('nse', e)
garde('brut/abers.json', 'https://www.arcgis.com/sharing/rest/content/items/02d44b682b9b4b13b19514545691f531/data?f=json')
h = page('carto', 'https://www.cartobigouden.fr/dechets_pbs/index.html')
for s in re.findall(r'src="([^"]+\.js[^"]*)"', h):
    if not s.startswith('http'): garde('brut/carto-' + re.sub(r'\W', '_', s)[-70:], urllib.parse.urljoin('https://www.cartobigouden.fr/dechets_pbs/', s), 6e6)
h = page('lomb', 'https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/')
print([h[max(0, m.start() - 400):m.start() + 900] for m in re.finditer(r'rues\.php', h)][:1])
for s in set(re.findall(r'src="([^"]+\.js[^"]*)"', h)):
    if 'lombric.com' in s and 'theme' in s:
        t = C.page(s)
        for m in re.finditer(r'rues\.php|ajax/', t): print('LJS', s, t[max(0, m.start() - 700):m.start() + 700]); break
for q in ('commune=49&rue=102', 'rue=102'): print(q, (C.lire('https://www.lombric.com/ajax/rues.php?' + q) or b'')[:200])
garde('brut/quimperle-carte.json', 'https://www.quimperle-communaute.bzh/wp-json/')
h = page('snac', 'https://www.sna27.fr/'); L = [(t, u) for t, u in C.liens(h, 'https://www.sna27.fr/') if re.search('commune', u)]; print('SNA', len(L), L[:20])
h = page('snac2', 'https://www.sna27.fr/les-communes/'); L += [(t, u) for t, u in C.liens(h, 'https://www.sna27.fr/') if re.search('commune', u)]; print('SNA', len(L), L[20:90])
page('calameo', 'https://www.calameo.com/subscriptions/8446636')
for n, u in {'lander': 'https://www.pays-landerneau-daoulas.fr/decheteries/', 'valcordech': 'http://www.valcor.fr/ma-decheterie-bis/trouver-decheterie/', 'capdech': 'https://www.cap-sizun.bzh/transitions/dechets/ou-deposer-vos-dechets/', 'sietcoll': 'https://sietom77.com/dechetterie/', 'neubd': 'https://www.paysduneubourg.fr/accueil/carte-interactive/?carte=dechets', 'sygom': 'https://www.sygom.fr/', 'smictomfbl': 'https://www.smictom-fontainebleau.fr/', 'honfleur': 'https://www.ccphb.fr/vivre/environnement/dechets/', 'conches': 'https://www.conchesenouche.com/', 'pecqueuse': 'https://www.smitom-nord77.fr/decheteries/'}.items(): page(n, u)
