import json, re, os, urllib.request, urllib.parse, urllib.error
os.makedirs('sortie/brut', exist_ok=True)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def g(u, n=None):
    try: b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
    except Exception as e: print('ECHEC', u, e); return b''
    print('OK', u, len(b)); n and open('sortie/brut/' + n, 'wb').write(b); return b
j = json.loads(g('https://feeds.meteoalarm.org/api/v1/warnings/feeds-france'))
W = j.get('warnings', j); print(len(W))
fin = [w for w in W if re.search('Finist|Eure|Yvelines|Seine-et-Marne', json.dumps(w, ensure_ascii=False))]
json.dump(fin[:14], open('sortie/brut/ma.json', 'w'), ensure_ascii=False, indent=1)
for q in ('vigilance météorologique', 'vigilance meteo france bulletin textes'):
    d = json.loads(g('https://www.data.gouv.fr/api/1/datasets/?page_size=8&q=' + urllib.parse.quote(q)) or b'{}')
    for x in d.get('data', []):
        print('DS', x['title'], '|', (x.get('organization') or {}).get('name'), x['page'], x.get('license'))
        if 'vigilance' in x['title'].lower():
            for r in x['resources'][:12]: print('     ', r['title'], r['url'], r.get('last_modified'))
for u in ('https://object.files.data.gouv.fr/meteofrance/data/vigilance/metropole/', 'https://object.files.data.gouv.fr/meteofrance/?list-type=2&prefix=data/vigilance&max-keys=30', 'https://object.files.data.gouv.fr/meteofrance-vigilance/?list-type=2&max-keys=30'): print(g(u)[:1500].decode('utf8', 'ignore'))
