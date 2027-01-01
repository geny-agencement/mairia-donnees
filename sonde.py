import json, re, os, urllib.request
os.makedirs('sortie/brut', exist_ok=True)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def g(u, n=None):
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60); b = r.read()
    except Exception as e: print('ECHEC', u, e); return b''
    print('OK', u, len(b), r.headers.get('Last-Modified')); n and open('sortie/brut/' + n, 'wb').write(b); return b
b = g('https://files.data.gouv.fr/meteofrance/data/vigilance/vigilance-hexagone-tree.json', 'tree.json')
S = re.findall(r'[^"\s]*2026/12/(?:30|31)[^"\s]*|[^"\s]*2027[^"\s]*', b.decode('utf8', 'ignore')); print(len(S), S[-20:]); print(b[:800], b[-1500:])
for u in ('https://files.data.gouv.fr/meteofrance/data/vigilance/metropole/2027/01/01/', 'https://files.data.gouv.fr/meteofrance/data/vigilance/metropole/2026/12/31/'): print(g(u)[:1500])
