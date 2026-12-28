"""Artisans du bâtiment, du jardin et du dépannage, d'après la base Sirene de l'Insee (Licence Ouverte), publiée chaque mois.

Vie privée : les établissements en diffusion partielle sont écartés, comme les entrepreneurs individuels sans nom
commercial (il ne resterait que leur état civil). On garde la commune, jamais l'adresse : beaucoup travaillent chez eux.
"""
import json, re, urllib.request
import duckdb

METIERS = {
    '16.23Z': 'Charpentier, Menuisier', '25.12Z': 'Métallerie', '31.02Z': 'Cuisiniste', '31.09B': 'Ébéniste',
    '41.20A': 'Construction et rénovation', '43.12A': 'Terrassement', '43.21A': 'Électricien', '43.22A': 'Plombier', '43.22B': 'Chauffagiste',
    '43.29A': 'Isolation', '43.31Z': 'Plâtrier', '43.32A': 'Menuisier', '43.32B': 'Serrurier, Métallerie', '43.32C': 'Agencement',
    '43.33Z': 'Carreleur, Parquet', '43.34Z': 'Peintre, Vitrier', '43.39Z': 'Rénovation intérieure', '43.91A': 'Charpentier', '43.91B': 'Couvreur',
    '43.99A': 'Étanchéité', '43.99C': 'Maçon', '81.30Z': 'Paysagiste', '95.11Z': 'Dépannage informatique', '95.22Z': 'Réparation électroménager',
}
# Commerces de proximité : (métier, catégorie de l'appli). Lieux ouverts au public, donc avec leur adresse.
COMMERCES = {
    '10.71C': ('Boulangerie', 'manger'), '10.71D': ('Pâtisserie', 'manger'), '10.13B': ('Charcuterie', 'manger'), '47.11B': ('Épicerie', 'manger'), '47.11C': ('Supérette', 'manger'), '47.11D': ('Supermarché', 'manger'), '47.11F': ('Hypermarché', 'manger'),
    '47.21Z': ('Primeur', 'manger'), '47.22Z': ('Boucherie', 'manger'), '47.23Z': ('Poissonnerie', 'manger'), '47.24Z': ('Boulangerie, Chocolatier', 'manger'), '47.25Z': ('Caviste', 'manger'), '47.29Z': ('Alimentation', 'manger'), '47.11A': ('Surgelés', 'manger'), '56.21Z': ('Traiteur', 'manger'),
    '56.10A': ('Restaurant', 'restaurant'), '56.10C': ('Restauration rapide', 'restaurant'), '56.30Z': ('Bar', 'restaurant'),
    '47.26Z': ('Tabac', 'boutiques'), '47.41Z': ('Informatique', 'boutiques'), '47.42Z': ('Téléphonie', 'boutiques'), '47.43Z': ('Électroménager', 'boutiques'), '47.51Z': ('Tissus, Mercerie', 'boutiques'), '47.52A': ('Bricolage', 'boutiques'), '47.52B': ('Bricolage', 'boutiques'), '47.54Z': ('Électroménager', 'boutiques'), '47.59A': ('Meubles', 'boutiques'), '47.59B': ('Maison, Décoration', 'boutiques'),
    '47.61Z': ('Librairie', 'boutiques'), '47.62Z': ('Presse, Papeterie', 'boutiques'), '47.64Z': ('Sport', 'boutiques'), '47.65Z': ('Jouets', 'boutiques'), '47.71Z': ('Vêtements', 'boutiques'), '47.72A': ('Chaussures', 'boutiques'), '47.72B': ('Maroquinerie', 'boutiques'), '47.77Z': ('Bijouterie', 'boutiques'), '47.79Z': ('Occasion, Brocante', 'boutiques'),
    '47.73Z': ('Pharmacie', 'services'), '47.75Z': ('Parfumerie', 'services'), '47.76Z': ('Fleuriste, Jardinerie', 'services'), '47.78A': ('Opticien', 'services'), '96.02A': ('Coiffeur', 'services'), '96.02B': ('Institut de beauté', 'services'), '96.01B': ('Pressing', 'services'), '96.04Z': ('Bien-être', 'services'), '45.20A': ('Garage', 'services'), '45.40Z': ('Motos', 'services'), '95.23Z': ('Cordonnerie', 'services'), '95.25Z': ('Horlogerie, Bijouterie', 'services'), '75.00Z': ('Vétérinaire', 'services'),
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
    enseigne1Etablissement enseigne, denominationUsuelleEtablissement usuelle,
    numeroVoieEtablissement num, typeVoieEtablissement tv, libelleVoieEtablissement voie, coordonneeLambertAbscisseEtablissement lx, coordonneeLambertOrdonneeEtablissement ly
  from read_parquet('{etab['url']}')
  where substr(codeCommuneEtablissement, 1, 2) in {liste(DEPARTEMENTS)} and etatAdministratifEtablissement = 'A'
    and statutDiffusionEtablissement = 'O' and activitePrincipaleEtablissement in {liste(list(METIERS) + list(COMMERCES))}""")
# Une société civile (65xx) dans la construction est presque toujours un programme immobilier.
lignes = c.execute(f"""select e.siren, e.siret, e.commune, e.naf,
    coalesce(e.enseigne, e.usuelle, u.denominationUsuelle1UniteLegale, case when u.categorieJuridiqueUniteLegale <> '1000' then u.denominationUniteLegale end) nom
  from e join read_parquet('{unite['url']}') u using (siren)
  where u.etatAdministratifUniteLegale = 'A' and u.statutDiffusionUniteLegale = 'O' and substr(u.categorieJuridiqueUniteLegale::varchar, 1, 2) <> '65'
    and e.naf in {liste(METIERS)}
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

# Commerces : un nom affiché au public est exigé pour un entrepreneur individuel ou une société sans salarié connu ;
# sans enseigne, l'adresse n'est pas donnée, car ce peut être un domicile.
from pyproj import Transformer
wgs = Transformer.from_crs(2154, 4326, always_xy=True)
VOIES = {'RUE': 'Rue', 'AV': 'Avenue', 'BD': 'Boulevard', 'PL': 'Place', 'RTE': 'Route', 'CHE': 'Chemin', 'IMP': 'Impasse', 'ALL': 'Allée', 'SQ': 'Square', 'QU': 'Quai', 'CRS': 'Cours', 'PAS': 'Passage', 'ZAC': 'ZAC', 'ZA': 'ZA', 'CC': 'Centre commercial', 'GR': 'Grande Rue', 'LOT': 'Lotissement', 'RES': 'Résidence', 'RPT': 'Rond-point', 'SEN': 'Sente', 'HAM': 'Hameau', 'LD': ''}
lignes = c.execute(f"""select e.siret, e.commune, e.naf, coalesce(e.enseigne, e.usuelle) affiche,
    coalesce(e.enseigne, e.usuelle, u.denominationUsuelle1UniteLegale, case when u.categorieJuridiqueUniteLegale <> '1000' then u.denominationUniteLegale end) nom, e.num, e.tv, e.voie, e.lx, e.ly,
    case when u.categorieJuridiqueUniteLegale = '1000' then concat_ws(' ', u.nomUniteLegale, u.nomUsageUniteLegale, u.prenom1UniteLegale, u.prenom2UniteLegale, u.prenomUsuelUniteLegale) end personne
  from e join read_parquet('{unite['url']}') u using (siren)
  where u.etatAdministratifUniteLegale = 'A' and u.statutDiffusionUniteLegale = 'O' and substr(u.categorieJuridiqueUniteLegale::varchar, 1, 2) <> '65' and e.naf in {liste(COMMERCES)}
  order by e.siret""").fetchall()
vus, com = set(), []
for siret, commune, naf, affiche, nom, num, tv, voie, lx, ly, personne in lignes:
    nom = ' '.join((nom or '').split())
    # Une « enseigne » réduite à l'état civil de l'entrepreneur n'est pas publiée.
    if personne and set(re.findall(r'\w+', nom.upper())) <= set(re.findall(r'\w+', personne.upper())) | {'M', 'MME', 'MR', 'EI', 'MONSIEUR', 'MADAME'}:
        continue
    if len(nom) < 3 or '[ND]' in nom or not any(x.isalpha() for x in nom) or (nom, commune) in vus:
        continue
    vus.add((nom, commune))
    adresse = ' '.join(x for x in (str(num or '').strip(), VOIES.get((tv or '').strip(), (tv or '').strip().title()), (voie or '').strip()) if x) if affiche else ''
    try:
        lon, lat = (round(x, 4) for x in wgs.transform(float(lx), float(ly))) if affiche else (0, 0)
    except (TypeError, ValueError):
        lon, lat = 0, 0
    if not (0.5 < lon < 2.6 and 47.7 < lat < 49.4): lon, lat = 0, 0
    com.append([siret, nom, *COMMERCES[naf], commune, adresse, lon, lat])
print('@ Commerces Sirene', len(lignes), 'établissements,', len(com), 'retenus, avec adresse', sum(1 for x in com if x[5]), 'avec point', sum(1 for x in com if x[6]))
assert len(com) > 5000, 'trop peu de commerces'
import collections
print('@', collections.Counter(x[2] for x in com).most_common(50))
for x in com[::400]: print('@S', x)
with open('sources/etablissements.json', 'w') as f:
    f.write('{"edition":"%s","etablissements":[\n%s\n]}\n' % (etab['last_modified'][:10], ',\n'.join(json.dumps(a, ensure_ascii=False, separators=(',', ':')) for a in com)))
