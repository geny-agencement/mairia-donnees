import json,urllib.request,urllib.parse,collections,csv,io,sys
csv.field_size_limit(10**9)
UA={'User-Agent':'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def lire(u,data=None,t=180):
    try: return urllib.request.urlopen(urllib.request.Request(u,data=data,headers=UA),timeout=t).read()
    except Exception as e: return ('ERR '+repr(e)).encode()
B='https://data.eurelien.fr/api/explore/v2.1/catalog/datasets/'
for d in ('eure-et-loir-randonnees','pdipr'):
    m=json.loads(lire(B+d)); x=m['metas']['default']; print('@@META',d,x.get('license'),x.get('modified'),x.get('records_count'),(x.get('description')or'')[:700]); print('@@CHAMPS',d,[(f['name'],f['label'],f['type']) for f in m['fields']])
r=json.loads(lire(B+'eure-et-loir-randonnees/records?limit=100')); print('@@N',r['total_count'])
for x in r['results'][:4]: print('@@FICHE',json.dumps(x,ensure_ascii=False)[:1800])
m=json.loads(lire('https://data.iledefrance.fr/api/explore/v2.1/catalog/datasets/plan-departemental-des-itineraires-de-promenade-et-de-randonnee')); x=m['metas']['default']; print('@@IDF',x.get('title'),x.get('publisher'),x.get('license'),x.get('records_count'),[(f['name'],f['type']) for f in m['fields']],(x.get('description')or'')[:300])
for d in json.loads(lire('https://www.data.gouv.fr/api/1/datasets/?q=datatourisme&page_size=10'))['data']:
    if (d.get('organization')or{}).get('name')!='ADN Tourisme': continue
    print('@@DT',len(d['resources']),[(r['title'],r['filesize']) for r in d['resources']])
    for r in d['resources']:
        t=(r['title'] or '').lower()
        if r['format']!='csv' or not any(k in t for k in('itin','tour','idf','ile-de-france','île-de-france','centre','val')): continue
        b=lire(r['url'],t=300).decode('utf8','ignore'); L=list(csv.DictReader(io.StringIO(b)))
        if not L: print('@@vide',r['title'],b[:200]); continue
        print('@@DTF',r['title'],len(L),list(L[0]))
        cp=next((k for k in L[0] if 'ode_postal' in k.lower()),None); cat=next((k for k in L[0] if 'ategor' in k),None)
        S=[x for x in L if (x.get(cp)or'')[:2] in('78','28')]
        W=[x for x in S if any(k in (x.get(cat)or'') for k in('WalkingTour','Tour','Trail','Itin'))]
        print('@@DTS',r['title'],len(S),len(W),collections.Counter(x[cp][:2] for x in W))
        if W: print('@@DTX',collections.Counter(c.rsplit('/',1)[-1].rsplit('#',1)[-1] for x in W for c in (x[cat]or'').split('|')).most_common(15))
        for x in W[:4]: print('@@DTE',json.dumps(x,ensure_ascii=False)[:1100])
