import sys,re,os,hashlib,io
sys.path.insert(0,'scripts'); import collectes as C
os.makedirs('sortie/pdf',exist_ok=True)
M=re.compile(r'(?i)collecte|d[ée]chet|poubelle|ordure|sictom')
for c in C.COMMUNES:
    if c['nom'] in ('Rambouillet','Chartres','Lucé','Thivars','Mainvilliers','Champhol'):
        h=C.page(c['site']); l=C.liens(h,c['site']); print('@S',c['nom'],c['site'],len(h),len(l),[x for x in l if M.search(x[0]+x[1])][:6])
for u in ['https://rambouillet.fr/vie-pratique/espace-public/gestion-des-dechets/','https://www.chartres.fr/dechets','https://www.xn--luc-dma.fr/actualites/dechets-ce-qui-change-a-luce-en-janvier-2027/','https://barjouville.fr/fr/rb/377756/services-aux-habitants-1']:
    h=C.page(u); print('#####',u,len(h))
    for t in C.lignes_de(h):
        if re.search('(?i)2027|lundi|mardi|mercredi|jeudi|vendredi|collect',t): print('  T',t[:500])
    for t,v in C.liens(h,u):
        if re.search('(?i)calendrier|collecte|2027',t+v): print('  L',t[:90],'|',v[:200])
        if re.search('(?i)2027|calendrier',t+v) and re.search(r'(?i)\.pdf|download|telecharg|media|upload',v) and '2026' not in t:
            b=C.lire(v)
            if b and b[:4]==b'%PDF' and len(b)<9e6: k=hashlib.md5(b).hexdigest()[:10]; open(f'sortie/pdf/{k}.pdf','wb').write(b); print('    =>',k)
