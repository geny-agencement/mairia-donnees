import sys, os, re; sys.path.insert(0, 'scripts'); import collectes as C
os.makedirs('sortie/brut', exist_ok=True)
for n, u in (('houdan', 'https://www.cc-payshoudanais.fr/gerer-le-quotidien/dechets/'), ('portes', 'https://www.porteseureliennesidf.fr/pages/collecte-et-valorisation-des-dechets')):
    h = C.page(u); print(n, len(h)); open(f'sortie/brut/{n}.html', 'w').write(h)
    L = [(t, v) for t, v in dict.fromkeys(C.liens(h, u)) if re.search(r'(?i)\.pdf|calendrier|collecte', v + t)]
    for t, v in L: print('  ', t[:60], v)
    k = 0
    for t, v in L:
        if '.pdf' in v and re.search('2027|2026/12|2027/', v) and k < 6: b = C.lire(v); k += 1; b and open(f'sortie/brut/{n}-{k}.pdf', 'wb').write(b); print('OK', k, v, len(b or b''))
