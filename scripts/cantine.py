"""Menus de cantine publiés par les mairies : la page, et les menus en cours ou à venir quand leur période est écrite. v1/cantine.json"""
import calendar, collections, datetime as dt, html, json, glob, os, re, sys, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from regles import Regles
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
plat = lambda s: re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9/]+', ' ', unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower())).strip()
MOIS = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre', 'octobre', 'novembre', 'decembre']
ABR = {'janv': 1, 'jan': 1, 'fev': 2, 'fevr': 2, 'avr': 4, 'juil': 7, 'sept': 9, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12, **{m: i + 1 for i, m in enumerate(MOIS)}}
M = '(' + '|'.join(sorted(ABR, key=len, reverse=True)) + ')'
MENU = re.compile(r'\bmenus?\b')
PAGE = re.compile(r'cantine|\bmenus? (de |des |du |d )?(la |l )?(scolaires?|restau|cantine)|restau\w* scolaire')
NON = re.compile(r'reglement|tarif|inscription|reservation|dossier|formulaire|delib|marche public|allergi|\bpai\b|affichemenu|facture|paiement|guide|charte|projet|allergen')

def periode(texte, url, auj):
    """Début et fin, seulement si le mois est écrit et l'année sûre : écrite, ou donnée par le dossier de dépôt du fichier."""
    t = plat(texte); an = re.findall(r'\b(20[23]\d)\b', t)
    if not an:
        d = re.search(r'/(20[23]\d)/(0[1-9]|1[0-2])/', url)
        if not d: return None
        depot = (int(d[1]), int(d[2]))
    def annee(m): # sans année écrite : le premier mois « m » à partir du dépôt, et pas plus de quatre mois après
        if an: return int(an[-1])
        y = depot[0] + (m < depot[1]); return y if (y - depot[0]) * 12 + m - depot[1] <= 4 else None
    x = re.search(rf'\bdu (?:lundi |mardi )?(\d\d?)(?:er)?(?: {M})?(?: 20\d\d)? ?au ?(?:vendredi |jeudi |mardi )?(\d\d?)(?:er)? {M}\b', t)
    try:
        if x:
            m2 = ABR[x[4]]; m1 = ABR[x[2]] if x[2] else m2; y2 = annee(m2)
            if not y2: return None
            a, b = dt.date(y2 - (m1 > m2), m1, int(x[1])), dt.date(y2, m2, int(x[3]))
        else:
            ms = [ABR[k] for k in re.findall(rf'\b{M}\b', t)]
            if not ms or len(ms) > 3: return None
            m1, m2 = ms[0], ms[-1]; y2 = annee(m2)
            if not y2: return None
            a, b = dt.date(y2 - (m1 > m2), m1, 1), dt.date(y2, m2, calendar.monthrange(y2, m2)[1])
    except ValueError: return None
    return (a, b) if 0 <= (b - a).days <= 130 and abs((a - auj).days) < 400 else None

NOMS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
def nommer(p, t):
    """Un nom clair, tiré de la période : les sites écrivent souvent « cliquez ici »."""
    a, b = p; j = lambda d: '1er' if d.day == 1 else str(d.day); m = lambda d: NOMS[d.month - 1]
    if a.day == 1 and (b + dt.timedelta(days=1)).day == 1:
        x = f'{m(b)} {b.year}' if (a.month, a.year) == (b.month, b.year) else f"{m(a)}{'' if a.year == b.year else f' {a.year}'} à {m(b)} {b.year}"
        n = ("Menus d'" if x[0] in 'ao' else 'Menus de ') + x
    else: n = f"Menus du {j(a)}{'' if a.month == b.month else ' ' + m(a)} au {j(b)} {m(b)} {b.year}"
    niveau = 'maternelle' if re.search(r'\bmat(ernelles?)?\b', t) else 'élémentaire' if re.search(r'\belem(entaires?)?\b', t) else 'crèche' if re.search(r'\bcreche', t) else ''
    return n + (f', {niveau}' if niveau else '')

robots = {}
def permis(u):
    p = urllib.parse.urlsplit(u); h = f'{p.scheme}://{p.netloc}'
    if h not in robots:
        try: robots[h] = Regles(urllib.request.urlopen(urllib.request.Request(h + '/robots.txt', headers=UA), timeout=20).read().decode('utf8', 'ignore'))
        except urllib.error.HTTPError as e: robots[h] = Regles('' if e.code in (404, 410) else 'User-agent: *\nDisallow: /')
        except Exception: robots[h] = Regles('User-agent: *\nDisallow: /')
    return robots[h].permis(u)
