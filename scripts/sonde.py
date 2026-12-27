import duckdb,json,urllib.request,time
def j(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'user-agent':'KoiKan'}),timeout=60))
d=j('https://www.data.gouv.fr/api/1/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret/')
L=[(r['title'],r['url'],r.get('filesize'),r['last_modified'][:10]) for r in d['resources']]
pq=[u for t,u,*_ in L if u.endswith('.parquet') and 'stock-stocketablissement-parquet' in u]
ul=[u for t,u,*_ in L if u.endswith('.parquet') and 'stock-stockunitelegale-parquet' in u]
print('@',pq,ul, d['license'])
c=duckdb.connect(); c.execute('install httpfs; load httpfs'); t=time.time()
c.execute(f"create table e as select * from read_parquet('{pq[0]}') where substr(codeCommuneEtablissement,1,2) in ('78','28') and etatAdministratifEtablissement='A'")
print('@ temps',time.time()-t, c.execute('select count(*) from e').fetchone())
print('@',[x[0] for x in c.execute('describe e').fetchall()])
print('@ diff',c.execute('select statutDiffusionEtablissement,count(*) from e group by 1').fetchall())
print('@ registre metiers',c.execute('select count(activitePrincipaleRegistreMetiersEtablissement) from e').fetchall())
naf="('43.21A','43.21B','43.22A','43.22B','43.29A','43.31Z','43.32A','43.32B','43.32C','43.33Z','43.34Z','43.39Z','43.91A','43.91B','43.99A','43.99C','41.20A','31.02Z','31.09B','16.23Z','25.12Z','81.30Z')"
for r in c.execute(f"select activitePrincipaleEtablissement,count(*),count(*) filter(statutDiffusionEtablissement='O'),count(*) filter(statutDiffusionEtablissement='O' and (enseigne1Etablissement is not null or denominationUsuelleEtablissement is not null)) from e where activitePrincipaleEtablissement in {naf} group by 1 order by 2 desc").fetchall(): print('@N',r)
c.execute(f"create table u as select * from read_parquet('{ul[0]}') where siren in (select siren from e)")
print('@ temps',time.time()-t,[x[0] for x in c.execute('describe u').fetchall()])
print('@ morale/physique',c.execute(f"select u.categorieJuridiqueUniteLegale='1000',count(*),count(*) filter(trancheEffectifsUniteLegale not in ('NN','00') and trancheEffectifsUniteLegale is not null) from e join u using(siren) where e.activitePrincipaleEtablissement in {naf} and statutDiffusionEtablissement='O' group by 1").fetchall())
print('@ geny',c.execute("select e.siret,statutDiffusionEtablissement,statutDiffusionUniteLegale,categorieJuridiqueUniteLegale,denominationUniteLegale,enseigne1Etablissement,denominationUsuelleEtablissement,denominationUsuelle1UniteLegale,activitePrincipaleEtablissement,activitePrincipaleRegistreMetiersEtablissement,libelleCommuneEtablissement from e join u using(siren) where siren='820136695'").fetchall())
print('@ noms',c.execute(f"select u.categorieJuridiqueUniteLegale='1000' ei, count(*), count(*) filter(coalesce(enseigne1Etablissement,denominationUsuelleEtablissement,denominationUsuelle1UniteLegale) is not null) from e join u using(siren) where e.activitePrincipaleEtablissement in {naf} and statutDiffusionEtablissement='O' group by 1").fetchall())
for r in c.execute(f"select enseigne1Etablissement,denominationUsuelleEtablissement,denominationUniteLegale,denominationUsuelle1UniteLegale,activitePrincipaleEtablissement,activitePrincipaleRegistreMetiersEtablissement,libelleCommuneEtablissement,trancheEffectifsUniteLegale,etablissementSiege from e join u using(siren) where e.activitePrincipaleEtablissement in {naf} and statutDiffusionEtablissement='O' and categorieJuridiqueUniteLegale<>'1000' and codeCommuneEtablissement in ('78557','78517','28140','78497','78269','28129') limit 45").fetchall(): print('@S',r)
