import json, re, os, urllib.request
os.makedirs('sortie/brut', exist_ok=True)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def g(u, n=None):
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60); b = r.read(); print('OK', u, len(b), r.headers.get('Last-Modified'), flush=True); n and open('sortie/brut/' + n, 'wb').write(b); return b
B = 'https://files.data.gouv.fr/meteofrance/data/vigilance/metropole/2027/01/01/'
L = re.findall(r'/01/01/(\d{6})/"', g(B).decode()); print(L)
x = g(B + L[-1] + '/').decode(); print(re.findall(r'href="([^"]+)"', x))
for f in ('CDP_TEXTES_VIGILANCE.json', 'CDP_CARTE_EXTERNE.json'):
    try: g(B + L[-1] + '/' + f, f)
    except Exception as e: print(f, e)
