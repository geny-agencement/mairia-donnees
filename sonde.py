import sys, os, re, json, asyncio, urllib.request, urllib.parse
sys.path.insert(0, 'scripts')
import collectes as C
os.makedirs('sortie/pdf', exist_ok=True); os.makedirs('sortie/web', exist_ok=True)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def js(u):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
    except Exception as e: print('!', u, repr(e)[:150]); return {}
# 1. Brest : données ouvertes
for s in ('tournees-de-collecte-des-ordures-menageres-jour-de-passage', 'tournees-de-collecte-du-tri-selectif-jour-de-passage', 'tournee-de-collecte-des-dechets', 'tournee-de-collecte-2024-des-dechets'):
    d = js('https://www.data.gouv.fr/api/1/datasets/' + s + '/'); print('##', s, d.get('license'), d.get('last_modified'))
    for r in d.get('resources', []): print('  ', r.get('format'), r.get('title'), r.get('url'), r.get('last_modified'))
for q in ('collecte déchets jour', 'collecte ordures ménagères secteur', 'jours de collecte', 'déchèteries horaires'):
    d = js('https://www.data.gouv.fr/api/1/datasets/?page_size=60&q=' + urllib.parse.quote(q))
    for x in d.get('data', []):
        o = (x.get('organization') or {}).get('name', ''); print('  dg', q[:12], '|', o, '|', x['title'][:90], '|', x['slug'][:80], '|', (x.get('last_modified') or '')[:10])
# 2. Pages simples et leurs PDF
def prendre(U, motif, n=3):
    l = [(t, u) for t, u in C.liens(C.page(U), U) if re.search(motif, u + ' ' + t, re.I)]; print('##', U, len(l))
    for t, u in l[:140]: print('  ', t[:70], '|', u)
    p = [u for t, u in l if '.pdf' in u.lower()]
    for u in dict.fromkeys([*p[:n], *p[len(p) // 2:len(p) // 2 + 1]]):
        b = C.lire(u)
        if b and len(b) < 8e6: open('sortie/pdf/' + re.sub(r'[^\w.-]', '_', u.split('/')[2].replace('www.', '') + '-' + u.split('/')[-1])[-110:], 'wb').write(b)
M = r'\.pdf|calend|collect|d[eé]ch[eè]|tri\b'
for U in ['https://www.morlaix-communaute.bzh/mon-quotidien/les-dechets/dechets', 'https://www.sietrem.fr/je-gere-mes-dechets/je-trie-mes-dechets/les-calendriers-de-collecte/', 'https://covaltri77.fr/tag/calendriers', 'https://covaltri77.fr/calendriers', 'https://www.sigidurs.fr/particulier/calendrier-de-collecte/', 'https://www.sigidurs.fr/', 'https://www.sdomode.fr/', 'https://www.sdomode.fr/les-decheteries/', 'https://www.sietom77.com/', 'https://www.valcor.bzh/', 'https://www.valcor.bzh/decheteries/', 'https://www.lombric.com/', 'https://www.lombric.com/trier-mes-dechets/', 'https://www.grandparissud.fr/', 'https://www.grandparissud.fr/au-quotidien/dechets/', 'https://www.agglo-paysdemeaux.fr/', 'https://www.cca.bzh/', 'https://www.pays-iroise.bzh/mon-quotidien/dechets/', 'https://www.sigom.fr/', 'https://www.inse27.fr/', 'https://bernaynormandie.fr/', 'https://www.roumoiseine.fr/', 'https://www.ville-pont-audemer.fr/', 'https://www.cdc-vexin-normand.fr/', 'https://www.cdcla.fr/', 'https://www.paysduneubourg.fr/', 'https://www.conches-en-ouche.fr/', 'https://www.smetom-vallee-loing.fr/', 'https://www.sygom.fr/', 'https://www.sirom-maintenon.fr/', 'https://www.sitreva.fr/', 'https://www.loreedelabrie.fr/', 'https://www.versaillesgrandparc.fr/', 'https://gpseo.fr/collecte-dechets', 'https://www.casgbs.fr/', 'https://www.chartres-metropole.fr/dechets/collectes', 'https://www.dreux-agglomeration.fr/au-quotidien/gerer-les-dechets/collectes-des-dechets-et-consignes-de-tri/', 'https://sictombbi.fr/', 'https://www.pays-landerneau-daoulas.fr/', 'https://www.poher.bzh/accueil_poher', 'https://haute-cornouaille.bzh/', 'http://www.cap-sizun.fr']:
    try: prendre(U, M)
    except Exception as e: print('!', U, repr(e)[:150])
# 3. Cartes et recherches par adresse : quelles données la page charge-t-elle ?
async def web():
    from playwright.async_api import async_playwright
    L = ['https://arcopole.quimper-bretagne-occidentale.bzh/web_sig/apps/tourOM', 'https://www.quimper-bretagne-occidentale.bzh/130-la-collecte-des-dechets.htm', 'https://brest.fr/gerer-mon-quotidien/dechets/', 'http://www.pays.meaux.fr/apps/jour_collecte/adresse.php', 'https://www.sietrem.fr/je-gere-mes-dechets/je-trie-mes-dechets/les-calendriers-de-collecte/', 'https://covaltri77.fr/calendriers', 'https://www.pays-iroise.bzh/mon-quotidien/dechets/collecte-des-dechets-et-consignes-de-tri/', 'https://www.quimperle-communaute.bzh/vivre-ici/environnement/la-gestion-des-dechets/les-collectes-de-dechets/', 'https://www.ccpcp.bzh/environnement/service-dechets/carte-interactive-de-la-collecte-des-dechets/', 'https://www.lombric.com/', 'https://www.cca.bzh/', 'https://gpseo.fr/collecte-dechets', 'https://www.paysdesabers.bzh/services-et-demarches/gestion-des-dechets/']
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for i, u in enumerate(L):
            if not C.ROBOTS.permis(u) if hasattr(C, 'ROBOTS') and hasattr(C.ROBOTS, 'permis') else False: print('robots', u); continue
            g = await b.new_page(user_agent=UA['User-Agent'], viewport={'width': 1200, 'height': 900}); R = []
            g.on('response', lambda r: R.append((r.request.resource_type, r.status, r.url)) if r.request.resource_type in ('xhr', 'fetch', 'document') else None)
            try:
                await g.goto(u, timeout=45000); await g.wait_for_timeout(9000); await g.screenshot(path=f'sortie/web/{i}.png')
                print('##WEB', i, u, await g.title())
                for x in R[:60]: print('   ', x[0], x[1], x[2][:330])
                for f in g.frames[1:]: print('    iframe', f.url[:300])
                open(f'sortie/web/{i}.html', 'w').write(await g.content())
            except Exception as e: print('!WEB', u, repr(e)[:200])
            await g.close()
        await b.close()
asyncio.run(web())
