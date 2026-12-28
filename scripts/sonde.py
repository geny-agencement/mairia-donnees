import sys,re,os,hashlib
sys.path.insert(0,'scripts'); import collectes as C, urllib.request
for h in ('rambouillet.fr','api.neopse.com','www.sictomregionrambouillet.com','www.sitreva.fr'):
    try: print('@R',h,urllib.request.urlopen(urllib.request.Request(f'https://{h}/robots.txt',headers={'User-Agent':C.AGENT}),timeout=20).read().decode('utf8','ignore')[:1500])
    except Exception as e: print('@R',h,repr(e))
