import os, re, urllib.request, time
os.makedirs('sortie/brut', exist_ok=True)
UA = {'User-Agent': 'KoiKan/1.0 (+https://github.com/geny-agencement/mairia-donnees)'}
def g(u, n=None):
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60); b = r.read()
    except Exception as e: print('ECHEC', u, e, flush=True); return b''
    print('OK', u, len(b), flush=True); n and open('sortie/brut/' + n, 'wb').write(b); return b
b = g('https://stores.revolution-laundry.com/sitemap', 'sm.xml').decode()
L = re.findall(r'<loc>([^<]+)', b); print(len(L), L[:15], L[-8:])
g('https://stores.revolution-laundry.com/fr-fr/', 'accueil.html')
F = [u for u in L if '/fr' in u]; print(len(F))
for k, u in enumerate(F[:3] + F[len(F)//2:len(F)//2+2]): g(u, f'p{k}.html'); time.sleep(2)
