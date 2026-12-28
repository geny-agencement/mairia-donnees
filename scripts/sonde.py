"""Repérage des calendriers chez les collecteurs : pages, liens utiles, texte."""
import re,sys,collections
sys.path.insert(0,'scripts'); import collectes as C
D={'chartres':'https://www.chartres-metropole.fr/dechets/collectes','dreux':'https://www.dreux-agglomeration.fr/au-quotidien/gerer-les-dechets/collectes-des-dechets-et-consignes-de-tri/','gpseo':'https://gpseo.fr/collecte-dechets','bbi':'https://sictombbi.fr/','casgbs':'https://www.casgbs.fr/','vgp':'https://www.versaillesgrandparc.fr/169/au-quotidien-services-et-vie-pratique/gestion-des-dechets-collecte-tri-et-valorisation.htm','gally':'https://cc-gallymauldre.fr/article/collecte-des-dechets','siom':'https://www.siom.fr/infos-pratiques/jours-et-points-de-collecte/','sudyv':'https://www.sictomsudyvelines.fr/date-des-collectes/','houdan':'https://www.cc-payshoudanais.fr/gerer-le-quotidien/dechets/','portes':'https://www.porteseureliennesidf.fr/pages/collecte-et-valorisation-des-dechets','coeur':'https://www.coeur-yvelines.fr/environnement/calendriers-de-collecte-des-dechets/','chateaudun':'https://sictom-chateaudun.com/calendrier-de-collecte','sirtomchateaubeauce':'https://www.coeurdebeauce.fr/'}
M=re.compile(r'(?i)collect|calendrier|dechet|d%C3%A9chet|déchet|ordure|tri\b|2027|ramassage|jour')
for n,u in D.items():
    vus=set(); file=[(u,0)]
    while file and len(vus)<9:
        x,p=file.pop(0)
        if x in vus: continue
        vus.add(x); h=C.page(x); print(f'\n##### {n} {x} {len(h)}')
        if not h: continue
        L=[t for t in C.lignes_de(h) if re.search(r'(?i)2027|2026|calendrier|collect|lundi|mardi|mercredi|jeudi|vendredi',t)]
        for t in list(dict.fromkeys(L))[:60]: print('  T',t[:240])
        for f in re.findall(r'<iframe[^>]+src="([^"]+)"|data-url="([^"]+)"|(https?://[^"\' ]*(?:arcgis|umap|geojson|api|export)[^"\' ]*)',h)[:12]: print('  I',''.join(f)[:220])
        l=[(t,v) for t,v in C.liens(h,x) if M.search(t+' '+v)]
        for t,v in l[:130]: print('  L',t[:80],'|',v[:230])
        if p<1:
            import urllib.parse as q
            file+=[(v,p+1) for t,v in l if q.urlsplit(v).netloc==q.urlsplit(u).netloc and not re.search(r'\.(pdf|jpe?g|png|zip)|#',v) and re.search(r'(?i)calendrier|jour|collecte|ordure',t+v)]