def lire(u):
    if not permis(u): return None
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30)
        return r.read(3_000_000).decode('utf8', 'ignore') if 'html' in r.headers.get('content-type', '') else None
    except Exception: return None
def encoder(u): return urllib.parse.quote(html.unescape(u).strip(), safe="%/:=&?~#+!$,;'@()*[]")

def liens(d):
    L = []
    def w(o):
        if isinstance(o, dict):
            u = o.get('url') or o.get('u')
            if u: L.append((o.get('nom') or o.get('n') or '', u))
            for v in o.values(): w(v)
        elif isinstance(o, list):
            for v in o: w(v)
    w(d); return L
propre = lambda n: re.sub(r'\b(keyboard_\w+|remove_red_eye|visibility)\b|\(nouvelle fenêtre\)', '', ' '.join(n.split())).strip()[:80]
DOC = re.compile(r'\.(pdf|jpe?g|png)(\?|$)|/download', re.I)
def une(x):
    code, d, auj = x; pages, menus = {}, {}
    def noter(n, u, contexte=''):
        if re.search(r'[?&](Expires|Signature|Key-Pair-Id|X-Amz)', u, re.I): return # lien qui expire : la page suffit
        fic = urllib.parse.unquote(u.split('?')[0].rsplit('/', 1)[-1]); t = plat(n + ' ' + fic)
        if NON.search(t) or not (MENU.search(t) or contexte): return
        p = periode(n, u, auj) or periode(re.sub(r'[-_.]', ' ', fic), u, auj)
        if p and p[1] >= auj: menus.setdefault((nommer(p, t), p), {'n': nommer(p, t), 'u': u, 'd': str(p[0]), 'f': str(p[1])})
    for n, u in liens(d.get('contenus', {})):
        t = plat(n)
        if DOC.search(u): noter(n, u, 'cantine' if re.search('menu|cantine', plat(urllib.parse.unquote(u))) else '')
        elif PAGE.search(t) and not NON.search(t): pages[u] = propre(n)
    # Une page de menus, ou à défaut de cantine ; et ses liens vers des menus, un cran plus loin au besoin.
    for u, n in sorted(pages.items(), key=lambda x: not MENU.search(plat(x[1])))[:3]:
        h = lire(encoder(u))
        if not h: continue
        h = re.sub(r'<(script|style|nav|header|footer)\b.*?</\1>', ' ', h, flags=re.S | re.I); ici = MENU.search(plat(n)) or MENU.search(plat(re.sub(r'<[^>]+>', ' ', h)))
        for a, corps in re.findall(r'<a\b([^>]*)>(.*?)</a>', h, re.S | re.I):
            m = re.search(r'href=["\']?([^"\'\s>]+)', a)
            if not m: continue
            v = encoder(urllib.parse.urljoin(u, html.unescape(m[1]))); titre = re.search(r'title="([^"]*)"', a)
            t = html.unescape(re.sub(r'<[^>]+>', ' ', corps)).strip() or (html.unescape(titre[1]) if titre else '')
            if v.startswith('http') and DOC.search(v): noter(t, v, 'page' if ici else '')
            elif v.startswith('http') and MENU.search(plat(t)) and re.search('cantine|scolaire|restau|menus$', plat(t)) and not NON.search(plat(t)) and urllib.parse.urlsplit(v).netloc == urllib.parse.urlsplit(u).netloc: pages.setdefault(v, propre(t))
    P = sorted(({'n': n, 'u': u} for u, n in pages.items()), key=lambda x: not MENU.search(plat(x['n'])))[:2]
    return code, P, sorted(menus.values(), key=lambda m: (m['d'], m['n']))[:6]

def main():
    auj = dt.date.today(); L = [(f[5:-5], json.load(open(f)), auj) for f in sorted(glob.glob('v1/c/*.json'))]
    with ThreadPoolExecutor(12) as p: R = list(p.map(une, L))
    C = {c: {**({'p': P} if P else {}), **({'m': m} if m else {})} for c, P, m in R if P or m}
    print('@ Cantines', len(C), 'communes ;', sum('m' in x for x in C.values()), 'avec menus en cours ou à venir')
    for c, x in C.items(): print('@M', c, x.get('m') or x.get('p'))
    avant = json.load(open('v1/cantine.json'))['communes'] if os.path.exists('v1/cantine.json') else {}
    if len(C) < .6 * len(avant): sys.exit('Trop peu de communes : ' + str(len(C)))
    json.dump({'date': str(auj), 'communes': C}, open('v1/cantine.json', 'w'), ensure_ascii=False, separators=(',', ':'))
if __name__ == '__main__': main()
