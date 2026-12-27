import json,urllib.request,urllib.parse
def j(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'user-agent':'KoiKan'}),timeout=60))
for q in ['annuaire santé extraction professionnels libre accès','annuaire santé ameli','annuaire santé cnam','finess etablissements','professionnels de santé libéraux coordonnées tarifs']:
    for d in j('https://www.data.gouv.fr/api/1/datasets/?page_size=6&q='+urllib.parse.quote(q))['data']:
        print('@D',d['slug'],'|',d['title'],'|',(d['organization'] or {}).get('name'),'|',d['license'],'|',d['last_modified'][:10])
        for r in d['resources'][:7]: print('@   ',r['title'][:70],r['format'],r.get('filesize'),r['url'][:150],r['last_modified'][:10])
