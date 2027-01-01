import sys, os, re, json, html, urllib.parse, time
sys.path.insert(0, 'scripts')
import collectes as C
for d in ('pdf', 'web', 'brut', 'sna', 'brest', 'lomb'): os.makedirs('sortie/' + d, exist_ok=True)
def garde(nom, u, maxi=2e7):
    b = C.lire(u); print('@brut', nom, u[:220], len(b or b''))
    if b and len(b) < maxi: open('sortie/' + nom, 'wb').write(b)
    return b or b''
def page(nom, u):
    h = C.page(u); open(f'sortie/web/{nom}.html', 'w').write(h); print('##', nom, u, len(h)); return h
b = garde('brest/21.pdf', 'https://echanges.brest-metropole.fr/VIPDU72/Brestfr/dechets/Calendriers_collecte/SECTEUR_21.pdf')
if b:
    for n in range(18, 36): garde(f'brest/{n}.pdf', f'https://echanges.brest-metropole.fr/VIPDU72/Brestfr/dechets/Calendriers_collecte/SECTEUR_{n}.pdf')
page('brest', 'https://brest.fr/gerer-mon-quotidien/dechets/la-collecte-des-dechets')
R = 'https://geo.brest-metropole.fr/arcgis/rest/services/public/GPB_ESP/MapServer/1412016/query?where=1%3D1&outFields=NOM_VOIE,COMMUNE,SECTEUR,FREQUENCE&returnDistinctValues=true&returnGeometry=false&orderByFields=COMMUNE,NOM_VOIE&f=json&resultOffset='
for k in range(0, 20000, 2000):
    b = garde(f'brut/rues-{k}.json', R + str(k))
    if b'exceededTransferLimit' not in b: break
for i in ('65f99fbd2bfe410ba2cec76d7c33aef0', '4568103ab1384de8b42c4227b41c922f'):
    b = garde(f'brut/abers-{i}.json', f'https://www.arcgis.com/sharing/rest/content/items/{i}/data?f=json')
    for u in sorted(set(re.findall(rb'https://[^"]+/(?:FeatureServer|MapServer)/\d+', b)))[:12]:
        u = u.decode(); print('   COUCHE', u); k = re.sub(r'\W', '_', u[-60:])
        garde(f'brut/ab-{k}.json', u + '/query?where=1%3D1&outFields=*&returnGeometry=false&f=json'); 
h = page('lomb', 'https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/?commune=49&rue=102')
import urllib.request
for q in ('commune=49&rue=102', 'commune=49&rue=8', 'commune=49&rue=109'):
    try:
        r = urllib.request.urlopen(urllib.request.Request('https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/?' + q, headers={'User-Agent': C.AGENT}), timeout=60); x = r.read().decode('utf8', 'ignore'); print('LOMB', q, r.geturl(), re.findall(r'<title>(.*?)</title>', x)[:1], [v for t, v in C.liens(x, r.geturl()) if 'dammarie' in v][:5])
    except Exception as e: print('LOMB', q, e)
    time.sleep(1.5)
h = page('sitemap', 'https://www.lombric.com/sitemap.xml'); 
for u in re.findall(r'<loc>([^<]+)</loc>', h)[:30]:
    if 'page' in u or 'collecte' in u:
        x = C.page(u); S = re.findall(r'<loc>([^<]*collecte-des-dechets/[^<]+)</loc>', x); print('SM', u, len(x), len(S))
        for v in S:
            if re.search('secteur|melun|dammarie|le-mee|fargeau|penil', v): print('   S', v); open('sortie/lomb/' + v.rstrip('/').split('/')[-1] + '.html', 'w').write(C.page(v))
def pdfs(pre, nom, u, motif):
    h = page(nom, u)
    for t, v in dict.fromkeys(C.liens(h, u)):
        if re.search(motif, v): print('   L', t[:80], '|', v); 
        if re.search(motif, v) and '.pdf' in v.lower(): garde('pdf/' + pre + '-' + urllib.parse.unquote(v.split('/')[-1])[:80], v)
    return h
pdfs('fbl', 'fbl', 'https://www.smictom-fontainebleau.fr/la-collecte/calendriers-de-collecte/', r'(?i)\.pdf|calendrier')
page('fbld', 'https://www.smictom-fontainebleau.fr/la-collecte/les-decheteries/')
h = C.page('https://www.sna27.fr/')
for t, u in dict.fromkeys(C.liens(h, 'https://www.sna27.fr/')):
    if '/les-61-communes/' in u: open('sortie/sna/' + u.rstrip('/').split('/')[-1] + '.html', 'w').write(C.page(u))
epci = {c: e for c, e in C.EPCI_DE.items()}
for c, e in epci.items():
    if 'Normandie Sud Eure' in e and c in C.NOM:
        s = re.sub(r'\s+', '-', ''.join(x for x in __import__('unicodedata').normalize('NFD', C.NOM[c].replace("'", '-')) if not __import__('unicodedata').combining(x)))
        garde('pdf/nse-' + s + '.pdf', f'https://www.normandiesudeure.fr/wp-content/uploads/2026/12/Calendrier-de-collecte-2027-{s}.pdf')
for n, u in {'quimperleco': 'https://www.quimperle-communaute.bzh/wp-json/novacity-osm-front/v1/', 'morlaixd': 'https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/decheteries', 'sygom2': 'https://www.sygom.fr/decheteries/', 'conchesd': 'https://www.paysdeconches.fr/', 'ccpavr': 'https://www.ccpavr.fr/', 'briedesrivieres': 'https://www.ccbrc.fr/', 'sietdh': 'https://widgets.publidata.io/NKx0JtBgVX/decheteries/'}.items(): page(n, u)
t = C.page('https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/decheteries'); i = t.find('Horaires d')
for m in re.finditer(r'Horaires d[eé]ch', t): print('MOR', re.sub(r'\s+', ' ', t[max(0, m.start() - 500):m.start() + 500])[:1000])
for s in ('1gqz', ): pass
for c in ('blandy-les-tours', 'moisenay', 'seine-port', 'melun'): 
    h = C.page(f'https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/{c}/')
    for t, v in C.liens(h, 'https://www.lombric.com/'):
        if 'alendrier' in v and '.pdf' in v: garde('pdf/lomb-' + v.split('/')[-1], v)
for y in ('2026', '2027'): garde(f'pdf/lomb-melun-{y}.pdf', f'https://www.lombric.com/wp-content/uploads/2026/12/Calendrier-{y}-Melun.pdf')
