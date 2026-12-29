"""Chaque parcours a un lien : sa page officielle si elle répond, sinon sa page publique (Waymarked Trails pour OpenStreetMap, DATAtourisme pour les offices)."""
import socket, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def morte(u):
    """Vrai seulement si la page ou le site n'existe plus ; un refus ou une lenteur ne prouve rien."""
    for _ in range(2):
        try: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).close(); return False
        except urllib.error.HTTPError as e: return e.code in (404, 410)
        except urllib.error.URLError as e:
            if not isinstance(e.reason, socket.gaierror): return False
        except Exception: return False
    return True
def page(x, secours): return f"https://hiking.waymarkedtrails.org/#route?id={x['i'][1:]}" if x['i'][0] == 'o' else secours.get(x['i'])
def completer(R, secours, tester=morte):
    L = sorted({x['u'] for x in R if x.get('u') and page(x, secours) not in (None, x['u'])})
    with ThreadPoolExecutor(8) as p: mortes = {u for u, m in zip(L, p.map(tester, L)) if m}
    n = 0
    for x in R:
        if (not x.get('u') or x['u'] in mortes) and page(x, secours): x['u'] = page(x, secours); n += 1
    print('@ Liens', n, 'complétés ; mortes', len(mortes), sorted(mortes), '; sans lien', [x['n'] for x in R if not x.get('u')])
