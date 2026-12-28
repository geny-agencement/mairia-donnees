import re
from urllib.parse import urlsplit

class Regles:
    """robots.txt selon la RFC 9309 : le groupe qui nous nomme, sinon « * » ; la règle la plus longue l'emporte."""
    def __init__(self, texte):
        self.r, agents, entete = {}, [], False
        for l in texte.splitlines():
            m = re.match(r'\s*([\w-]+)\s*:\s*(.*?)\s*$', l.split('#')[0])
            if not m: continue
            k, v = m[1].lower(), m[2]
            if k == 'user-agent': agents = agents + [v.lower()] if entete else [v.lower()]; entete = True; [self.r.setdefault(a, []) for a in agents]
            elif k in ('allow', 'disallow'):
                entete = False
                if v: [self.r[a].append((k == 'allow', v)) for a in agents]
    def permis(self, url):
        x = urlsplit(url); c = (x.path or '/') + ('?' + x.query if x.query else ''); g = self.r.get('mairiabot', self.r.get('*', []))
        ok = [(len(p), a) for a, p in g if re.match(re.sub(r'\\\$$', '$', re.escape(p).replace(r'\*', '.*')), c)]
        return max(ok)[1] if ok else True
