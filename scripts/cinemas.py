"""Cinémas : lieux d'OpenStreetMap (ODbL), corrigés par sources/cinemas.json ; films et séances lus sur le site du cinéma lui-même, quand il l'autorise.
Rien n'est repris d'AlloCiné ni de TicketingCiné (conditions d'utilisation) : pour les autres salles, seulement le lien vers leur programme.
v1/cinemas.json, par lieu : f films [t titre, u page, d semaines [début, fin], s séances [« AAAA-MM-JJThh:mm », version, lien]] ; l date de lecture."""
import datetime, html, json, math, os, re, sys, time, unicodedata, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from regles import Regles
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
COMMUNES = json.load(open('v1/index.json'))['communes']
BASE, SORTIE = 'sources/cinemas-osm.json', 'v1/cinemas.json'
JOUR = datetime.datetime.now(datetime.timezone.utc).astimezone(__import__('zoneinfo').ZoneInfo('Europe/Paris')).date()
AVANT = json.load(open(SORTIE)) if os.path.exists(SORTIE) else {'lieux': []}
M = 8 # km au-delà des communes couvertes

def ouvrir(u, data=None, t=60):
    r = urllib.request.urlopen(urllib.request.Request(u, data=data, headers=UA), timeout=t); return r.read().decode('utf8', 'ignore')
REGLES = {}
def lire(u):
    b = '/'.join(u.split('/')[:3])
    if b not in REGLES:
        try: REGLES[b] = Regles(ouvrir(b + '/robots.txt', t=30))
        except urllib.error.HTTPError as e: REGLES[b] = None if e.code in (404, 410) else Regles('User-agent: *\nDisallow: /')
    if REGLES[b] and not REGLES[b].permis(u): raise ValueError('robots.txt refuse ' + u)
    time.sleep(1); return ouvrir(u)
def plat(s): return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', (s or '').replace('œ', 'oe').replace('Œ', 'OE')).encode('ascii', 'ignore').decode().lower()).strip()
def net(h): return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', h)).replace('’', "'").split())
def corps(h): return re.sub(r'(?s)<(script|style|svg|head)\b.*?</\1>|<!--.*?-->', '', h)
def km(a, b): return 111.2 * math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1])

MOIS = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre', 'octobre', 'novembre', 'decembre']
SEM = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
def date(j, m, sem=None):
    """Jour et mois sans année : l'année la plus proche d'aujourd'hui ; None si le jour de semaine annoncé ne colle pas."""
    m = plat(m); n = next((i + 1 for i, x in enumerate(MOIS) if x.startswith(m) or m.startswith(x)), 0)
    if not n: return
    try: d = min((datetime.date(a, n, int(j)) for a in (JOUR.year - 1, JOUR.year, JOUR.year + 1)), key=lambda x: abs((x - JOUR).days))
    except ValueError: return
    return d if not sem or SEM[d.weekday()].startswith(plat(sem)[:3]) else None
def heure(h, m=''): h, m = int(h), int(m or 0); return f'{h:02d}:{m:02d}' if 8 <= h <= 23 and m < 60 else None
def version(s):
    p = plat(s); return 'VO' if re.search(r'\bvo(st)?(fr)?\b|vostf', p) else 'VF' if re.search(r'\bvf', p) else ''
class Films(dict):
    def film(self, t, u=''):
        t = ' '.join(t.split()).strip(' |-'); f = self.setdefault(plat(t), {'t': t, 's': set(), 'd': []})
        if u: f['u'] = u
        return f
    def seance(self, t, d, h, v='', lien='', u=''):
        if d and h: self.film(t, u)['s'].add((f'{d}T{h}', v, lien))
RE_SEM = r'[Dd]u (?:mercredi )?(\d{1,2})(?:er)? ?([a-zéûA-Z]*) au (?:mardi )?(\d{1,2})(?:er)? ([a-zéû]+)'
def semaine(m): fin = date(m[3], m[4]); d = date(m[1], m[2]) if m[2] else fin and next((x for x in (fin - datetime.timedelta(k) for k in range(1, 28)) if x.day == int(m[1])), None); return d and fin and [str(d), str(fin)]

def erakys(u, c):
    F = Films(); h = lire(u)
    for x in sorted(set(re.findall(r'https?://[^"\'?#\s]+/fiche-film-cinema/[^"\'?#\s]+\.html', h)))[:45]:
        try: p = lire(x)
        except Exception as e: print('  !', x, repr(e)[:80]); continue
        t = re.search(r'property="og:title" content="([^"]+)', p) or re.search(r'(?s)<title>(.*?)</title>', p); T = [net(y) for y in re.findall(r'(?s)<h1[^>]*>(.*?)</h1>', corps(p))]
        t = next((y for y in T if y), net(t[1]) if t else ''); i = p.find('id="lesSeancesDuFilm"'); s = p[i:] if i > 0 else ''
        deb = re.search(r'<option value="(\d{4}-\d\d-\d\d)"[^>]*selected', s)
        if not deb or not t: continue
        deb = datetime.date.fromisoformat(deb[1]); jours = re.findall(r'jour-mob">\s*(\d+)', s)[:7]
        if [int(j) for j in jours] != [(deb + datetime.timedelta(k)).day for k in range(7)]: print('  ! semaine illisible', x); continue
        v = k = lien = ''
        for m in re.finditer(r'(?s)b-seance">(.*?)</div>|rel="(\d)"|href="([^"]*showsession[^"]*)"|container-seance">\s*(\d{1,2})h(\d\d)', s):
            if m[1] is not None: v = version(net(m[1]))
            elif m[2]: k = int(m[2]); lien = ''
            elif m[3]: lien = html.unescape(m[3])
            elif k != '': F.seance(t, deb + datetime.timedelta(k), heure(m[4], m[5]), v, lien, x)
    return F
