import sys, os, re, json, html, urllib.parse, time
sys.path.insert(0, 'scripts')
import collectes as C
for d in ('pdf', 'web', 'brut', 'lombric'): os.makedirs('sortie/' + d, exist_ok=True)
def garde(nom, u, maxi=2e7):
    b = C.lire(u); print('@brut', nom, u[:200], len(b or b''))
    if b and len(b) < maxi: open('sortie/' + nom, 'wb').write(b)
    return b or b''
def page(nom, u):
    h = C.page(u); open(f'sortie/web/{nom}.html', 'w').write(h); print('##', nom, u, len(h))
    for t, v in dict.fromkeys(C.liens(h, u)):
        if re.search(r'\.pdf|calend', v, re.I): print('   L', t[:60], '|', v)
    return h
vus = set()
def pdfs(pre, h, u, motif):
    for t, v in C.liens(h, u):
        if re.search(motif, v) and v.lower().endswith('.pdf') and v not in vus:
            vus.add(v); garde('pdf/' + pre + '-' + urllib.parse.unquote(v.split('/')[-1])[:90], v)
for s in ('ibtn', 'ccrs', 'lpa', 'ccpavr'):
    u = f'https://www.precoval.fr/calendrier-de-collecte-2027-{s}/'; pdfs('prec-' + s, page('prec-' + s, u), u, '2027')
for n in range(1, 9):
    u = 'https://www.normandiesudeure.fr/systeme/documentheque/' + (f'page/{n}/' if n > 1 else '') + '?documents_category=198'
    a = len(vus); pdfs('nse', page(f'nse{n}', u), u, '2027')
    if len(vus) == a: break
u = 'https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/dechets'; pdfs('mor', page('mor', u), u, 'calendrier')
u = 'https://www.pays-iroise.bzh/mon-quotidien/dechets/collecte-des-dechets-et-consignes-de-tri/'; pdfs('iro', page('iro', u), u, r'V\d|20(26|27)/\d\d/[A-Z]')
b = garde('brut/cov.json', 'https://covaltri77.fr/get-calendar-cities')
try:
    for x in json.loads(b):
        p = x.get('pdf') if isinstance(x, dict) else None
        if p: garde('pdf/cov-' + p.split('/')[-1], 'https://covaltri77.fr/storage/' + p)
except Exception as e: print('cov', e)
h = C.page('https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/')
if not h: h = C.page('https://www.lombric.com/collecte-des-dechets/')
ids = re.findall(r'<option value="(\d+)"\s*>\s*([^<]+?)\s*</option>', h); L = {}
for i, n in ids:
    try: L[n] = json.loads(C.lire('https://www.lombric.com/ajax/rues.php?commune=' + i) or b'{}')
    except Exception as e: L[n] = {'err': str(e)}
json.dump(L, open('sortie/brut/lombric.json', 'w'), ensure_ascii=False); print('lombric', len(L))
for n, d in L.items():
    if d.get('url') and d['url'] not in vus: vus.add(d['url']); open('sortie/lombric/' + d['url'].rstrip('/').split('/')[-1] + '.html', 'w').write(C.page(d['url']))
print('ROBOTS brest', (C.R_ if hasattr(C, 'R_') else ''))
for nom, u in {'ccpbs': 'https://www.ccpbs.fr/rubrique-services/dechets-gestion-des-dechets/la-collecte/informations-pratiques/', 'cchpb': 'https://www.cchpb.bzh/vivre-et-habiter/gestion-des-dechets/la-collecte/', 'clcl': 'https://www.clcl.bzh/environnement/dechets/150-collecte', 'abers': 'https://www.paysdesabers.bzh/services-et-demarches/gestion-des-dechets/collecte-en-porte-a-porte/', 'abers2': 'https://www.paysdesabers.bzh/actualites/collecte-dechets-fin-annee-attention-aux-impairs/', 'sna': 'https://www.sna27.fr/vivre-ici/environnement/dechets/', 'snad': 'https://www.sna27.fr/vivre-ici/environnement/les-decheteries/', 'sirmo': 'https://www.sirmotom.fr/?horaires-dechetteries', 'sigidurs': 'https://www.sigidurs.fr/', 'sig29': 'https://www.sigidurs.fr/2026/12/29/distribution-tout-le-mois-de-decembre/', 'neub': 'https://www.paysduneubourg.fr/calendrier-de-collecte-2026/', 'neub27': 'https://www.paysduneubourg.fr/calendrier-de-collecte-2027/', 'capsizun': 'https://www.cap-sizun.bzh/transitions/dechets/', 'morde': 'https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/decheteries', 'landiv': 'https://www.paysdelandi.com/ma-vie-quotidienne/mes-dechets/', 'sietd': 'https://sietom77.com/dechetterie/', 'covd': 'https://covaltri77.fr/decheteries', 'sietrem': 'https://www.sietrem.fr/je-gere-mes-dechets/je-trie-mes-dechets/les-calendriers-de-collecte/', 'lander': 'https://www.pays-landerneau-daoulas.fr/vivre-ici/dechets/decheteries/', 'valcor': 'https://www.quimperle-communaute.bzh/vivre-ici/environnement/la-gestion-des-dechets/les-collectes-de-dechets/'}.items(): page(nom, u)
t = C.page('https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/decheteries')
for v in dict.fromkeys(re.findall(r'"([^"]*[Hh]oraires[^"]*\.(?:png|jpe?g|webp)[^"]*)"', t)): garde('brut/img-morlaix-' + re.sub(r'\W', '_', v.split('/')[-1])[:50] + '.png', urllib.parse.urljoin('https://www.morlaix-communaute.bzh/', html.unescape(v)))
