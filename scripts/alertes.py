"""Alertes officielles en cours, pour l'appli : météo (Météo-France, par MeteoAlarm), crues (Vigicrues), sécheresse (VigiEau).
Un seul petit fichier, v1/alertes.json, le même pour tous les téléphones : aucun ne dit quelle commune il suit.
v : 1 information, 2 jaune, 3 important (orange, restrictions d'eau), 4 rouge. Les niveaux officiels ne sont jamais modifiés."""
import datetime as dt, json, os, re, sys, time, unicodedata, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
SORTIE, ETAT = 'v1/alertes.json', 'etat/alertes.json'
NOMS = {'27': 'Eure', '28': 'Eure-et-Loir', '29': 'Finistère', '77': 'Seine-et-Marne', '78': 'Yvelines'}
DEPS = {d: NOMS[d] for d in json.load(open('zone.json'))['departements']}
UTC = dt.timezone.utc
COULEURS = {2: 'jaune', 3: 'orange', 4: 'rouge'}
METEO = {1: 'vent violent', 2: 'neige et verglas', 3: 'orages', 4: 'brouillard', 5: 'canicule', 6: 'grand froid', 7: 'vagues-submersion', 8: 'feux de forêt', 9: 'avalanches', 10: 'pluie et inondation', 12: 'inondation', 13: 'pluie et inondation'}
EAU = {'vigilance': (1, 'Vigilance sécheresse', "Pas d'interdiction : il est demandé à chacun d'économiser l'eau."),
       'alerte': (3, "Sécheresse : usages de l'eau limités", 'Niveau « alerte ». Arrosage, piscine, lavage : vérifiez ce qui est encore permis chez vous.'),
       'alerte_renforcee': (3, "Sécheresse : usages de l'eau fortement limités", 'Niveau « alerte renforcée ». Arrosage, piscine, lavage : vérifiez ce qui est encore permis chez vous.'),
       'crise': (4, "Sécheresse : crise, usages non essentiels interdits", "Niveau « crise ». Seuls restent permis les usages prioritaires, comme la santé, la sécurité et l'eau potable.")}
RANG = ['vigilance', 'alerte', 'alerte_renforcee', 'crise']
plat = lambda s: re.sub(r'[^a-z]+', '-', unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower())
date = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(UTC)
iso = lambda d: d.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')

def lire(u, essais=3):
    for n in range(essais):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or n == essais - 1: raise
        except Exception:
            if n == essais - 1: raise
        time.sleep(4 * (n + 1))

# --- Météo ------------------------------------------------------------------------------------------------------------
def meteo(flux, now):
    """Avis en cours ou à venir. Un avis cité par un avis plus récent est remplacé ; un avis vert est une levée."""
    W = [w['alert'] for w in flux['warnings']]
    remplaces = {r.split(',')[1] for a in W for r in a.get('references', '').split() if r.count(',') >= 2}
    noms, L = {plat(n): d for d, n in DEPS.items()}, {}
    for a in W:
        if a['identifier'] in remplaces or a.get('status') != 'Actual' or a.get('msgType') == 'Cancel': continue
        for i in a.get('info', []):
            if not i.get('language', '').startswith('fr') or 'AllClear' in i.get('responseType', []): continue
            p = {x['valueName']: x['value'] for x in i.get('parameter', [])}
            v, t = int(p.get('awareness_level', '1').split(';')[0]), int(p.get('awareness_type', '0').split(';')[0])
            if v < 2 or date(i['expires']) <= now: continue
            for z in i.get('area', []):
                d = noms.get(plat(z.get('areaDesc', '')))
                if d: L.setdefault((d, t, v), []).append((date(i['onset']), date(i['expires']), date(a['sent'])))
    res = []
    for (d, t, v), P in sorted(L.items()):
        nom = METEO.get(t, 'phénomène dangereux')
        res.append({'i': f'm{d}-{t}-{v}', 't': 'meteo', 'v': v, 'k': f'Vigilance {COULEURS[v]}', 'n': f'Vigilance {COULEURS[v]} : {nom}',
                    'o': f"{DEPS[d]}. " + {2: 'Soyez attentif si vous pratiquez une activité sensible à la météo.', 3: 'Soyez très vigilant : des phénomènes dangereux sont prévus. Suivez les conseils officiels.', 4: 'Danger exceptionnel. Restez informé et respectez les consignes des autorités.'}[v],
                    'd': iso(min(p[0] for p in P)), 'f': iso(max(p[1] for p in P)), 'e': iso(max(p[2] for p in P)), 'dep': [d], 'u': 'https://vigilance.meteofrance.fr/fr/' + plat(DEPS[d])})
    return res