def maule(u, c):
    F = Films(); h = lire(u); w = re.search(RE_SEM, net(corps(h))); w = w and semaine(w)
    if not w: raise ValueError('semaine introuvable')
    deb = datetime.date.fromisoformat(w[0])
    for a, s in re.findall(r"href='([^']+)' title='([^']+)'", h):
        if not re.search(r'\d{1,2}h\d\d', s): continue
        x = urllib.parse.urljoin(u, a); t = re.search(r'property="og:title" content="([^"]+)', lire(x)); d = None; L = []
        for m in re.finditer(r'\b(Mer|Jeu|Ven|Sam|Dim|Lun|Mar)\b|(\d{1,2})h(\d\d)|(vost|vo\b|vf\b)', s, re.I):
            if m[1]: d = next(y for y in (deb + datetime.timedelta(k) for k in range(7)) if SEM[y.weekday()][:3] == m[1].lower())
            elif m[2]: L.append([d, heure(m[2], m[3]), ''])
            elif L: L[-1][2] = version(m[4]) or 'VO'
        for d, hh, v in L: t and F.seance(net(t[1]), d, hh, v, '', x)
    return F
def celle(u, c):
    F = Films()
    for b in lire(u).split('class="cinemaFiche"')[1:]:
        q, t, v = (re.search(r, b, re.S) for r in (r'<p class="version">(.*?)</p>', r'<h2>(.*?)</h2>', r'<h3>(.*?)</h3>'))
        for s, j, mo, hh, mm in re.findall(r'(\w+) (\d{1,2})(?:er)? ([a-zéû]+) à (\d{1,2})h(\d\d)?', net(q[1]) if q else ''): F.seance(net(t[1]), date(j, mo, s), heure(hh, mm), version(v[1]) if v else '')
    return F
def utopia(u, c):
    F = Films()
    for b in re.split(r'class="item_liste_horaire', lire(u))[1:]:
        j, hh, l, t, a = (re.search(r, b, re.S) for r in (r'jour_seance">\s*(\w+) (\d{1,2})(?:er)? (\w+)', r'heure_seance">\s*(\d{1,2})[:h](\d\d)', r'nom_salle">(.*?)<', r'<b>(.*?)</b>', r'href="([^"]+)'))
        if j and hh and t and l and c['s'] in plat(l[1]): F.seance(net(t[1]), date(j[2], j[3], j[1]), heure(hh[1], hh[2]), version(b.split('</b>')[1][:80]), '', urllib.parse.urljoin(u, html.unescape(a[1])))
    return F
def cineparadis(u, c):
    F = Films()
    for t, a in re.findall(r'<h3>([^<]+)</h3>\s*<a href="(/\?hash=showmovie&(?:amp;)?id=\w+)"', lire(u))[:30]: F.film(net(t), urllib.parse.urljoin(u, html.unescape(a)))
    return F
def parsemaines(blocs, F):
    w = None
    for x in blocs:
        m = re.search(RE_SEM, x)
        if m: w = semaine(m)
        elif w and 1 < len(x) < 90: F.film(x)['d'].append(w)
    return F
def stcyr(u, c): return parsemaines([net(x) for x in re.findall(r'(?s)<h3[^>]*>(?:.*?)</h3>|<p class="vignettes__title.*?</p>', corps(lire(u)))], Films())
def pandora(u, c):
    h = net(re.sub(r'<(?:br|/p|/h\d|/div|/li)\b[^>]*>', ' § ', corps(lire(u)))); i = h.find('programme du'); F = parsemaines([x for x in (y.strip(' \u200b') for y in h[i:].split('§')) if x and not re.match(r'(cliquez|top of|bottom|<<|>>|plus de)', x, re.I)], Films()); return F
def vesinet(u, c):
    F = Films(); h = corps(lire(u))
    for a, b in re.findall(r'(?s)<a[^>]*href="(https://theatreduvesinet\.fr/(?:films?|evenements|cinema)/[^"]+)"[^>]*>(.*?)(?=<a[^>]*href="https://theatreduvesinet\.fr/(?:films?|evenements|cinema)/|\Z)', h):
        t = net(b)[:80]; print('  ?', a, net(b)[:200])
    return F

