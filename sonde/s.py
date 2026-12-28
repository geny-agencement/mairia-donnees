import json,urllib.request,urllib.parse,collections
UA={'User-Agent':'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def lire(u,data=None,t=180):
    try: return urllib.request.urlopen(urllib.request.Request(u,data=data,headers=UA),timeout=t).read()
    except Exception as e: return ('ERR '+repr(e)).encode()
def dire(n,b,k=700): print('@@',n,len(b),b[:k].decode('utf8','ignore').replace('\n',' '),flush=True)
q='[out:json][timeout:170];(area["ref:INSEE"="78"][admin_level=6]->.a;area["ref:INSEE"="28"][admin_level=6]->.b;);(relation[type=route][route~"^(hiking|foot|walking)$"](area.a);relation[type=route][route~"^(hiking|foot|walking)$"](area.b););out tags bb;'
q=q.replace('(area["ref:INSEE"="78"]','area["ref:INSEE"="78"]',1).replace('->.b;);','->.b;')
for s in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
    b=lire(s,urllib.parse.urlencode({'data':q}).encode())
    if b.startswith(b'{'): break
    dire(s,b)
try:
    e=json.loads(b)['elements']; print('@@OSM relations',len(e))
    for k in ('network','route','roundtrip','operator','distance','sac_scale','website','description'): print('@@OSM',k,collections.Counter(x['tags'].get(k,'-')[:40] for x in e).most_common(8))
    print('@@OSM sans nom',sum('name' not in x['tags'] for x in e))
    for x in e: print('@R',x['id'],json.dumps({k:v[:90] for k,v in x['tags'].items() if k in('name','ref','network','distance','roundtrip','operator','from','to','website')},ensure_ascii=False))
except Exception as x: print('@@OSM KO',x)
for n,u in {
 'eurelien':'https://data.eurelien.fr/api/explore/v2.1/catalog/datasets?limit=100&select=dataset_id&where=search(%22randonn%C3%A9e%22)',
 'altimetrie':'https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json?lon=1.72%7C1.73&lat=48.62%7C48.63&resource=ign_rge_alti_wld&zonly=true',
 'datagouv yvelines':'https://www.data.gouv.fr/api/1/datasets/?q=randonn%C3%A9e%20yvelines&page_size=15',
 'datagouv idf':'https://www.data.gouv.fr/api/1/datasets/?q=sentiers%20promenade%20%C3%AEle-de-france&page_size=15',
 'datatourisme':'https://www.data.gouv.fr/api/1/datasets/?q=datatourisme&page_size=10',
 'idf':'https://data.iledefrance.fr/api/explore/v2.1/catalog/datasets?limit=30&select=dataset_id&where=search(%22randonn%C3%A9e%22)',
}.items():
    b=lire(u,t=60)
    if 'data' in n and n!='idf' and b.startswith(b'{') and b'"data"' in b[:20000]:
        try:
            for d in json.loads(b)['data']: print('@@',n,d['title'],'|',(d.get('organization') or {}).get('name'),'|',d['license'],'|',d['last_modified'][:10],'|',[(r['format'],r['url'][:130]) for r in d['resources'][:3]])
            continue
        except Exception as x: print('KO',x)
    dire(n,b,2000)
