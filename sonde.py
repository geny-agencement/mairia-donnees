import sys, os, re, json, html, urllib.parse, time
sys.path.insert(0, 'scripts')
import collectes as C
for d in ('pdf', 'web', 'brut', 'brest'): os.makedirs('sortie/' + d, exist_ok=True)
def garde(nom, u, maxi=9e6):
    b = C.lire(u); print('@brut', nom, u[:200], len(b or b''))
    if b and len(b) < maxi: open('sortie/brut/' + nom, 'wb').write(b)
    return b or b''
def page(nom, u):
    h = C.page(u); open(f'sortie/web/{nom}.html', 'w').write(h); print('##', nom, u, len(h))
    for t, v in C.liens(h, u):
        if re.search(r'\.pdf|calend|d[eé]ch[eè]t|wpdm|download', v, re.I): print('   L', t[:60], '|', v)
    return h
B = 'https://geo.brest-metropole.fr/arcgis/rest/services/public/GPB_ESP/MapServer/1412017/query?where=1%3D1&outFields=LIBRU,TEXTE,TEXTE2,ETIQ,FREQUENCE,CALENDRIER,URL,CAS_PARTIC&returnGeometry=true&outSR=4326&geometryPrecision=5&f=json&resultOffset='
for k in range(0, 12000, 2000):
    b = garde(f'brest-{k}.json', B + str(k))
    if b'exceededTransferLimit' not in b: break
garde('brest-zones.json', 'https://geo.brest-metropole.fr/arcgis/rest/services/public/GPB_ESP/MapServer/1412005/query?where=1%3D1&outFields=*&returnGeometry=true&outSR=4326&geometryPrecision=5&f=json')
for n in range(1, 45):
    b = C.lire(f'https://echanges.brest-metropole.fr/VIPDU72/Brestfr/dechets/Calendriers_collecte/SECTEUR_{n}.pdf')
    if b: print('brest secteur', n, len(b)); open(f'sortie/brest/{n}.pdf', 'wb').write(b)
Q = 'https://arcopole.quimper-bretagne-occidentale.bzh/arcgis/rest/services/extranet/L93_DECHET_APP_COLLECTE/MapServer/'
for k in ('21', '20', '19'):
    for e in range(4):
        b = garde(f'quimper-{k}.geojson', Q + f'{k}/query?where=1%3D1&outFields=*&returnGeometry=true&f=geojson')
        if b'"error"' not in b[:200]: break
        time.sleep(20)
for c in ('49', '35', '38'): garde(f'lombric-{c}.json', 'https://www.lombric.com/ajax/rues.php?commune=' + c)
h = C.page('https://covaltri77.fr/calendrier')
for s in re.findall(r'src="([^"]+\.js[^"]*)"', h):
    if 'covaltri77' in s and not re.search('jquery|bootstrap|swiper', s): garde('cov-' + re.sub(r'[^\w.]', '_', s.split('/')[-1]), s)
page('nse', 'https://www.normandiesudeure.fr/systeme/documentheque/?documents_category=198'); page('sna', 'https://www.sna27.fr/vivre-ici/environnement/'); page('sna2', 'https://www.sna27.fr/vivre-ici/environnement/la-collecte-des-dechets/'); page('sig27', 'https://www.sigidurs.fr/collecte-2027/'); page('pa', 'https://www.ville-pont-audemer.fr/vivre-ici/environnement-cadre-de-vie-transports/ordures-menageres/')
page('landivisiau', 'https://www.paysdelandi.com/ma-vie-quotidienne/mes-dechets/'); page('abers', 'https://www.paysdesabers.bzh/services-et-demarches/gestion-des-dechets/'); page('clcl', 'https://www.clcl.bzh/environnement/dechets'); page('ccpbs', 'https://www.ccpbs.fr/rubrique-services/dechets-gestion-des-dechets/la-collecte/informations-pratiques/'); page('cchpb', 'https://www.cchpb.bzh/vivre-et-habiter/gestion-des-dechets/'); page('fouesnant', 'https://www.cc-paysfouesnantais.fr/collecte-des-dechets/'); page('douarnenez', 'https://www.douarnenez-communaute.fr/dechets-et-proprete/dechets/sacs-collectes-et-bornes/')
page('iroise', 'https://www.pays-iroise.bzh/mon-quotidien/dechets/collecte-des-dechets-et-consignes-de-tri/'); page('quimperle', 'https://www.quimperle-communaute.bzh/vivre-ici/environnement/la-gestion-des-dechets/les-decheteries/'); page('crozon', 'https://www.comcom-crozon.com/environnement/collecte-des-dechets/')
for f, p in (('https://www.pays-iroise.bzh/mon-quotidien/dechets/decheteries-et-recycleries/', 'HORAIRES A COMPTER'), ('https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/decheteries', 'Horaires d')):
    t = C.page(f); i = t.find(p)
    for u in dict.fromkeys(re.findall(r'(?:href|src)="([^"]+\.(?:png|jpe?g|webp))"', t[max(0, i - 2500):i + 2500])): garde('img-' + u.split('/')[-1][:60], urllib.parse.urljoin(f, u))
page('inse', 'https://www.sirmotom.fr/?-Horaires-et-acces-'); page('sirmo', 'https://www.sirmotom.fr/?Horaires-et-acces')
for u in ('https://www.precoval.fr/wp-content/uploads/2026/12/livret-bernay-2027.pdf', 'https://www.precoval.fr/wp-content/uploads/2026/12/IBTN-Beaumont2027.pdf', 'https://www.precoval.fr/wp-content/uploads/2026/12/PAVR2027-livret-pont-audemer-2027-ld-Copie.pdf', 'https://www.precoval.fr/wp-content/uploads/2026/12/1-Les-Preaux-2027-2027-secteur1.pdf'): garde(u.split('/')[-1], u, 2e7)
