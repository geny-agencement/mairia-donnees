"""Contrôle ponctuel : 30 communes tirées au sort, comparées aux sources officielles et à leur propre site."""
import json, random, re, subprocess, sys, os, time, urllib.request, urllib.parse, concurrent.futures as cf
sys.path.insert(0, 'scripts'); import collectes as K
GRAINE = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
tous = {c['code']: c for c in K.COMMUNES}; random.seed(GRAINE); L = random.sample(sorted(tous), 30)
os.makedirs('controle', exist_ok=True); R = {c: {'nom': tous[c]['nom']} for c in L}
UA = {'User-Agent': 'Mozilla/5.0 (compatible; MairiaBot/1.0; +https://github.com/geny-agencement/mairia-donnees)'}
def va(u, n=3000000):
    r = urllib.request.Request(urllib.parse.quote(u, safe="%/:=&?~#+!$,;'@()*[]"), headers=UA)
    with urllib.request.urlopen(r, timeout=40) as x: return x.status, x.read(n).decode('utf8', 'ignore'), x.geturl()
def js(u): return json.loads(va(u)[1])
norme = lambda t: re.sub(r'\D', '', re.sub(r'^\+33|^0033', '0', re.sub(r'[ .]', '', t or '')))
# 1. Ramassages : relire chez le collecteur en gardant le document affiché à côté.
DOC, pdf0, poser0, dernier = {}, K.ouvrir, K.poser, [None, None]
def ouvrir(u):
    b = K.lire(u)
    if not b or not b.startswith(b'%PDF'): return None
    dernier[:] = [u, b]; return K.pdfplumber.open(K.io.BytesIO(b))
def poser(s, c, *a): DOC.setdefault(c, []).append(tuple(dernier)); return poser0(s, c, *a)
K.ouvrir, K.poser = ouvrir, poser
en = {c: json.load(open(f'v1/collectes/{c}.json')) for c in L if os.path.exists(f'v1/collectes/{c}.json')}
NOMS = {'SIRTOM de Courville-sur-Eure': 'courville', 'SICTOM Sud Yvelines': 'sudyvelines', 'Communauté de communes du Pays Houdanais': 'houdan', 'SICTOM de Nogent-le-Rotrou': 'nogent', "Communauté de communes Cœur d'Yvelines": 'coeuryvelines', 'Communauté de communes des Portes Euréliennes': 'portes', 'SICTOM de Châteaudun': 'chateaudun', "Communauté de communes Les Portes de l'Île-de-France": 'ccpif', "SIRTOM de la région d'Artenay": 'artenay', 'Saint-Quentin-en-Yvelines': 'saintquentin'}
for s in sorted({x['source']['n'] for x in en.values() if x['collectes']}):
    dernier[:] = [None, None]
    try: getattr(K, NOMS[s])()
    except Exception as e: print('@ ECHEC', s, e)
for c in L:
    x = en.get(c); r = R[c]; r['source'] = x['source'] if x else None; r['lignes'] = x['collectes'] if x else []
    for i, (u, b) in enumerate(dict((d[0], d) for d in DOC.get(c, []) if d[0]).values()):
        if i > 1 or x['source']['n'] in ('SICTOM de Nogent-le-Rotrou', "Communauté de communes Cœur d'Yvelines", "SIRTOM de la région d'Artenay", 'Saint-Quentin-en-Yvelines'): break
        open('/tmp/d.pdf', 'wb').write(b); subprocess.run(['pdftoppm', '-r', '80', '-l', '2', '-png', '/tmp/d.pdf', f'controle/{c}-{i}']); r.setdefault('docs', []).append(u)
    if x and x['collectes'] and x['source']['n'] == 'Saint-Quentin-en-Yvelines':
        b = K.lire(x['source']['u'])
        if b and b.startswith(b'%PDF'): open('/tmp/d.pdf', 'wb').write(b); subprocess.run(['pdftoppm', '-r', '80', '-l', '2', '-png', '/tmp/d.pdf', f'controle/{c}-0'])
def extrait(u, motif, n=5):
    try: return [l for l in K.lignes_de(K.page(u)) if re.search(motif, l, re.I)][:n]
    except Exception as e: return [str(e)]
