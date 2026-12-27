import duckdb,json,urllib.request
def j(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'user-agent':'KoiKan'}),timeout=60))
R=j('https://www.data.gouv.fr/api/1/datasets/annuaire-sante-ameli/')['resources']
def dl(u,f):
    urllib.request.urlretrieve(u,f); b=open(f,'rb').read(1500); print('@T',f,b[:1500])
ps=next(r['url'] for r in R if 'liste-ps' in r['url']); cds=next(r['url'] for r in R if 'liste-cds' in r['url'])
dl(ps,'ps.csv'); dl(cds,'cds.csv')
F=j('https://www.data.gouv.fr/api/1/datasets/finess-extraction-du-fichier-des-etablissements/')['resources']
dl(next(r['url'] for r in F if 'cs1100507-stock' in r['url']),'geo.csv'); dl(next(r['url'] for r in F if 'cs1100502-stock' in r['url']),'etab.csv')
c=duckdb.connect()
for f in ('ps','cds'):
    try:
        c.execute(f"create table {f} as select * from read_csv('{f}.csv',all_varchar=true,ignore_errors=true)")
        cols=[x[0] for x in c.execute(f'describe {f}').fetchall()]; print('@C',f,c.execute(f'select count(*) from {f}').fetchone(),cols)
        for k in cols:
            v=c.execute(f'select "{k}",count(*) n from {f} group by 1 order by 2 desc limit 45').fetchall(); d=c.execute(f'select count(distinct "{k}") from {f}').fetchone()[0]
            print('@V',f,k,d,v if d<200 else v[:3])
    except Exception as e: print('@X',f,str(e)[:400])
import csv,collections
n=collections.Counter()
for l in csv.reader(open('etab.csv',encoding='utf-8',errors='replace'),delimiter=';'):
    if l[0]=='structureet' and l[13] in('78','28'): n[(l[18],l[19])]+=1
print('@F',n.most_common(60))
for l in open('etab.csv',encoding='utf-8',errors='replace'):
    if ';620;' in l and ';78;' in l: print('@P',l[:500]); break
for l in open('geo.csv',encoding='utf-8',errors='replace'):
    if l.startswith('geolocalisation'): print('@G',l[:300]); break
