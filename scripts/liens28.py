"""Relie chaque circuit d'Eure-et-Loir à sa page sur randonnees.eurelien.fr (carte, étapes, tracé à télécharger).
Seuls les noms et adresses du plan du site sont lus ; le tracé, réservé par ses auteurs, n'est pas recopié."""
import html, json, re, sys, unicodedata, urllib.request
from regles import Regles
PAGE = 'https://randonnees.eurelien.fr/les-boucles-a-pied/'
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
VIDES = {'le', 'la', 'les', 'l', 'de', 'du', 'des', 'd', 'a', 'au', 'aux', 'en', 'et', 'sur', 'un', 'une'}
def plat(s): return ' '.join(m for m in re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', html.unescape(s or '')).encode('ascii', 'ignore').decode().lower()).split() if m not in VIDES)
def lire(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode('utf8', 'ignore')
def lister(page):
    """nom simplifié -> {(id, titre)} ; « Commune - Nom » compte aussi sous « Nom »."""
    T = {}
    for href, nom in re.findall(r'<a\b[^>]*?href=["\']?([^"\'\s>]*mb_page=circuit[^"\'\s>]*)[^>]*>(.*?)</a>', page, re.S):
        h = html.unescape(href); i, t = re.search(r'mb_id=(\d+)', h), re.search(r'mb_titre=([^&"]+)', h); nom = html.unescape(re.sub(r'<[^>]+>', '', nom)).strip()
        if not i or not nom: continue
        for k in {plat(nom), plat(nom.split(' - ')[-1])} - {''}: T.setdefault(k, set()).add((i[1], t[1] if t else ''))
    return T
def relier(R):
    try:
        if not Regles(lire('https://randonnees.eurelien.fr/robots.txt')).permis(PAGE): return print('@ eurelien.fr refuse les robots')
        T = lister(lire(PAGE + '?mb_page=sitemap'))
    except Exception as e: T = {}; print('! plan de eurelien.fr', repr(e)[:120])
    n, sans = 0, []
    for x in R:
        if x.get('t') or x.get('g') or not ('eurelien.fr' in x.get('u', '') or 'cd28' in x['s'] or 'Eure-et-Loir' in x.get('q', '')): continue
        nom = re.sub(r'\s*[-–]?\s*n° ?\d+$', '', x['n'], flags=re.I)
        c = next((T[k] for k in (plat(nom), plat(nom.split(' - ')[-1]), plat(f"{x['c']} {nom}")) if len(T.get(k, ())) == 1), None)
        if c: (i, t), = c; x['u'] = f'{PAGE}?mb_page=circuit&mb_titre={t}&mb_id={i}'; n += 1
        elif not x.get('u') or 'mb_texte_recherche' in x['u'] and 'mb_id=' not in x['u']: x['u'] = PAGE; sans.append(x['n'])
        else: sans.append('(lien gardé) ' + x['n'])
    print('@ Pages eurelien.fr', len(T), 'noms ;', n, 'circuits reliés ; sans page propre', len(sans), sans)
if __name__ == '__main__':
    d = json.load(open('v1/randos.json')); relier(d['randos']); open('v1/randos.json', 'w').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
