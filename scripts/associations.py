"""Associations déclarées, d'après le répertoire national des associations (RNA, ministère de l'Intérieur, Licence Ouverte),
et mention de celles que la mairie cite sur son site.

Vie privée : le siège est souvent le domicile d'un membre du bureau. On garde la commune, jamais l'adresse.
"""
import concurrent.futures as cf, glob, html, json, os, re, time, unicodedata, urllib.request, urllib.robotparser, collections, urllib.parse
import duckdb

AGENT = 'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees ; annuaire de liens vers les sites de mairie)'
DEPARTEMENTS = json.load(open('zone.json'))['departements']
COMMUNES = {c['code']: c for c in json.load(open('sources/communes.json'))['communes']}
PARQUET = 'https://www.data.gouv.fr/api/1/datasets/r/cc7b8f0c-45ea-4444-8b55-55d30bc34ac5'


def lire(url, ms=25, methode=None):
    q = urllib.request.Request(url, headers={'user-agent': AGENT}, method=methode)
    return urllib.request.urlopen(q, timeout=ms)


def plat(s):
    s = unicodedata.normalize('NFD', html.unescape(s or '')).encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s).split())


c = duckdb.connect(); c.execute('install httpfs; load httpfs')
url = lire(PARQUET, 60, 'HEAD').geturl()
colonnes = [x[0] for x in c.execute(f"describe select * from read_parquet('{url}')").fetchall()]
print('@ Colonnes', ' '.join(colonnes))
lignes = c.execute(f"""select id, titre, titre_court, objet, objet_social1, date_creat::varchar, date_decla::varchar, siteweb, adrs_codeinsee
  from read_parquet('{url}') where substr(adrs_codeinsee, 1, 2) in ({','.join(f"'{d}'" for d in DEPARTEMENTS)}) and position = 'A' order by id""").fetchall()
EDITION = lire(PARQUET, 60, 'HEAD').headers.get('last-modified', '')
DIX_ANS = time.strftime('%Y-%m-%d', time.localtime(time.time() - 3653 * 86400))
# Premier code de la nomenclature des objets sociaux. Les partis et comités électoraux (001) ne sont pas repris.
FAMILLES = {'006': 'Culture', '007': 'Loisirs', '009': 'Loisirs', '010': 'Patrimoine', '011': 'Sport', '013': 'Chasse et pêche', '014': 'Amicales', '015': 'École et formation', '017': 'Santé et solidarité', '018': 'Santé et solidarité', '019': 'Santé et solidarité', '020': 'Santé et solidarité', '021': 'Famille et aînés', '024': 'Nature et environnement', '034': 'Patrimoine', '038': 'Anciens combattants', '036': 'Secours', '032': 'Habitants et quartiers', '004': 'Entraide', '030': 'Entraide'}

# Le répertoire a perdu ses apostrophes (« LECOLE », « DINITIATIVE »). On les remet quand la fin du mot est bien plus courante que le mot entier.
mots = collections.Counter(m for x in lignes for m in re.findall(r"[^\W\d_]+", ((x[1] or '') + ' ' + (x[3] or '')).upper()))
GARDES = {'LOUVRE', 'DAMES', 'LAMES', 'LUNES', 'LAIDE', 'LEVER', 'LAVER', 'DEPART', 'LORIENT', 'DACTYLO', 'LUTTE', 'DOUTE', 'LOUER', 'DIRES', 'LIVRES', 'DANSER', 'LANCER', 'DOTER', 'DOTES', 'LOTIS'}
COURTS = {'LEAU', 'DEAU', 'LART', 'DART', 'LAGE', 'DAGE', 'LAMI', 'DUNE', 'DETE', 'LETE', 'LAIR', 'LAME', 'DOR', 'LOR'}
LIEUX = {m for x in COMMUNES.values() for m in plat(x['nom']).upper().split() if len(m) > 3}
def apostrophe(m):
    w = m.group(); W = plat(w).upper(); r = W[1:]
    if W not in GARDES and re.match(r"[DL][AEIOUYH]", W) and (W in COURTS or len(W) > 4 and ((mots[r] >= 15 and mots[r] > 0.15 * mots[W]) or (r in LIEUX and mots[r] > 2 and W not in LIEUX))): return w[0] + "'" + w[1:]
    if len(W) > 6 and W.startswith('QU') and re.match(r"[AEIOUYH]", W[2:]) and mots[W[2:]] >= 25 and mots[W[2:]] > 5 * mots[W]: return w[:2] + "'" + w[2:]
    if len(W) > 5 and W.endswith('SR') and mots[W[:-1]] >= 20: return w[:-1] # retour à la ligne devenu « r »
    return w
