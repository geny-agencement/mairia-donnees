"""Professionnels de santé, d'après l'annuaire santé de l'Assurance maladie (chaque semaine) et FINESS pour les
hôpitaux et maisons de santé. Licence Ouverte. Ce sont des coordonnées professionnelles, rien d'autre n'est gardé.

Un professionnel qui demande son retrait est ajouté à sources/retraits.json (identifiant `i`).
"""
import collections, csv, hashlib, json, math, os, re, shutil, sys, unicodedata, urllib.request

UA = {'user-agent': 'KoiKan (+https://github.com/geny-agencement/mairia-donnees)'}
DEPARTEMENTS = json.load(open('zone.json'))['departements']
INDEX = json.load(open('v1/index.json'))
RETRAITS = set(json.load(open('sources/retraits.json'))['sante'])


def ressources(jeu):
    q = urllib.request.Request(f'https://www.data.gouv.fr/api/1/datasets/{jeu}/', headers=UA)
    return json.load(urllib.request.urlopen(q, timeout=60))['resources']


def telecharger(url, fichier):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(fichier, 'wb') as f:
        shutil.copyfileobj(r, f)


def norme(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().upper()
    s = re.sub(r"[^A-Z0-9]+", ' ', s)
    s = re.sub(r'\bSTE\b', 'SAINTE', re.sub(r'\bST\b', 'SAINT', s))
    return ' '.join(x for x in re.sub(r'\bCEDEX.*', '', s).split() if x not in ('LE', 'LA', 'LES', 'L'))


PAR_NOM, PAR_CP = {}, collections.defaultdict(list)
for code, nom, cp, lon, lat in INDEX['communes']:
    c = {'code': code, 'nom': nom, 'cp': cp, 'lon': lon, 'lat': lat}
    PAR_NOM.setdefault(norme(nom), []).append(c)
    PAR_CP[cp[:5]].append(c)
# Communes fusionnées, encore citées sous leur ancien nom.
for ancien, code in (('CHESNAY', '78158'), ('ROCQUENCOURT', '78158'), ('FOURQUEUX', '78551')):
    PAR_NOM.setdefault(ancien, [c for l in list(PAR_NOM.values()) for c in l if c['code'] == code])
PAR_CODE = {c['code']: c for l in PAR_NOM.values() for c in l}


def commune(cp, ville):
    l = PAR_NOM.get(norme(ville), [])
    # Deux communes peuvent porter le même nom : le code postal départage.
    return next((c for c in l if c['cp'][:5] == cp), None) or next((c for c in l if c['cp'][:2] == cp[:2]), None) or next(iter(PAR_CP.get(cp, [])), None)


PETITS = {'de', 'du', 'des', 'la', 'le', 'les', 'et', 'sur', 'sous', 'en', 'au', 'aux', 'a', 'à', 'd', 'l'}
ACCENTS = {'Allee': 'Allée', 'General': 'Général', 'Republique': 'République', 'Marechal': 'Maréchal', 'Eglise': 'Église', 'Hopital': 'Hôpital', 'Ecole': 'École', 'Liberation': 'Libération', 'Chateau': 'Château', 'Foret': 'Forêt', 'Medical': 'Médical', 'Medicale': 'Médicale', 'Medico': 'Médico', 'Sante': 'Santé', 'Pharm': 'Pharmacie', 'Msp': 'MSP', 'Cmp': 'CMP', 'Csapa': 'CSAPA', 'Pmi': 'PMI'}
def joli(s):
    s = ' '.join((s or '').split()).strip(' .')
    if s != s.upper(): return s
    s = re.sub(r"[^\W\d_]+", lambda m: m.group().lower() if m.group().lower() in PETITS and m.start() else m.group().capitalize(), s)
    s = re.sub(r"\b([DL]) (?=[AEIOUYHÉÈ])", lambda m: m.group(1).lower() + "'", s, flags=re.I)
    s = re.sub(r'[^\W\d_]+', lambda m: ACCENTS.get(m.group(), m.group()), s)
    return s[:1].upper() + s[1:]


def tel(s):
    s = re.sub(r'\D', '', s or '')
    return ' '.join(re.findall('..', s)) if re.fullmatch(r'0\d{9}', s) else ''


# Libellé officiel -> (libellé court, groupe). Le reste des spécialités médicales garde son libellé.
COURTS = {
    'Médecin généraliste': ('Médecin généraliste', 'generaliste'), 'Infirmier': ('Infirmier', 'infirmier'), 'Infirmier en pratique avancée': ('Infirmier en pratique avancée', 'infirmier'),
    'Masseur-kinésithérapeute': ('Kinésithérapeute', 'kine'), 'Chirurgien-dentiste': ('Dentiste', 'dentiste'), 'Pharmacien': ('Pharmacie', 'pharmacie'), 'Laboratoire': ('Laboratoire', 'laboratoire'),
    'Chirurgien-dentiste spécialiste en orthopédie dento-faciale (Orthodontiste)': ('Orthodontiste', 'dentiste'), 'Chirurgien-dentiste spécialiste en chirurgie orale': ('Chirurgien oral', 'dentiste'), 'Chirurgien-dentiste spécialiste en médecine bucco-dentaire': ('Dentiste', 'dentiste'),
    'Orthophoniste': ('Orthophoniste', 'autre'), 'Opticien': ('Opticien', 'autre'), 'Pédicure-podologue': ('Pédicure-podologue', 'autre'), 'Sage-femme': ('Sage-femme', 'autre'), 'Audioprothésiste': ('Audioprothésiste', 'autre'),
    'Orthoptiste': ('Orthoptiste', 'autre'), 'Orthopédiste-orthésiste': ('Orthopédiste', 'autre'), 'Transport sanitaire (Ambulance / Véhicule sanitaire léger)': ('Ambulance', 'autre'),
    'Oto-Rhino-Laryngologue (ORL) et chirurgien cervico-facial': ('ORL', 'specialiste'), 'Gynécologue / Obstétricien': ('Gynécologue', 'specialiste'), 'Dermatologue et vénérologue': ('Dermatologue', 'specialiste'),
    'Chirurgien orthopédiste et traumatologue': ('Chirurgien orthopédiste', 'specialiste'), 'Gastro-entérologue et hépatologue': ('Gastro-entérologue', 'specialiste'), 'Endocrinologue-diabétologue': ('Endocrinologue', 'specialiste'), 'Spécialiste en allergologie': ('Allergologue', 'specialiste'),
}
# Ni utiles à un habitant, ni consultables directement.
EXCLUS = {'Prestataire de services et distributeur de matériel et autre fournisseur', 'Anatomo-Cyto-Pathologiste', 'Anesthésiste réanimateur', 'Médecin biologiste'}
TITRE = {'generaliste', 'specialiste', 'dentiste'}
ETABLISSEMENTS = {'355': 'Hôpital', '106': 'Hôpital', '101': 'Hôpital', '365': 'Clinique', '128': 'Clinique', '129': 'Clinique', '122': 'Clinique', '292': 'Hôpital psychiatrique', '603': 'Maison de santé', '156': 'Centre médico-psychologique', '189': 'Centre médico-psycho-pédagogique', '230': 'Protection maternelle et infantile', '228': 'Centre de santé sexuelle', '197': "Centre d'addictologie"}

pros = {}
def ajouter(nom, metier, groupe, adresse, t, c, **plus):
    if not nom or not c: return
    i = hashlib.sha1('|'.join([norme(nom), metier, c['code'], norme(adresse)]).encode()).hexdigest()[:10]
    if i in RETRAITS: return
    x = {'i': i, 'n': nom, 'k': metier, 'g': groupe, 'a': adresse, 'v': c['nom'], 'cp': c['cp'][:5], 't': t, 'p': [c['lon'], c['lat']], **{k: v for k, v in plus.items() if v}}
    # La même personne revient parfois, avec et sans société : on garde la fiche joignable.
    if i not in pros or (t and not pros[i]['t']): pros[i] = x


def lire(url, fichier):
    telecharger(url, fichier)
    return csv.DictReader(open(fichier, encoding='utf-8-sig', errors='replace', newline=''), delimiter=';')


R = ressources('annuaire-sante-ameli')
source = lambda debut: next(r for r in R if r['format'] == 'csv' and r['url'].rsplit('/', 1)[1].startswith(debut))
edition = source('liste-ps')['last_modified'][:10]
hors = collections.Counter()
for r in lire(source('liste-ps')['url'], '/tmp/ps.csv'):
    cp = r['coordonnees_code_postal'] or ''
    if cp[:2] not in DEPARTEMENTS or r['specialite_libelle'] in EXCLUS or r['nature_exercice_code'] == '00': continue
    c = commune(cp, r['coordonnees_ville'])
    if not c: hors[cp + ' ' + r['coordonnees_ville']] += 1; continue
    metier, groupe = COURTS.get(r['specialite_libelle'], (r['specialite_libelle'].replace('Spécialiste en médecine', 'Médecine').replace('Médecin spécialiste en médecine', 'Médecine'), 'specialiste'))
    personne = ' '.join(x for x in (joli(r['ps_activite_prenom']), joli(r['ps_activite_nom'])) if x)
    nom = (('Dr ' if groupe in TITRE else '') + personne) if personne else joli(r['ps_activite_raison_sociale'])
    adresse = joli(r['coordonnees_voie'])
    secteur = {'1': 'Secteur 1', '3': 'Secteur 2', '0': 'Non conventionné', '2': 'Dépassement permanent'}.get(r['secteur_conventionnel_code'], '') if groupe in ('generaliste', 'specialiste') else 'Non conventionné' if r['secteur_conventionnel_code'] == '0' else ''
    if r['option_tarifaire_libelle']: secteur += ', dépassements modérés'
    ajouter(nom, metier, groupe, adresse, tel(r['coordonnees_num_tel']), c, s=secteur, e=re.sub(r" en mode d'exercice.*", '', r['activite_particuliere_libelle'] or ''))

centres = {}
for r in lire(source('liste-cds')['url'], '/tmp/cds.csv'):
    cp = r['coordonnees_code_postal'] or ''
    if cp[:2] not in DEPARTEMENTS: continue
    x = centres.setdefault((r['etab_finess'], r['coordonnees_voie']), [r, []])
    m = COURTS.get(r['specialite_libelle'], (r['specialite_libelle'],))[0]
    if r['specialite_libelle'] not in EXCLUS and m not in x[1]: x[1].append(m)
for r, metiers in centres.values():
    ajouter(joli(r['etab_raison_sociale']), 'Centre de santé', 'etablissement', joli(r['coordonnees_voie']), tel(r['coordonnees_num_tel']), commune(r['coordonnees_code_postal'], r['coordonnees_ville']), e=', '.join(sorted(metiers)[:12]))

finess = next(r for r in ressources('finess-extraction-du-fichier-des-etablissements') if 'cs1100502-stock' in r['url'])
telecharger(finess['url'], '/tmp/finess.csv')
VOIES = {'R': 'Rue', 'AV': 'Avenue', 'BD': 'Boulevard', 'PL': 'Place', 'RTE': 'Route', 'CHE': 'Chemin', 'ALL': 'Allée', 'IMP': 'Impasse', 'SQ': 'Square', 'QU': 'Quai', 'CRS': 'Cours'}
for l in csv.reader(open('/tmp/finess.csv', encoding='utf-8', errors='replace'), delimiter=';'):
    if l[0] != 'structureet' or l[13] not in DEPARTEMENTS or l[18] not in ETABLISSEMENTS: continue
    c = PAR_CODE.get(l[13] + l[12]) or commune(l[15][:5], l[15][6:])
    ajouter(joli(l[4] or l[3]), ETABLISSEMENTS[l[18]], 'etablissement', joli(' '.join(x for x in (l[7], VOIES.get(l[8], l[8]).upper(), l[9]) if x)), tel(l[16]), c)

zones = collections.defaultdict(list)
for x in pros.values(): zones[f"{math.floor(x['p'][0] / 0.5)}_{math.floor(x['p'][1] / 0.3)}"].append(x)
n = len(pros)
print('@ Santé', n, 'fiches, annuaire du', edition, '; sans commune', sum(hors.values()), hors.most_common(8))
print('@ Groupes', collections.Counter(x['g'] for x in pros.values()).most_common(), 'sans téléphone', sum(not x['t'] for x in pros.values()))
print('@ Métiers', collections.Counter(x['k'] for x in pros.values()).most_common(70))
hier = sum(len(json.load(open('v1/sante/' + f))['pros']) for f in os.listdir('v1/sante')) if os.path.isdir('v1/sante') else 0
if n < 5000 or n < hier * 0.85: sys.exit(f'@ ECHEC trop peu de fiches : {n} contre {hier}')
shutil.rmtree('v1/sante', ignore_errors=True); os.makedirs('v1/sante')
for z, l in zones.items():
    l.sort(key=lambda x: (x['v'], x['k'], x['n'], x['i']))
    with open(f'v1/sante/{z}.json', 'w') as f:
        f.write('{"date":"%s","pros":[\n%s\n]}\n' % (edition, ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in l)))
