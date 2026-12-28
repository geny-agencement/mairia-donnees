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
def apostrophe(m):
    w = m.group()
    if len(w) > 4 and re.match(r"[DLN][AEIOUYHÉÈÊÀÂÎÔŒ]", w.upper()) and mots[w.upper()[1:]] >= 5 and mots[w.upper()[1:]] > 2 * mots[w.upper()]: return w[0] + "'" + w[1:]
    if len(w) > 6 and w.upper().startswith('QU') and re.match(r"[AEIOUYH]", w.upper()[2:]) and mots[w.upper()[2:]] >= 20 and mots[w.upper()[2:]] > 5 * mots[w.upper()]: return w[:2] + "'" + w[2:]
    return w
PETITS = set('de du des la le les et sur sous en au aux à a d l pour par dans avec ou un une chez'.split())
NOMS = {plat(x['nom']): x['nom'] for x in COMMUNES.values()}
def titre(s):
    s = re.sub(r"[^\W\d_]+", apostrophe, ' '.join((s or '').replace('  ', ' ').split())).strip(' .-')
    s = re.sub(r"\s+(- )?SIGLE ?:.*$", '', s)
    if s == s.upper():
        def un(m):
            w = m.group()
            if m.start() and w.lower() in PETITS: return w.lower()
            if len(w) < 3 or (len(w) < 6 and not re.search('[AEIOUY]', w)): return w
            return w.capitalize()
        s = re.sub(r"[^\W\d_]+", un, s)
        s = re.sub(r"\b([DL])'", lambda m: (m.group(1) if not m.start() else m.group(1).lower()) + "'", s)
        s = re.sub(r"\b(?:[A-Za-z]\.){2,}[A-Za-z]?\b", lambda m: m.group().upper(), s)
    return s[:1].upper() + s[1:]
def objet(s):
    s = re.sub(r"[^\W\d_]+", apostrophe, ' '.join((s or '').split()))
    if s == s.upper(): s = s.lower()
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
    return code, ' ' + plat(re.sub(r'<[^>]+>', ' ', ' '.join(t))) + ' '
with cf.ThreadPoolExecutor(16) as x: TEXTES = dict(x.map(pages, COMMUNES))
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