# Bulletins de Météo-France, publiés en données ouvertes (Licence Ouverte 2.0) à chaque mise à jour de la vigilance.
ARCHIVE = 'https://files.data.gouv.fr/meteofrance/data/vigilance/metropole/'
SUIVI = {1: '1', 2: '5', 3: '3', 5: '6', 6: '7', 7: '9', 9: '8', 10: '2', 12: '2', 13: '2'} # phénomène MeteoAlarm -> phénomène du bulletin
def dernier_bulletin(now):
    for j in (now, now - dt.timedelta(days=1)):
        u = f'{ARCHIVE}{j:%Y/%m/%d}/'
        try: L = re.findall(r'/(\d{6})/"', urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 404: continue
            raise
        for h in sorted(set(L), reverse=True)[:3]:
            try: return lire(f'{u}{h}/CDP_TEXTES_VIGILANCE.json')['product']
            except urllib.error.HTTPError: continue
def bulletins(alertes, T, now):
    """Ajoute à chaque vigilance le texte du bulletin de son département : b = {le, s : situation, p : prévision, o : observations}."""
    if not T or not now - dt.timedelta(hours=26) < date(T['update_time']) <= now + dt.timedelta(minutes=10): return
    D = {b['domain_id']: b['bloc_items'] for b in T['text_bloc_items'] if b['bloc_id'] == 'BULLETIN_DEPARTEMENTAL'}
    propre = lambda l: [x for x in (' '.join(y.split()) for y in l) if x]
    for a in alertes:
        if a['t'] != 'meteo': continue
        b = {}
        for i in D.get(a['dep'][0], []):
            for t in i['text_items']:
                if i['id'] == 'DEP_SUIVI' and t['hazard_code'] != SUIVI.get(int(a['i'].split('-')[1])): continue
                for y in t['term_items']:
                    if date(y['end_time']) <= now: continue
                    for x in y['subdivision_text']:
                        k = {'situation generale': 's', 'evolution prevue': 'p', 'observations notables': 'o'}.get(plat(x['bold_text']).strip('-').replace('-', ' '))
                        if k: b[k] = [z for z in b.get(k, []) + propre(x['text'])]
        # Sans le suivi du phénomène, la situation générale peut parler d'autre chose : on ne montre rien.
        if b.get('p'): a['b'] = {'le': iso(date(T['update_time'])), **{k: list(dict.fromkeys(v)) for k, v in b.items() if v}}

# --- Crues ------------------------------------------------------------------------------------------------------------
def dedans(p, anneaux):
    x, y = p; c = False
    for A in anneaux:
        for (x1, y1), (x2, y2) in zip(A, A[1:]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def lignes(g): return [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
def traverse(troncons, contours):
    """Communes traversées ou longées par chaque cours d'eau surveillé."""
    C = []
    for f in contours:
        g = f['geometry']; A = [[(q[0], q[1]) for q in a] for poly in ([g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']) for a in poly]
        X, Y = [q[0] for a in A for q in a], [q[1] for a in A for q in a]; C.append((f['properties']['code'], A, min(X), min(Y), max(X), max(Y)))
    res = {}
    for f in troncons:
        P = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for l in lignes(f['geometry']) for a, b in zip(l, l[1:]) for n in [max(1, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) / .002))] for k in range(n + 1)]
        # Un cours d'eau sert souvent de limite : on regarde aussi à 250 m autour.
        s = sorted(c for c, A, x0, y0, x1, y1 in C if any(dedans((x + dx, y + dy), A) for x, y in P if x0 - .004 < x < x1 + .004 and y0 - .003 < y < y1 + .003 for dx, dy in ((0, 0), (.0034, 0), (-.0034, 0), (0, .0023), (0, -.0023))))
        if s: res[f['properties']['CdEntCru']] = s
    return res
def crues(info, carte):
    res = []
    for f in info['features']:
        p = f['properties']; v = int(p['NivInfViCr']); c = carte.get(p['CdEntCru'])
        if v < 2 or not c: continue
        res.append({'i': f"c{p['CdEntCru']}-{v}", 't': 'crues', 'v': v, 'k': f'Vigilance {COULEURS[v]}', 'n': f"Crue, vigilance {COULEURS[v]} : {p['LbEntCru']}",
                    'o': {2: "Montée des eaux possible. Soyez vigilant près de l'eau.", 3: "Débordements importants possibles. Éloignez-vous de l'eau et suivez les consignes.", 4: 'Crue majeure. Mettez-vous à l\'abri et respectez les consignes des autorités.'}[v],
                    'e': iso(date(info['DtHrInfoVigiCru'])), 'com': c, 'u': 'https://www.vigicrues.gouv.fr/'})
    return res

# --- Eau --------------------------------------------------------------------------------------------------------------
def niveau_eau(zones):
    """Le niveau le plus sévère qui touche les particuliers, et son arrêté."""
    Z = [z for z in zones if z.get('niveauGravite') in RANG and any(u.get('concerneParticulier') for u in z.get('usages', []))]
    if not Z: return None
    z = max(Z, key=lambda z: RANG.index(z['niveauGravite'])); a = z.get('arrete') or {}
    return [z['niveauGravite'], (a.get('dateFinValidite') or '')[:10], a.get('cheminFichier') or '']
def eau_commune(c):
    try: return c[0], niveau_eau(lire(f'https://api.vigieau.gouv.fr/api/zones?commune={c[0]}')), True
    except urllib.error.HTTPError as e:
        if e.code == 409: # plusieurs zones dans la commune : on prend celle de son centre
            try: return c[0], niveau_eau(lire(f'https://api.vigieau.gouv.fr/api/zones?lon={c[3]}&lat={c[4]}&commune={c[0]}')), True
            except Exception: pass
    except Exception: pass
    return c[0], None, False
def eau(E):
    G = {}
    for c, x in E.items():
        if x: G.setdefault((x[0], c[:2]), []).append((c, x))
    res = []
    for (niv, d), l in sorted(G.items()):
        v, n, o = EAU[niv]
        res.append({'i': f'e{d}-{niv}', 't': 'eau', 'v': v, 'k': n.split(' : ')[0], 'n': n, 'o': o, 'com': sorted(c for c, _ in l), 'u': 'https://vigieau.gouv.fr/', **({'a': l[0][1][2]} if l[0][1][2].startswith('https://') else {})})
    return res

def main():
    now = dt.datetime.now(UTC)
    ouvrir = lambda f, x: json.load(open(f)) if os.path.exists(f) else x
    avant, etat = ouvrir(SORTIE, {'le': '', 'sources': {}, 'alertes': []}), ouvrir(ETAT, {})
    sources, res, pannes = dict(avant['sources']), [], []
    garder = lambda t: [a for a in avant['alertes'] if a['t'] == t and (not a.get('f') or date(a['f']) > now)]
    try: res += meteo(lire('https://feeds.meteoalarm.org/api/v1/warnings/feeds-france'), now); sources['meteo'] = iso(now)
    except Exception as e: pannes.append(('meteo', repr(e)[:150])); res += garder('meteo')
    if any(a['t'] == 'meteo' and a['v'] >= 3 for a in res):
        try: bulletins(res, dernier_bulletin(now), now)
        except Exception as e: pannes.append(('bulletins', repr(e)[:150]))
    try:
        I = lire('https://www.vigicrues.gouv.fr/services/InfoVigiCru.geojson')
        if (now - date(I['DtHrInfoVigiCru'])).total_seconds() > 36 * 3600: raise ValueError('bulletin ancien : ' + I['DtHrInfoVigiCru'])
        if etat.get('carte_le', '') < iso(now - dt.timedelta(days=30)) or etat.get('carte_deps') != sorted(DEPS):
            F = [f for d in DEPS for f in lire(f'https://geo.api.gouv.fr/departements/{d}/communes?format=geojson&geometry=contour&fields=code')['features']]
            etat['carte'] = traverse(I['features'], F); etat['carte_le'] = iso(now); etat['carte_deps'] = sorted(DEPS); print('@ Cours d\'eau surveillés', {f['properties']['LbEntCru']: len(etat['carte'][f['properties']['CdEntCru']]) for f in I['features'] if f['properties']['CdEntCru'] in etat['carte']})
        res += crues(I, etat['carte']); sources['crues'] = iso(now)
    except Exception as e: pannes.append(('crues', repr(e)[:150])); res += garder('crues')
    if sources.get('eau', '') < iso(now - dt.timedelta(hours=20)):
        L = json.load(open('v1/index.json'))['communes']; E = dict(etat.get('eau', {}))
        with ThreadPoolExecutor(4) as p: R = list(p.map(eau_commune, L))
        ok = [r for r in R if r[2]]
        if len(ok) < .9 * len(L): pannes.append(('eau', f'{len(ok)} communes sur {len(L)}'))
        else: sources['eau'] = iso(now); E.update({c: x for c, x, _ in ok}); etat['eau'] = {c: x for c, x in E.items() if x}
        print('@ Eau', len(ok), 'communes lues')
    res += eau({c: x for c, x in etat.get('eau', {}).items() if not x[1] or x[1] >= str(now.date())})
    res.sort(key=lambda a: (-a['v'], a['i']))
    print('@ Alertes', [(a['n'], a.get('dep') or len(a['com']), a.get('d'), a.get('f')) for a in res]); print('@ Pannes', pannes)
    # On n'enregistre que s'il y a du nouveau, ou chaque heure pour prouver que la surveillance tourne.
    if res != avant['alertes'] or sources.get('eau') != avant['sources'].get('eau') or avant['le'] < iso(now - dt.timedelta(minutes=50)):
        os.makedirs('etat', exist_ok=True)
        json.dump({'le': iso(now), 'sources': sources, 'alertes': res}, open(SORTIE, 'w'), ensure_ascii=False, separators=(',', ':'))
        json.dump(etat, open(ETAT, 'w'), ensure_ascii=False, separators=(',', ':'))
    # Une panne qui dure doit se voir.
    vieux = [s for s, h in (('meteo', 6), ('crues', 12), ('eau', 60)) if sources.get(s, '') < iso(now - dt.timedelta(hours=h))]
    if vieux: sys.exit('Sources muettes : ' + ', '.join(vieux))
if __name__ == '__main__': main()
