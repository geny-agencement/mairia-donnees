import json,urllib.request,urllib.parse,collections,csv,io,re,html,time
csv.field_size_limit(10**9)
UA={'User-Agent':'Mozilla/5.0 (compatible; KoiKan/1.0; +https://github.com/geny-agencement/mairia-donnees)'}
def lire(u,data=None,t=120):
    try: return urllib.request.urlopen(urllib.request.Request(u,data=data,headers=UA),timeout=t).read()
    except Exception as e: return ('ERR '+repr(e)).encode()
SP='https://www.service-public.gouv.fr/particuliers/vosdroits/'
L=[SP+x for x in 'N358 N360 F1427 F1432 F1360 R11193 R16396 R51788 R1396 F870 R46526 F1726 F24570 F2726 N530 F1137 R2054 F870 R1976 F1342 N19804 F35017 R57602 R58261'.split()]+'''https://rendezvouspasseport.ants.gouv.fr/ https://ants.gouv.fr/ https://passeport.ants.gouv.fr/ https://permisdeconduire.ants.gouv.fr/ https://immatriculation.ants.gouv.fr/ https://france-identite.gouv.fr/ https://mespoints.permisdeconduire.gouv.fr/ https://histovec.interieur.gouv.fr/ https://siv.interieur.gouv.fr/map-usg-ui/do/accueil_certificat https://www.certificat-air.gouv.fr/ https://www.amendes.gouv.fr/ https://www.antai.gouv.fr/ https://www.impots.gouv.fr/accueil https://www.impots.gouv.fr/particulier https://timbres.impots.gouv.fr/ https://www.caf.fr/ https://www.mesdroitssociaux.gouv.fr/ https://chequeenergie.gouv.fr/ https://france-renov.gouv.fr/ https://www.ameli.fr/ https://www.ameli.fr/assure https://www.monespacesante.fr/ https://www.info-retraite.fr/ https://www.demande-logement-social.gouv.fr/ https://www.maprocuration.gouv.fr/ https://casier-judiciaire.justice.gouv.fr/ https://www.plainte-en-ligne.masecurite.interieur.gouv.fr/ https://www.masecurite.interieur.gouv.fr/fr https://17cyber.gouv.fr/ https://www.francetravail.fr/accueil/ https://monenfant.fr/ https://www.cesu.urssaf.fr/ https://www.pajemploi.urssaf.fr/ https://www.france-services.gouv.fr/ https://www.moncompteformation.gouv.fr/ https://www.msa.fr/ https://franceconnect.gouv.fr/ https://www.cartegrise.gouv.fr/ https://www.justice.fr/ https://www.interieur.gouv.fr/ https://baignades.sante.gouv.fr/'''.split()
for u in dict.fromkeys(L):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25); b=r.read(300000).decode('utf8','ignore'); m=re.search(r'<title[^>]*>(.*?)</title>',b,re.S|re.I); print('@L',r.status,u,'->',r.geturl() if r.geturl()!=u else '=','|',html.unescape(' '.join((m[1] if m else '').split()))[:110],flush=True)
    except Exception as e: print('@L ERR',u,repr(e)[:90],flush=True)
    time.sleep(.6)
I=json.load(open('v1/index.json'))['communes']
D='https://equipements.sports.gouv.fr/api/explore/v2.1/catalog/datasets/'
b=lire(D+'data-es/records?limit=3&where='+urllib.parse.quote('dep_code="78" and equip_type_famille like "Bassin"')); print('@ES',b[:3500].decode('utf8','ignore'))
b=lire(D+'data-es/records?limit=100&group_by=equip_type_famille&select='+urllib.parse.quote('equip_type_famille,count(*) as n')+'&where='+urllib.parse.quote('dep_code in ("78","28")')); print('@ESF',b[:5000].decode('utf8','ignore'))
j=json.loads(lire('https://www.data.gouv.fr/api/1/datasets/qualite-des-sites-de-baignade-1/')); print('@B',j['license'],[(r['title'],r['url']) for r in j['resources']])
for r in j['resources']:
    if r['format']=='csv':
        t=lire(r['url']).decode('utf8','ignore'); d=';' if t[:300].count(';')>5 else ','; R=list(csv.DictReader(io.StringIO(t),delimiter=d)); print('@BC',len(R),list(R[0])); 
        for x in R:
            if any((x.get(k)or'') in('78','28','91','27','95','41','72','61','45') for k in x if 'dep' in k.lower()): print('@BX',{k:v for k,v in x.items() if v and k in('nom_site','commune','libelle_commune','latitude','longitude','type_eau_norm','qualite','annee','statut_donnees','libelle_departement')})
        break
j=[d for d in json.loads(lire('https://www.data.gouv.fr/api/1/datasets/?q=datatourisme&page_size=10'))['data'] if (d.get('organization')or{}).get('name')=='ADN Tourisme'][0]
for r in j['resources']:
    if r['title'] not in('datatourisme-reg-idf.csv','datatourisme-reg-cvl.csv'): continue
    R=list(csv.DictReader(io.StringIO(lire(r['url'],t=300).decode('utf8','ignore')))); C=collections.Counter()
    for x in R:
        k={c.rsplit('#',1)[-1].rsplit('/',1)[-1] for c in x['Categories_de_POI'].split('|')}
        for c in k: C[c]+=1
        if k&{'ThemePark','ZooAnimalPark','AmusementPark','AdventurePark','SwimmingPool','WaterPark','NauticalCentre','Aquarium','ActivityPark','LeisureComplex','Beach','BathingArea','BoatRental'}: print('@DT',r['title'][-7:-4],x['Nom_du_POI'][:60],'|',x['Code_postal_et_commune'],'|',sorted(k-{'PlaceOfInterest','PointOfInterest','LocalBusiness'}),'|',x['Date_de_mise_a_jour'])
    print('@DTC',r['title'],C.most_common(120))
la=[c[4] for c in I]; lo=[c[3] for c in I]; z=f'{min(la)-.7:.2f},{min(lo)-.9:.2f},{max(la)+.7:.2f},{max(lo)+.95:.2f}'; z2=f'{min(la)-.15:.2f},{min(lo)-.2:.2f},{max(la)+.15:.2f},{max(lo)+.2:.2f}'
q=f'[out:json][timeout:200];(nwr[tourism~"^(theme_park|zoo|aquarium)$"][name]({z});nwr[leisure=water_park][name]({z});)->.a;(nwr[leisure~"^(swimming_area|marina|sports_centre|bathing_place|trampoline_park|miniature_golf|adventure_park)$"][name]({z2});nwr[sport~"canoe|kayak|sailing|rowing|water_ski|wakeboard|scuba|climbing_adventure|karting"][name]({z2});nwr[leisure=sports_centre][sport~swimming]({z2}););out tags center;.a out tags center;'
for s in ('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter','https://overpass.kumi.systems/api/interpreter')*2:
    b=lire(s,urllib.parse.urlencode({'data':q}).encode(),240)
    if b[:1]==b'{': break
    print('@!',s,b[:100]); time.sleep(20)
for e in json.loads(b)['elements']:
    t=e['tags']; g=t.get('tourism') or t.get('leisure') or '-'
    if g=='sports_centre' and not re.search('swim|canoe|sail|row|ski|wake|karting|adventure',t.get('sport','')): continue
    print('@O',g,t.get('sport','-')[:25],'|',t.get('name'),'|',t.get('addr:city','-'),'|',t.get('website') or t.get('contact:website') or '-','|',t.get('zoo') or t.get('attraction') or '', '|',t.get('access',''),t.get('wikidata',''))
