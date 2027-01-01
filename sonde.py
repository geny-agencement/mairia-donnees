import sys, os, re, json, html, urllib.request, urllib.parse
sys.path.insert(0, 'scripts')
import collectes as C
for d in ('pdf', 'web', 'brut'): os.makedirs('sortie/' + d, exist_ok=True)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def garde(nom, u, maxi=9e6):
    b = C.lire(u); print('@brut', nom, u[:200], len(b or b''))
    if b and len(b) < maxi: open('sortie/brut/' + nom, 'wb').write(b)
    return b or b''
def nomf(u): return re.sub(r'[^\w.-]', '_', u.split('/')[2].replace('www.', '') + '-' + urllib.parse.unquote(u.split('/')[-1] or u.split('/')[-2]))[-110:]
def page(u, n=3, motif=r'\.pdf'):
    h = C.page(u); x = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style|svg)\b.*?</\1>', '', h))))
    open('sortie/web/' + nomf(u) + '.html', 'w').write(h); l = [(t, v) for t, v in C.liens(h, u) if re.search(motif, v, re.I)]
    print('\n##', u, len(h), len(l)); print('   ', x[:200])
    for t, v in l[:120]: print('   PDF', t[:70], '|', v)
    p = list(dict.fromkeys(v for t, v in l))
    for v in dict.fromkeys([*p[:n], *p[len(p) // 2:len(p) // 2 + 1], *p[-1:]]):
        b = C.lire(v)
        if b and len(b) < 7e6: open('sortie/pdf/' + nomf(v), 'wb').write(b)
    return h
B = 'https://geo.brest-metropole.fr/arcgis/rest/services/public/GPB_ESP/MapServer/'
for k in ('1412005', '1412006', '1412007', '1412017'):
    garde(f'brest-{k}.json', B + k + '?f=json'); garde(f'brest-{k}-ex.json', B + k + '/query?where=1%3D1&outFields=*&returnGeometry=false&resultRecordCount=2000&f=json')
Q = 'https://arcopole.quimper-bretagne-occidentale.bzh/arcgis/rest/services/extranet/L93_DECHET_APP_COLLECTE/MapServer'
garde('quimper.json', Q + '?f=json')
for k in ('14', '21'): garde(f'quimper-{k}.json', Q + f'/{k}/query?where=1%3D1&outFields=*&returnGeometry=false&f=json'); garde(f'quimper-{k}-geo.json', Q + f'/{k}/query?where=1%3D1&outFields=*&returnGeometry=true&f=geojson')
garde('quimper-app.html', 'https://arcopole.quimper-bretagne-occidentale.bzh/web_sig/apps/tourOM/')
garde('ccpcp-map.js', 'https://www.ccpcp.bzh/wp-content/themes/ccpcp/js/data-map.js', 3e7); garde('ccpcp.js', 'https://www.ccpcp.bzh/wp-content/themes/ccpcp/js/ccpcp.js')
garde('lombric-app.js', 'https://www.lombric.com/wp-content/themes/nc_theme/assets/js/app.js')
for c in ('Melun', 'Avon'): garde(f'lombric-{c}.json', 'https://www.lombric.com/ajax/rues.php?commune=' + c)
garde('meaux.html', 'https://www.pays.meaux.fr/apps/jour_collecte/adresse.php')
for u in ('https://www.lombric.com/trier-mes-dechets/collecte-des-dechets/', 'https://www.precoval.fr/calendrier-de-collecte-2027-ibtn/', 'https://www.precoval.fr/calendrier-de-collecte-2027-ccrs/', 'https://www.precoval.fr/calendrier-de-collecte-2027-lpa/', 'https://www.precoval.fr/calendrier-de-collecte-2027-ccpavr/', 'https://www.precoval.fr/', 'https://www.precoval.fr/decheteries/', 'https://www.precoval.fr/les-decheteries/',
          'https://www.normandiesudeure.fr/calendriers-de-collecte/', 'https://www.normandiesudeure.fr/decheteries/', 'https://sietom77.com/calendrier-collecte/', 'https://sietom77.com/dechetterie/', 'https://covaltri77.fr/calendrier', 'https://www.sigidurs.fr/collecte-2026/', 'https://www.sigidurs.fr/2026/12/29/distribution-tout-le-mois-de-decembre/',
          'https://www.pays-iroise.bzh/mon-quotidien/dechets/collecte-des-dechets-et-consignes-de-tri/', 'https://www.pays-iroise.bzh/mon-quotidien/dechets/decheteries-et-recycleries/', 'https://www.pays-iroise.bzh/actualites/collecte-des-dechets-infos-fetes-de-fin-dannee-et-2027/',
          'https://www.cdcla.fr/ramassage-des-dechets/', 'https://www.cdcla.fr/decheteries/', 'https://www.paysduneubourg.fr/environnement/dechets/collecte-des-dechets/', 'https://www.paysduneubourg.fr/environnement/dechets/dechetteries/', 'https://www.roumoiseine.fr/vivre-sur-le-territoire/collecte-des-dechets/dechetteries/', 'https://www.roumoiseine.fr/vivre-sur-le-territoire/collecte-des-dechets/',
          'https://www.cap-sizun.bzh/transitions/dechets/', 'https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/decheteries', 'https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/dechets', 'https://www.pays-landerneau-daoulas.fr/transitions/nos-dechets-nos-ressources/', 'https://www.pays-landerneau-daoulas.fr/decheteries-demandez-votre-carte-dacces/',
          'https://www.quimperle-communaute.bzh/vivre-ici/environnement/la-gestion-des-dechets/les-collectes-de-dechets/', 'https://www.quimperle-communaute.bzh/vivre-ici/environnement/la-gestion-des-dechets/les-collectes-de-dechets/collecte-des-ordures-menageres/', 'https://www.quimperle-communaute.bzh/vivre-ici/environnement/la-gestion-des-dechets/', 'https://www.sietrem.fr/je-gere-mes-dechets/je-trie-mes-dechets/les-calendriers-de-collecte/',
          'https://www.ccpcp.bzh/environnement/service-dechets/carte-interactive-de-la-collecte-des-dechets/', 'https://www.versaillesgrandparc.fr/927/au-quotidien-services-et-vie-pratique/gestion-des-dechets-collecte-tri-et-valorisation/trier-jeter-valoriser-collecte-et-recyclage-des-dechets/jours-et-points-de-collecte-des-dechets-applis-et-guides.htm', 'https://www.sirmotom.fr/', 'https://www.sirmotom.fr/?-Decheteries-', 'https://www.ccgvl77.fr/', 'https://www.paysdenemours.fr/', 'https://valbriard.fr/', 'https://www.sidom-de-lille-en-oise.fr/'):
    try: page(u)
    except Exception as e: print('!', u, repr(e)[:150])