PETITS = set('de du des la le les et sur sous en au aux à a d l pour par dans avec ou un une chez'.split())
NOMS = {plat(x['nom']): x['nom'] for x in COMMUNES.values()}
def titre(s):
    s = re.sub(r"[^\W\d_]+", apostrophe, ' '.join((s or '').replace('  ', ' ').split())).strip(' .-')
    s = re.sub(r"\s+(- )?SIGLE ?:.*$", '', s)
    if s == s.upper():
        def un(m):
            w = m.group()
            if w.lower() in PETITS or w.lower() in ('on', 'ne', 'se', 'si', 'il'): return w.lower() if m.start() else w.capitalize()
            if len(w) < 3 or (len(w) < 6 and not re.search('[AEIOUY]', w)): return w
            return w.capitalize()
        s = re.sub(r"[^\W\d_]+", un, s)
        s = re.sub(r"\b([DL])'", lambda m: (m.group(1) if not m.start() else m.group(1).lower()) + "'", s)
        s = re.sub(r"\b(?:[A-Za-z]\.){2,}[A-Za-z]?\b", lambda m: m.group().upper(), s)
    return accents(s[:1].upper() + s[1:])
def objet(s):
    s = ' '.join(re.sub(r'(?<![\w\'])r(?![\w\'.])(?: ?-t?)?', ' ', s or '').split())
    s = accents(re.sub(r"[^\W\d_]+", apostrophe, s))
    if s == s.upper(): s = s.lower()
    s = re.sub(r'\b(a|A) (l\'|la |le |des |un |une |leur|partir|travers|but |caract)', lambda m: ('à ' if m.group(1) == 'a' else 'À ') + m.group(2), s)
    if len(s) > 220: s = s[:217].rsplit(' ', 1)[0].rstrip(' ,;') + '…'
    return s[:1].upper() + s[1:]

# Pages « associations » relevées sur les sites des mairies (robots.txt déjà respecté par scripts/rubriques.mjs).
def pages(code):
    try: r = json.load(open(f'v1/c/{code}.json'))['contenus'].get('rubriques', {}).get('associations')
    except FileNotFoundError: return code, ''
    t = []
    for l in (r or {}).get('liens', [])[:4]:
        try:
            with lire(l['url']) as p:
                if 'html' in p.headers.get('content-type', ''): t.append(re.sub(r'(?s)<(script|style|nav|footer).*?</\1>', ' ', p.read(3000000).decode('utf8', 'ignore')))
            time.sleep(0.7)
        except Exception: pass
    return code, html.unescape(re.sub(r'<[^>]+>', ' ', ' '.join(t)))
with cf.ThreadPoolExecutor(16) as x: BRUTS = dict(x.map(pages, COMMUNES))
TEXTES = {k: ' ' + plat(t) + ' ' for k, t in BRUTS.items()}
# Accents perdus eux aussi : on reprend l'écriture qui domine dans les textes accentués que nous avons.
corpus = ' '.join(BRUTS.values()) + ' '.join(x['nom'] for x in COMMUNES.values()) * 3
for f in glob.glob('v1/evenements/*.json'): corpus += ' '.join(e['t'] for e in json.load(open(f))['evenements'])
for f in glob.glob('v1/actus/*.json'): corpus += ' '.join(a['t'] for a in json.load(open(f))['actus'])
corpus += ' association activités pratique développer développement équitation pêche école élèves société fédération française vétérinaires théâtre créer création défense défendre intérêts réunir membres santé écoute résidents bénévoles économique matérielle humanitaire numérique échanges événements éducation étude à' * 5
formes = collections.defaultdict(collections.Counter)
for m in re.findall(r"[^\W\d_]{4,}", unicodedata.normalize('NFC', corpus)): formes[plat(m)][m.lower()] += 1
ACCENTS = {k: v.most_common(1)[0][0] for k, v in formes.items() if v.most_common(1)[0][0] != k and v.most_common(1)[0][1] >= 0.7 * sum(v.values()) and len(v.most_common(1)[0][0]) == len(k)}
for x in COMMUNES.values():
    for m in re.findall(r"[^\W\d_]{4,}", x['nom']):
        if plat(m) != m.lower(): ACCENTS.setdefault(plat(m), m.lower())
