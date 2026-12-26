const UA={headers:{'user-agent':'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}}
const j=async u=>(await fetch(u,{...UA,signal:AbortSignal.timeout(90000)})).json()
const c=(l)=>Object.entries(l.reduce((a,x)=>(a[x]=(a[x]??0)+1,a),{})).sort((a,b)=>b[1]-a[1])
let l=[]; for(const d of ['78','28']){let u=`https://data.ademe.fr/data-fair/api/v1/datasets/liste-des-entreprises-rge-2/lines?size=2000&code_postal_starts=${d}`;while(u){const r=await j(u);l.push(...r.results);u=r.results.length?r.next:null}}
console.log('@ RGE',l.length,new Set(l.map(x=>x.siret)).size,JSON.stringify(c(l.map(x=>x.domaine))));console.log('@ RGEm',JSON.stringify(c(l.map(x=>x.meta_domaine))),JSON.stringify(c(l.map(x=>x.particulier))))
console.log('@ RGEx',l.slice(300,325).map(x=>[x.nom_entreprise,x.commune,x.code_postal,x.telephone,x.site_internet,x.domaine].join('|')).join(' ## '))
let b=[]; for(const d of ['78','28'])for(let i=0;i<3000;i+=100){const r=await j(`https://opendata.agencebio.org/api/gouv/operateurs?departements=${d}&nb=100&debut=${i}`);b.push(...r.items);if(r.items.length<100)break}
console.log('@ BIO',b.length,JSON.stringify(c(b.flatMap(x=>x.activites.map(a=>a.nom)))),JSON.stringify(c(b.flatMap(x=>x.categories.map(a=>a.nom)))))
console.log('@ BIOv',JSON.stringify(c(b.flatMap(x=>Object.entries(x.venteAnnuaire??{}).filter(([,v])=>v===true).map(([k])=>k)))),JSON.stringify(c(b.flatMap(x=>(x.annuaireActivites??[]).map(a=>a.nom))).slice(0,50)))
const v=b.filter(x=>x.venteAnnuaire?.venteParticuliers);console.log('@ BIOp',v.length,v.slice(0,30).map(x=>[x.denominationcourante||x.raisonSociale,x.reseau,x.telephone,(x.siteWebs??[]).map(s=>s.url).join(','),(x.annuaireActivites??[]).map(a=>a.nom).join('+'),x.productions.slice(0,4).map(p=>p.nom).join(',')].join('|')).join(' ## '))
console.log('@ BIOa',JSON.stringify(v[0]).slice(0,3000))