for c in L:
    s = (R[c]['source'] or {}).get('n')
    if s == 'SICTOM de Nogent-le-Rotrou':
        m = re.escape(tous[c]['nom'].split('-')[-1]) if c != '28236' else 'arcisses|brunelles|coudreceau|margon'
        R[c]['texte'] = {'ordures': extrait('https://www.sictom-nogentlerotrou.fr/les-collectes-ordures-menageres/', m, 8), 'jaune': extrait('https://www.sictom-nogentlerotrou.fr/les-collectes-selectives/', m, 8)}
    if s == "Communauté de communes Cœur d'Yvelines" and R[c]['lignes']:
        U = R[c]['source']['u']; h = K.page(U); v = next((v for v, n in re.findall(r'<option value="(\d+)"[^>]*>\s*([^<>]*?)\s*</option>', h[h.find('id="Informations_collectes"'):]) if K.code(n) == c), None)
        p = K.page(f'{U}?commune={v}'); i = p.find('tpl_Jours_ramassage'); R[c]['texte'] = re.sub(r'\s+', ' ', re.sub(r'<span class="checked">(\w)</span>', r'[\1]', p[i - 20:i + 6000])); R[c]['texte'] = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', R[c]['texte']))[:900]
# 2. Mairie, écoles, liens.
def ecoles(c):
    q = urllib.parse.quote(f'code_commune="{c}" and etat="OUVERT"'); return js(f'https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-annuaire-education/records?where={q}&limit=100&select=nom_etablissement,type_etablissement,telephone')['results']
def voir(c):
    f = json.load(open(f'v1/c/{c}.json')); r = R[c]; r.update(tel=f['tel'], email=f['email'], site=f['site'], horaires=[h['jour'] + ' ' + h['heures'] for h in f['horaires']], maire=(f['contenus'].get('maire') or {}).get('nom'))
    # Le site de la commune donne-t-il le même téléphone, le même mail ? Accueil, puis pages mairie, contact et mentions légales.
    if f['site']:
        try:
            st, h, u = va(f['site']); r['siteStatut'] = st; textes = [h]
            suite = [x for t, x in K.liens(h, u) if re.search(r'(?i)contact|mentions|mairie|horaire', t + ' ' + x) and urllib.parse.urlsplit(x).netloc == urllib.parse.urlsplit(u).netloc][:6]
            for x in suite:
                try: time.sleep(1); textes.append(va(x)[1])
                except Exception: pass
            T = ' '.join(textes); tels = set(re.findall(r'0[1-9](?:[ .\-/]?\d\d){4}', K.html.unescape(re.sub(r'\u00a0|&nbsp;', ' ', re.sub(r'\+33 ?(?:\(0\))? ?', '0', T)))))
            r['telSurSite'] = norme(f['tel']) in {norme(t.replace('-', '').replace('/', '')) for t in tels}; r['autresTels'] = sorted(tels)[:6] if not r['telSurSite'] else []
            r['mailSurSite'] = f['email'].lower() in T.lower() if f['email'] else None; r['maireSurSite'] = K.plat((r['maire'] or '').split(' ')[-1]) in K.plat(re.sub(r'<[^>]+>', ' ', T)) if r['maire'] else None
        except Exception as e: r['siteStatut'] = str(e)[:80]
    try:
        o = ecoles(c); app = f['contenus'].get('ecoles') or []
        r['ecolesOfficiel'] = sorted((x['type_etablissement'] or '', x['nom_etablissement'], x['telephone'] or '') for x in o); r['ecolesAppli'] = sorted((x['type'], x['nom'], x['tel']) for x in app)
    except Exception as e: r['ecolesOfficiel'] = str(e)[:80]
    ls = list(dict.fromkeys(l['url'] for x in f['contenus']['rubriques'].values() for l in x['liens'] + x['docs'])); r['liens'] = len(ls); r['casses'] = []
    for u in ls:
        for essai in range(2):
            try: time.sleep(0.6); va(u, 2000); break
            except Exception as e:
                if essai: r['casses'].append(u + ' ' + str(e)[:60])
                else: time.sleep(3)
with cf.ThreadPoolExecutor(8) as x:
    for c, f in {c: x.submit(voir, c) for c in L}.items():
        try: f.result()
        except Exception as e: R[c]['erreur'] = repr(e)
json.dump(R, open('controle/rapport.json', 'w'), ensure_ascii=False, indent=1); print('@ fini', len(os.listdir('controle')))