# 1. Les lieux.
bb = f'{min(c[4] for c in COMMUNES) - M / 111:.3f},{min(c[3] for c in COMMUNES) - M / 73:.3f},{max(c[4] for c in COMMUNES) + M / 111:.3f},{max(c[3] for c in COMMUNES) + M / 73:.3f}'
O = None
for k in range(2):
    for s in ('https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'):
        try: O = O or json.loads(ouvrir(s, urllib.parse.urlencode({'data': f'[out:json][timeout:80][bbox:{bb}];nwr[amenity=cinema];out tags center;'}).encode(), 100)).get('elements')
        except Exception as e: print('!', s, repr(e)[:80])
    if O: break
    time.sleep(20)
if O and len(O) > 60: json.dump(sorted(O, key=lambda x: (x['type'], x['id'])), open(BASE, 'w'), ensure_ascii=False, separators=(',', ':'))
else: O = json.load(open(BASE)); print('@ OpenStreetMap injoignable : copie précédente')
def endroit(p):
    try: q = json.loads(ouvrir(f'https://data.geopf.fr/geocodage/reverse?lon={p[0]}&lat={p[1]}&index=address&limit=1', t=30))['features'][0]['properties']; time.sleep(.1); return q['city'], q.get('postcode', ''), q.get('name', '') if q.get('distance', 99) < 40 else ''
    except Exception: return '', '', ''
PLUS = json.load(open('sources/cinemas.json'))['cinemas']; ANCIEN = {x['i']: x for x in AVANT['lieux']}; L = []
for x in O:
    t = x['tags']; q = x if 'lat' in x else x.get('center'); i = x['type'][0] + str(x['id']); c = PLUS.get(i, {})
    if not q or c.get('x') or not t.get('name') and not c.get('n') or any(k.startswith(('disused', 'abandoned')) for k in t) or t.get('access') in ('private', 'no'): continue
    p = [round(q['lon'], 5), round(q['lat'], 5)]
    if min(km(p, (y[3], y[4])) for y in COMMUNES) > M: continue
    v, cp, rue = endroit(p)
    if cp.startswith('75') or (cp and cp[:2] not in ('78', '28') and min(km(p, (y[3], y[4])) for y in COMMUNES) > 6): continue
    u = c.get('u') or (t.get('website') or t.get('contact:website') or '').split(';')[0].strip(); u = u if u.startswith('http') else 'https://' + u if '.' in u else ''
    n = c.get('n') or ' '.join(html.unescape(t['name']).split())
    L.append({'i': i, 'n': n, 'p': p, 'v': c.get('v') or v or t.get('addr:city', ''), **{k: y for k, y in {'a': c.get('a') or ' '.join(y for y in (t.get('addr:housenumber'), t.get('addr:street')) if y) or rue, 't': c.get('t') or (t.get('phone') or t.get('contact:phone') or '').split(';')[0].strip(), 'u': u}.items() if y}})
print('@ Lieux', len(L))

# 2. Les films. Un site en panne garde sa lecture précédente, dix jours au plus.
bilan = []
for x in L:
    c = PLUS.get(x['i'], {})
    if 'l' not in c: continue
    try: F = globals()[c['l']](x['u'], c); assert F, 'aucun film'
    except Exception as e:
        a = ANCIEN.get(x['i'], {}); bilan.append(f"! {x['n']} ({x['v']}) : {repr(e)[:120]}")
        if a.get('l', '') >= str(JOUR - datetime.timedelta(10)): x['f'], x['l'] = a['f'], a['l']
        continue
    x['l'] = str(JOUR); x['f'] = [{'t': f['t'], **({'u': f['u']} if f.get('u') else {}), **({'d': f['d']} if f['d'] else {}), **({'s': [[y for y in s] if s[2] else list(s[:2]) if s[1] else [s[0]] for s in sorted(f['s'])]} if f['s'] else {})} for f in F.values()]
# Titres tout en capitales : on reprend l'écriture d'un autre cinéma quand elle existe.
BONS = {plat(f['t']): f['t'] for x in L for f in x.get('f', []) if f['t'].upper() != f['t']}
def titre(t):
    if t.upper() != t: return t
    if plat(t) in BONS: return BONS[plat(t)]
    return t[:1] + t[1:].lower()
fin = str(JOUR + datetime.timedelta(60))
for x in L:
    if 'f' not in x: continue
    for f in x['f']:
        f['t'] = titre(f['t'])
        if 's' in f: f['s'] = [s for s in f['s'] if str(JOUR) <= s[0][:10] <= fin]
        if 'd' in f: f['d'] = [d for d in f['d'] if d[1] >= str(JOUR)]
    x['f'] = [f for f in x['f'] if not ('s' in f and not f['s'] or 'd' in f and not f['d'])]
    bilan.append(f"{x['n']} ({x['v']}) : {len(x['f'])} films, {sum(len(f.get('s', [])) for f in x['f'])} séances")
    if not x['f']: del x['f']
print('\n'.join('@ ' + b for b in bilan))
if len(L) < max(30, .7 * len(AVANT['lieux'])): sys.exit(f'Trop peu de lieux : {len(L)}')
json.dump({'date': str(JOUR), 'lieux': sorted(L, key=lambda x: x['i'])}, open(SORTIE, 'w'), ensure_ascii=False, separators=(',', ':'))
