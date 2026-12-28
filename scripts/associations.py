"""Associations déclarées, d'après le répertoire national des associations (RNA, ministère de l'Intérieur, Licence Ouverte),
et mention de celles que la mairie cite sur son site.

Vie privée : le siège est souvent le domicile d'un membre du bureau. On garde la commune, jamais l'adresse.
"""
import concurrent.futures as cf, glob, html, json, os, re, time, unicodedata, urllib.request, urllib.robotparser, collections, urllib.parse
import duckdb

AGENT = 'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees ; annuaire de liens vers les sites de mairie)'
DEPARTEMENTS = json.load(open('zone.json'))['departements']
COMMUNES = {c['code']: c for c in json.load(open('sources/communes.json'))['communes']}
PARQUET = 'https://www.data.gouv.fr/api/1/datasets/r/cc7b8f0c-45ea-4444-8b55-55d30bc34ac5'


def lire(url, ms=25, methode=None):
    q = urllib.request.Request(url, headers={'user-agent': AGENT}, method=methode)
    return urllib.request.urlopen(q, timeout=ms)


def plat(s):
    s = unicodedata.normalize('NFD', html.unescape(s or '')).encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s).split())


c = duckdb.connect(); c.execute('install httpfs; load httpfs')
url = lire(PARQUET, 60, 'HEAD').geturl()
colonnes = [x[0] for x in c.execute(f"describe select * from read_parquet('{url}')").fetchall()]
print('@ Colonnes', ' '.join(colonnes))
lignes = c.execute(f"""select id, titre, titre_court, objet, objet_social1, date_creat::varchar, date_decla::varchar, siteweb, adrs_codeinsee, position, maj_time::varchar, groupement
  from read_parquet('{url}') where substr(adrs_codeinsee, 1, 2) in ({','.join(f"'{d}'" for d in DEPARTEMENTS)})""").fetchall()
print('@ RNA', len(lignes), collections.Counter(x[9] for x in lignes), 'groupement', collections.Counter(x[11] for x in lignes))

# Familles de la nomenclature des objets sociaux, sur les deux ou trois premiers chiffres du code à six chiffres.
FAMILLES = {'006': 'culture', '007': 'loisirs', '009': 'loisirs', '010': 'patrimoine', '011': 'sport', '013': 'nature', '014': 'amicale', '015': 'ecole', '016': 'autre', '017': 'solidarite', '018': 'solidarite', '019': 'solidarite', '020': 'solidarite', '021': 'famille', '024': 'nature', '034': 'patrimoine'}
print('@ Codes', collections.Counter((x[4] or '')[:3] for x in lignes if x[9] == 'A').most_common(40))
for k in sorted({(x[4] or '')[:3] for x in lignes}):
    l = [x[1] for x in lignes if (x[4] or '')[:3] == k and x[9] == 'A'][:5]
    if l: print('@F', k, FAMILLES.get(k), l)
print('@SH', *[(x[1], x[2], x[4], x[5], x[6], x[7], x[9]) for x in lignes if x[8] == '78557'], sep='\n@SH ')
print('@ Dates de déclaration', sorted(collections.Counter((x[6] or '')[:4] for x in lignes if x[9] == 'A').items()))
