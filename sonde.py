import csv, io, json, os, re, urllib.request, sys
os.makedirs('sortie/brut', exist_ok=True); csv.field_size_limit(10**8)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def g(u, n=None):
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90); b = r.read()
    except Exception as e: print('ECHEC', u, e, flush=True); return b''
    print('OK', u, len(b), flush=True); n and open('sortie/brut/' + n, 'wb').write(b); return b
g('https://www.wash-megroup.com/robots.txt', 'r1.txt'); g('https://stores.revolution-laundry.com/robots.txt', 'r2.txt')
g('https://www.wash-megroup.com/fr-fr/mentions-legales/', 'ml.html'); g('https://www.wash-megroup.com/fr-fr/cgvu/', 'cgvu.html')
r = urllib.request.urlopen(urllib.request.Request('https://www.data.gouv.fr/fr/datasets/r/93ae96a7-1db7-4cb4-a9f1-6d778370b640', headers=UA), timeout=300)
R = csv.DictReader(io.TextIOWrapper(r, 'utf-8', errors='replace')); print(R.fieldnames)
L = [x for x in R if re.search('laverie|pressing|laundr|wash', (x.get('activite') or x.get('activity') or '') + ' ' + (x.get('name') or '') , re.I)]
L = [x for x in L if (x.get('postal_code') or x.get('code_postal') or '')[:2] in ('78', '28', '29', '77', '27')]
json.dump([{k: v for k, v in x.items() if v} for x in L], open('sortie/brut/acces.json', 'w'), ensure_ascii=False); print(len(L))
