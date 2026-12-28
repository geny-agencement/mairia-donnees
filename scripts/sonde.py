"""Calendriers 2027 publiés par les mairies elles-mêmes : pages et PDF de leur site."""
import re,sys,json,os,io,hashlib,time
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'scripts'); import collectes as C, urllib.request
part=int(sys.argv[1]); os.makedirs('sortie/pdf',exist_ok=True)
if part==0:
    for h in ('www.chartres-metropole.fr','www.casgbs.fr','gpseo.fr'):
        try:
            r=urllib.request.urlopen(urllib.request.Request(f'https://{h}/robots.txt',headers={'User-Agent':C.AGENT}),timeout=20); print('@R',h,r.status,r.read()[:1200])
        except Exception as e: print('@R',h,repr(e))
def a2027(c):
    try: x=json.load(open(f'v1/collectes/{c}.json'))
    except FileNotFoundError: return False
    return any(max(y.get('dates') or [''])>='2027-06' for y in x['collectes'])
M=re.compile(r'(?i)collecte|d[ée]chet|poubelle|ordure|sictom|sirtom|ramassage|\btri\b|encombrant|propret'); NON=re.compile(r'(?i)sanguin|don du sang|v[êe]tement|taxe|r[èe]glement|t[ée]l[ée]thon|collecte de sang|jouets|banque alimentaire')
def commune(c):
    out=[]; site=c.get('site')
    if not site: return c,out
    try: f=json.load(open(f"v1/c/{c['code']}.json"))['contenus'].get('rubriques',{})
    except Exception: f={}
    cand=[(x['nom'],x['url']) for r in f.values() for x in r.get('liens',[])+r.get('docs',[]) if M.search(x['nom']+' '+x['url']) and not NON.search(x['nom'])]
    try: a=json.load(open(f"v1/actus/{c['code']}.json"))['actus']; cand+=[(x['t'],x['u']) for x in a if M.search(x['t']) and not NON.search(x['t'])]
    except Exception: pass
    h=C.page(site); hote=urlsplit(site).netloc.replace('www.','')
    cand+=[(t,u) for t,u in C.liens(h,site) if M.search(t+' '+u) and not NON.search(t+u)]
    vus=set(); n=0; t0=time.time(); file=[(t,u,0) for t,u in cand]
    file.sort(key=lambda x:-(('2027' in x[0]+x[1])*4+bool(re.search('(?i)calendrier|jour',x[0]+x[1]))*2))
    while file and n<12 and time.time()-t0<240:
        t,u,p=file.pop(0); u=u.split('#')[0]
        if u in vus or not u.startswith('http') or re.search(r'facebook|chartres-metropole\.fr|publidata|\.(jpe?g|png|docx?|zip|webp)$',u) or re.search(r'20(1\d|2[0-5])',t+u.split('/')[-1]): continue
        vus.add(u); n+=1; b=C.lire(u)
        if not b: continue
        if b[:4]==b'%PDF':
            try:
                import pdfplumber; d=pdfplumber.open(io.BytesIO(b)); x='\n'.join((q.extract_text() or '') for q in d.pages[:3])
            except Exception: x=''
            if not re.search('2027',x+t+u) or not re.search(r'(?i)collect|ordure|emballage|tri|calendrier',x+t+u): continue
            k=hashlib.md5(b).hexdigest()[:10]
            if len(b)<6e6: open(f'sortie/pdf/{k}.pdf','wb').write(b)
            out.append(('PDF',t,u,k,len(d.pages),x[:1500]))
        else:
            x=b.decode('utf8','ignore'); L=[q for q in C.lignes_de(x)]
            z=[i for i,q in enumerate(L) if re.search(r'(?i)(lundi|mardi|mercredi|jeudi|vendredi|samedi)',q) and len(q)<400]
            garde=sorted({j for i in z for j in (i-2,i-1,i,i+1) if 0<=j<len(L) and len(L[j])<400})
            txt=[L[j] for j in garde]
            if re.search(r'(?i)ordure|emballage|bac jaune|tri s|recycl',' '.join(txt)): out.append(('HTML',t,u,'2027' if '2027' in ' '.join(L) else '',0,'\n'.join(txt)[:2500]))
            if p<1 : file=[(t2,u2,p+1) for t2,u2 in C.liens(x,u) if M.search(t2+' '+u2.split('/')[-1]) and not NON.search(t2+u2) and (u2 not in vus)][:12]+file; file.sort(key=lambda x:-(('2027' in x[0]+x[1])*4+bool(re.search('(?i)calendrier|jour',x[0]+x[1]))*2))
    return c,out
L=[c for i,c in enumerate(C.COMMUNES) if i%6==part and not a2027(c['code'])]
R=[]
with ThreadPoolExecutor(12) as t:
    for c,o in t.map(lambda c:(lambda:commune(c))() ,L): R+=[{'c':c['code'],'n':c['nom'],'g':a,'t':t2,'u':u,'k':k,'p':p,'x':x} for a,t2,u,k,p,x in o]; print('@',c['nom'],len(o),flush=True)
json.dump(R,open(f'sortie/r{part}.json','w'),ensure_ascii=False,indent=0)
