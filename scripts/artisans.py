"""Artisans du bâtiment, du jardin et du dépannage, d'après la base Sirene de l'Insee (Licence Ouverte), publiée chaque mois.

Vie privée : les établissements en diffusion partielle sont écartés, comme les entrepreneurs individuels sans nom
commercial (il ne resterait que leur état civil). On garde la commune, jamais l'adresse : beaucoup travaillent chez eux.
"""
import json, urllib.request
import duckdb

METIERS = {
    '16.23Z': 'Charpentier, Menuisier', '25.12Z': 'Métallerie', '31.02Z': 'Cuisiniste', '31.09B': 'Ébéniste',
    '41.20A': 'Construction et rénovation', '43.12A': 'Terrassement', '43.21A': 'Électricien', '43.22A': 'Plombier', '43.22B': 'Chauffagiste',
    '43.29A': 'Isolation', '43.31Z': 'Plâtrier', '43.32A': 'Menuisier', '43.32B': 'Serrurier, Métallerie', '43.32C': 'Agencement',
    '43.33Z': 'Carreleur, Parquet', '43.34Z': 'Peintre, Vitrier', '43.39Z': 'Rénovation intérieure', '43.91A': 'Charpentier', '43.91B': 'Couvreur',
    '43.99A': 'Étanchéité', '43.99C': 'Maçon', '81.30Z': 'Paysagiste', '95.11Z': 'Dépannage informatique', '95.22Z': 'Réparation électroménager',
}
DEPARTEMENTS = json.load(open('zone.json'))['departements']


def ressources():
    q = urllib.request.Request('https://www.data.gouv.fr/api/1/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret/', headers={'user-agent': 'KoiKan (+https://github.com/geny-agencement/mairia-donnees)'})
    l = json.load(urllib.request.urlopen(q, timeout=60))['resources']
    def trouver(nom):
        return next(r for r in l if r['url'].endswith(f'/stock-{nom}-parquet.parquet'))
    return trouver('stocketablissement'), trouver('stockunitelegale')


etab, unite = ressources()
c = duckdb.connect()
c.execute('install httpfs; load httpfs')
liste = lambda l: '(' + ','.join(f"'{x}'" for x in l) + ')'
c.execute(f"""create table e as select siren, siret, codeCommuneEtablissement commune, activitePrincipaleEtablissement naf, etablissementSiege siege,
    enseigne1Etablissement enseigne, denominationUsuelleEtablissement usuelle
  from read_parquet('{etab['url']}')
  where substr(codeCommuneEtablissement, 1, 2) in {liste(DEPARTEMENTS)} and etatAdministratifEtablissement = 'A'
    and statutDiffusionEtablissement = 'O' and activitePrincipaleEtablissement in {liste(METIERS)}""")
# Une société civile (65xx) dans la construction est presque toujours un programme immobilier.
lignes = c.execute(f"""select e.siren, e.siret, e.commune, e.naf,
    coalesce(e.enseigne, e.usuelle, u.denominationUsuelle1UniteLegale, case when u.categorieJuridiqueUniteLegale <> '1000' then u.denominationUniteLegale end) nom
  from e join read_parquet('{unite['url']}') u using (siren)
  where u.etatAdministratifUniteLegale = 'A' and u.statutDiffusionUniteLegale = 'O' and substr(u.categorieJuridiqueUniteLegale::varchar, 1, 2) <> '65'
  order by e.siege desc, e.siret""").fetchall()

vus, artisans = set(), []
for siren, siret, commune, naf, nom in lignes:
    nom = ' '.join((nom or '').split())
    if len(nom) < 3 or '[ND]' in nom or not any(x.isalpha() for x in nom) or (siren, commune) in vus:
        continue
    vus.add((siren, commune))
    artisans.append([siret, nom, 'Ramoneur' if 'RAMON' in nom.upper() else METIERS[naf], commune])
print('@ Artisans', len(lignes), 'établissements,', len(artisans), 'retenus, édition', etab['last_modified'][:10])
assert len(artisans) > 5000, 'trop peu d’artisans'
artisans.sort()
with open('sources/artisans.json', 'w') as f:
    f.write('{"edition":"%s","artisans":[\n%s\n]}\n' % (etab['last_modified'][:10], ',\n'.join(json.dumps(a, ensure_ascii=False, separators=(',', ':')) for a in artisans)))
