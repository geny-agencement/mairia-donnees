"""Déchetteries : les horaires sont relevés à la main sur les pages officielles, dans sources/decheteries.json (« vu » : date du relevé par réseau).
Le robot relit les pages qui l'acceptent : si jours ou heures y ont bougé depuis le relevé, l'appli invite à vérifier et la veille prévient. Écrit v1/decheteries.json.
h : périodes (du, au en MM-JJ ; j : lundi à dimanche) ; f : jours fériés fermés, « tous » ou MM-JJ, absent si inconnu ; fh : horaires des autres jours fériés (« 7 » : ceux du dimanche) ;
x : exceptions datées (t : à lire ; j : horaires du jour ; s : de la semaine ; ni l'un ni l'autre : fermée) ; m : à savoir ; q : 1 position approchée. Réseau, c : accès ; c2 : 1 page officielle modifiée depuis le relevé."""
import datetime, html, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from regles import Regles
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
AUJ = datetime.date.today(); D = json.load(open('sources/decheteries.json')); VU = 'sources/decheteries-vu.json'
vu = json.load(open(VU)) if os.path.exists(VU) else {}
# Sites qui refusent les robots, ou dont la page ne contient pas les horaires en clair : contrôle à la main (rappel de la veille).
PAGES = ('sqy', 'nogent', 'courville', 'coeur', 'villiers', 'houdan', 'ccpif', 'artenay', 'siom', 'sgbs',
         'brest', 'qbo', 'landivisiau', 'abers', 'hautleon', 'crozon', 'douarnenez', 'fouesnant', 'bigoudensud', 'hautbigouden', 'lesneven', 'arree',
         'sietrem', 'lombric', 'smitomnord', 'sigidurs', 'sietom', 'geeode', 'valleeloing', 'epn', 'seineeure', 'sna')
def lire(u):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode('utf8', 'ignore')
        except Exception as e:
            if getattr(e, 'code', 0) in (404, 410): return '' if u.endswith('robots.txt') else None
            err = e; time.sleep(5)
    print('!', u, repr(err)[:90])
def empreinte(h):
    x = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style|nav|footer).*?</\1>', ' ', h))).lower()
    x = re.sub(r'(\d{1,2}) ?[h:] ?(\d\d)?(?!\w)', lambda m: f"{int(m[1])}h{'' if (m[2] or '00') == '00' else m[2]}", re.sub(r'\s+', ' ', x))
    return ' '.join(re.findall(r'\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|ferm[ée]\w*|\d{1,2}h(?:\d\d)?|\d{1,2}(?:er)? (?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[ûu]t|septembre|octobre|novembre|d[ée]cembre))\b', x))
for r in PAGES:
    R = D['reseaux'][r]; u = R['u']; robots = lire('/'.join(u.split('/')[:3]) + '/robots.txt')
    if robots is None or not Regles(robots).permis(u): print('@', r, 'pas lu : robots.txt'); continue
    h = lire(u); e = empreinte(h) if h else ''
    if e.count('h') < 4: print('@', r, 'page illisible'); continue
    v = vu.get(r)
    if not v or v['releve'] != R['vu']: vu[r] = v = {'releve': R['vu'], 'e': e}
    v['lu'] = str(AUJ)
    if e == v['e']: v.pop('change', None)
    elif 'change' not in v: v['change'] = str(AUJ); print('@', r, 'CHANGÉ')
json.dump(vu, open(VU, 'w'), ensure_ascii=False, indent=1)

COMMUNES = json.load(open('v1/index.json'))['communes']; RUB = json.load(open('sources/rubriques.json'))['communes']
def groupe(c):
    if c in D['exceptions']: return D['exceptions'][c]
    f = f'v1/collectes/{c}.json'; n = json.load(open(f))['source']['n'] if os.path.exists(f) else ''
    return D['collecteurs'].get(n) or D['intercos'].get(RUB.get(c, {}).get('epci'))
G = {c[0]: groupe(c[0]) for c in COMMUNES}; ids = [s['i'] for s in D['sites']]
HEURE = re.compile(r'\d{1,2}:\d\d-\d{1,2}:\d\d(,\d{1,2}:\d\d-\d{1,2}:\d\d)*$')
for s in D['sites']:
    for j in [*(j for p in s['h'] for j in p['j']), *(x['j'] for x in s.get('x', []) if 'j' in x)]: assert not j or HEURE.match(j), (s['i'], j)
    assert s['r'] in D['reseaux'] and ids.count(s['i']) == 1, s['i']
assert all(i in ids for g in D['groupes'].values() for i in g)
sans = [c[1] for c in COMMUNES if not G[c[0]] and c[0][:2] in ('28', '78')]; print('@ Déchetteries', len(ids), '; communes sans réseau connu', len(sans), sans, ', par département', {d: sum(1 for c, g in G.items() if c[:2] == d and not g) for d in sorted({c[:2] for c in G})})
if len(sans) > 30: sys.exit('Trop de communes sans déchetterie : les ramassages ont dû changer.')
json.dump({'date': str(AUJ), 'reseaux': {k: {a: b for a, b in {**r, 'c2': int('change' in vu.get(k, {}))}.items() if b} for k, r in D['reseaux'].items()},
           'sites': [{**s, 'x': [x for x in s['x'] if len(x['au']) < 10 or x['au'] >= str(AUJ)]} if 'x' in s else s for s in D['sites']], 'groupes': D['groupes'], 'communes': {c: g for c, g in G.items() if g}}, open('v1/decheteries.json', 'w'), ensure_ascii=False, separators=(',', ':'))