ACCENTS.pop('mere', None)
print('@ Mots accentués connus', len(ACCENTS))
def accents(s):
    def un(m):
        w = m.group(); a = ACCENTS.get(w.lower())
        if not a: return w
        return a.upper() if w.isupper() else a.capitalize() if w[0].isupper() else a
    return re.sub(r"[^\W\d_]{4,}", un, s)

print('@ Communes avec une page lue', sum(1 for t in TEXTES.values() if len(t) > 50))
VIDES = set('association associations asso club comite amicale les des de du la le l d et pour en a au aux sur un une section'.split())
def citee(code, nom, court):
    t = TEXTES.get(code, '')
    if len(t) < 50: return False
    lieu = set(plat(COMMUNES[code]['nom']).split())
    for n in (nom, court):
        p = plat(n)
        if '...' in (n or '') or not p: continue
        for v in {p, re.sub(r'^(association|asso|l|la|le|les) ', '', p)}:
            utiles = [m for m in v.split() if m not in VIDES and m not in lieu]
            if utiles and (len(''.join(utiles)) > 5 or (len(v.split()) > 1 and len(utiles[0]) > 2)) and f' {v} ' in t: return True
        # Tous les mots distinctifs, proches les uns des autres.
        u = [m for m in p.split() if m not in VIDES and m not in lieu and len(m) > 3]
        if len(u) > 1 and re.search(r'\b' + r'\b.{0,40}\b'.join(map(re.escape, u)) + r'\b', t): return True
    return False

parCommune, total, vues = collections.defaultdict(list), collections.Counter(), set()
MAIN = json.load(open('sources/ajouts.json')).get('associations', [])
A_LA_MAIN = {(x['c'], plat(x['n'])) for x in MAIN} | {('78557', x) for x in ('apc agis pour ta commune', 'culture et loisirs a saint hilarion', 'mali medicaments', 'la boule hilarionnaise')}
for i, nom, court, obj, code1, creat, decla, web, insee in lignes:
    if insee not in COMMUNES or (code1 or '')[:3] == '001' or not nom or (insee, plat(nom)) in A_LA_MAIN: continue
    n = titre(nom); m = citee(insee, n, titre(court)) or citee(insee, nom, court); recente = (decla or creat or '') >= DIX_ANS
    if not m and not recente: total['en sommeil'] += 1; continue
    if (insee, plat(n)) in vues: continue
    vues.add((insee, plat(n))); total['citées' if m else 'récentes'] += 1
    web = (web or '').strip().lower(); web = '' if not re.match(r'(https?://)?[\w.-]+\.[a-z]{2,}(/\S*)?$', web) or '@' in web else web if web.startswith('http') else 'http://' + web
    parCommune[insee].append({k: v for k, v in {'i': i, 'n': n, 'k': FAMILLES.get((code1 or '')[:3], 'Autres'), 'o': objet(obj), 'u': web, 'd': (creat or '')[:4], 'm': 1 if m else 0}.items() if v})
for x in MAIN: parCommune[x['c']].append({k: v for k, v in x.items() if k != 'c'})
print('@ Retenues', sum(map(len, parCommune.values())), dict(total), 'communes', len(parCommune), 'avec site', sum(1 for l in parCommune.values() for x in l if x.get('u')))
assert sum(map(len, parCommune.values())) > 8000 and len(parCommune) > 450, "trop peu d'associations"
os.makedirs('v1/associations', exist_ok=True)
for f in glob.glob('v1/associations/*'): os.remove(f)
for code, l in parCommune.items():
    l.sort(key=lambda x: (-x.get('m', 0), plat(x['n'])))
    json.dump({'date': time.strftime('%Y-%m-%d'), 'associations': l}, open(f'v1/associations/{code}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for code in ('78557', '28140', '78517'):
    for x in parCommune[code][:40]: print('@A', COMMUNES[code]['nom'], json.dumps(x, ensure_ascii=False)[:330])
