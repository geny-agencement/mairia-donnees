import sys, os, re, json, html, urllib.parse, time, urllib.request, unicodedata
sys.path.insert(0, 'scripts')
import collectes as C
for d in ('pdf', 'web', 'brut', 'fbl', 'sna', 'lomb'): os.makedirs('sortie/' + d, exist_ok=True)
def garde(nom, u, maxi=2e7):
    b = C.lire(u); print('@brut', nom, u, len(b or b''), flush=True)
    if b and len(b) < maxi: open('sortie/' + nom, 'wb').write(b)
    return b or b''
champs = 'NOM_VOIE,COMMUNE,FREQUENCE,TEXTE,OM_TEXTE,SE_TEXTE,' + ','.join(f'{k}_{j}' for k in ('OM', 'SE') for j in ('L', 'MA', 'ME', 'J', 'V', 'S'))
B = 'https://geo.brest-metropole.fr/arcgis/rest/services/public/GPB_ESP/MapServer/1412016/query?where=1%3D1&outFields=' + champs + '&returnDistinctValues=true&returnGeometry=false&orderByFields=COMMUNE,NOM_VOIE&f=json&resultOffset='
for k in range(0, 30000, 2000):
    if b'exceededTransferLimit' not in garde(f'brut/brv-{k}.json', B + str(k)): break
U = 'https://www.smictom-fontainebleau.fr/la-collecte/calendriers-de-collecte/'
h = garde('web/fbl.html', U).decode('utf8', 'ignore')
for u in re.findall(r"<option value='([^']+)'", h):
    n = u.rstrip('/').split('/')[-1]; x = garde(f'fbl/{n}.html', u).decode('utf8', 'ignore')
    for t, v in C.liens(x, u):
        if re.search(r'(?i)calendrier.*\.pdf|collecte.*\.pdf|202[67].*\.pdf', v) and 'glement' not in v: garde(f'pdf/fbl-{n}-' + urllib.parse.unquote(v.split('/')[-1])[:60], v)
h = C.page('https://www.sna27.fr/'); vus = set()
for t, u in dict.fromkeys(C.liens(h, 'https://www.sna27.fr/')):
    if '/les-61-communes/' in u:
        x = C.page(u); i = x.find('Jours de collecte'); n = u.rstrip('/').split('/')[-1]
        for v in re.findall(r'href="([^"]+)"', x[i:i + 2500])[:3]:
            if '.pdf' in v: print('SNA', n, v); v not in vus and garde('pdf/sna-' + urllib.parse.unquote(v.split('/')[-1])[:80], v); vus.add(v)
base = 'https://www.normandiesudeure.fr/wp-content/uploads/2026/12/Calendrier-de-collecte-2027-'
for s in ('Rugles', 'Verneuil', 'Verneuil-dAvre', 'Verneuil-dAvre-et-dIton', 'Verneuil-d-Avre-et-d-Iton', 'Verneuil-sur-Avre', 'Verneuil-dAvre-et-dIton-1', 'Verneuil-secteur-1', 'Juignettes', 'Neaufles-Auvergny', 'Le-Lesme', 'Sainte-Marie-dAttez', 'Saint-Marie-dAttez', 'Les-Baux-de-Breteuil', 'Francheville', 'La-Gueroulde', 'Conde-sur-Iton', 'Mousseaux-Neuville', 'Nonancourt', 'Champignolles', 'La-Vieille-Lyre', 'Saint-Sulpice-de-Grimbouville'): garde(f'pdf/nse-{s}.pdf', base + s + '.pdf')
L = {}
class Sans(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
op = urllib.request.build_opener(Sans)
for i, n in (('49', 'dammarie'), ('', '')):
    pass
h = C.page('https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/'); D = {}
for i, n in re.findall(r'<option value="(\d+)"\s*>\s*([^<]+?)\s*</option>', h):
    r = json.loads(C.lire('https://www.lombric.com/ajax/rues.php?commune=' + i) or b'{}')
    if r.get('rues'): D[html.unescape(n)] = (i, r['rues'])
print('RUES', {k: len(v[1]) for k, v in D.items()}, flush=True)
for n, (i, R) in D.items():
    L[n] = {}
    for r in R:
        u = f"https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/?commune={i}&rue={r['id']}"; v = None
        try: op.open(urllib.request.Request(u, headers={'User-Agent': C.AGENT}), timeout=60)
        except urllib.error.HTTPError as e: v = e.headers.get('Location') if e.code in (301, 302, 303, 307) else str(e.code)
        except Exception as e: v = repr(e)[:60]
        L[n][r['name']] = v; time.sleep(1.3)
    json.dump(L, open('sortie/brut/lombric-rues.json', 'w'), ensure_ascii=False); print(n, len(L[n]), sorted(set(map(str, L[n].values()))), flush=True)
for v in sorted({v for x in L.values() for v in x.values() if v and v.startswith('http')}): garde('lomb/' + v.rstrip('/').split('/')[-1] + '.html', v)
