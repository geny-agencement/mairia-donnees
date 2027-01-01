// Surveille les données en ligne : trop vieilles, trop maigres, ou robot en échec. Écrit veille.md s'il y a un souci.
import { existsSync, readdirSync, writeFileSync } from 'node:fs'
import { surveiller } from './departements.mjs'
import { lireJson } from './outils.mjs'
const jour = process.env.JOUR || new Date().toISOString().slice(0, 10)
const age = (d) => Math.round((Date.parse(jour) - Date.parse(d.length === 7 ? d + '-01' : d)) / 864e5)
const soucis = [], bilan = []
/** Âge toléré : le rythme du robot, plus un passage manqué. */
function suivre(nom, robot, dates, max) {
  const l = dates.filter(Boolean).sort(), vieux = l.filter((d) => age(d) > max).length
  if (!l.length) return soucis.push(`**${nom}** : aucune donnée. Robot : ${robot}.`)
  bilan.push(`${nom} : ${l.at(-1)}${vieux ? `, ${vieux} fichier(s) en retard` : ''}`)
  if (age(l.at(-1)) > max) soucis.push(`**${nom}** : rien de neuf depuis le ${l.at(-1)}. Robot : ${robot}.`)
  else if (vieux > l.length * 0.25) soucis.push(`**${nom}** : ${vieux} fichiers sur ${l.length} en retard. Robot : ${robot}.`)
}
const tous = (d, f) => (existsSync('v1/' + d) ? readdirSync('v1/' + d).map((x) => f(lireJson(`v1/${d}/${x}`))) : [])
suivre('Actualités des communes', 'Infos du jour', tous('actus', (x) => x.lu), 4)
suivre('Sorties', 'Infos du jour', tous('evenements', (x) => x.date), 2)
suivre('Commerces', 'Infos du jour', tous('commerces', (x) => x.date), 16)
suivre('Soignants', 'Professionnels de santé', tous('sante', (x) => x.date), 22)
suivre('Fiches des communes', 'Fiches des communes', tous('c', (x) => x.contenus?.date), 16)
suivre('Bureaux de poste', 'Bureaux de poste et relais colis', existsSync('v1/poste.json') ? [lireJson('v1/poste.json').date] : [], 9)
suivre('Relais colis', 'Bureaux de poste et relais colis', existsSync('v1/relais.json') ? [lireJson('v1/relais.json').date] : [], 9)
suivre('Ramassages', 'Calendriers de ramassage', [lireJson('sources/collectes.json').date], 9)
suivre('Artisans', 'Artisans (Sirene)', [lireJson('sources/artisans.json').edition], 70)
suivre('Commerces Sirene', 'Artisans (Sirene)', existsSync('sources/etablissements.json') ? [lireJson('sources/etablissements.json').edition] : [], 70)
suivre('Associations', 'Associations', tous('associations', (x) => x.date), 16)
suivre('Randonnées', 'Randonnées', existsSync('v1/randos.json') ? [lireJson('v1/randos.json').date] : [], 16)
suivre('Lieux à visiter', 'Lieux à visiter', existsSync('v1/visiter.json') ? [lireJson('v1/visiter.json').date] : [], 40)
suivre('Calendriers des fêtes', 'Calendriers des fêtes', existsSync('sources/calendriers-fetes.json') ? [lireJson('sources/calendriers-fetes.json').date] : [], 16)
suivre('Alertes', 'Alertes', existsSync('v1/alertes.json') ? [lireJson('v1/alertes.json').le.slice(0, 10)] : [], 1)
suivre('Loisirs', 'Loisirs', existsSync('v1/loisirs.json') ? [lireJson('v1/loisirs.json').date] : [], 16)
suivre('Laveries', 'Laveries', existsSync('v1/laveries.json') ? [lireJson('v1/laveries.json').date] : [], 16)
suivre('Déchetteries', 'Déchetteries', existsSync('v1/decheteries.json') ? [lireJson('v1/decheteries.json').date] : [], 8)
suivre('Cinémas', 'Cinémas', existsSync('v1/cinemas.json') ? [lireJson('v1/cinemas.json').date] : [], 3)
suivre('Permis', 'Cadastre et permis', tous('permis', (x) => x.edition), 100)

// Calendriers finis depuis plus de deux semaines : le collecteur a sans doute changé son document de place.
const fins = tous('collectes', (x) => x).filter((x) => x.collectes.length).map((x) => [x.source.n, x.collectes.reduce((m, y) => (y.type === 'ordures' && y.confirmeJusque > m ? y.confirmeJusque : m), '')])
const parSource = {}
for (const [n, f] of fins) { const p = (parSource[n] ??= [0, 0]); p[1]++; if (f && age(f) > 14) p[0]++ }
const bientot = Object.entries(parSource).filter(([, [n]]) => n)
bilan.push(`Calendriers finis depuis plus de 14 jours : ${bientot.reduce((s, [, [n]]) => s + n, 0)} sur ${fins.length}`)
if (bientot.length) soucis.push(`**Calendriers de ramassage périmés** : ${bientot.map(([n, [a, b]]) => `${n} (${a} sur ${b})`).join(', ')}. Le nouveau document est à chercher ; en attendant, l'appli affiche ces dates « à confirmer ».`)

// Déchetteries : relevées à la main. Page officielle modifiée, relevé trop vieux, ou saison à venir sans horaires.
if (existsSync('v1/cinemas.json')) {
  const lecteurs = lireJson('sources/cinemas.json').cinemas, muets = lireJson('v1/cinemas.json').lieux.filter((x) => lecteurs[x.i]?.l && (!x.f || x.l < new Date(Date.parse(jour) - 4 * 864e5).toISOString().slice(0, 10)))
  if (muets.length) soucis.push(`**Programmes de cinéma illisibles** : ${muets.map((x) => `[${x.n}](${x.u})`).join(', ')}. Lecteur à revoir dans scripts/cinemas.py.`)
}
if (existsSync('v1/decheteries.json')) {
  const { reseaux, sites } = lireJson('v1/decheteries.json'), dans = new Date(Date.parse(jour) + 14 * 864e5).toISOString().slice(0, 10), md = dans.slice(5)
  const vus = Object.values(reseaux).filter((r) => r.c2 || age(r.vu) > 120)
  const trous = sites.filter((s) => !s.h.some((p) => !p.du || (p.du <= p.au ? md >= p.du && md <= p.au : md >= p.du || md <= p.au)) && !s.x?.some((x) => !x.j && !x.s && x.du <= dans && x.au >= dans))
  if (vus.length) soucis.push(`**Horaires de déchetteries à revérifier** : ${vus.map((r) => `[${r.n}](${r.u})${r.c2 ? ' (page modifiée)' : ''}`).join(', ')}. Relevé à corriger dans sources/decheteries.json, avec sa date « vu ».`)
  if (trous.length) soucis.push(`**Déchetteries sans horaires au ${dans}** : ${trous.map((s) => s.v).join(', ')}.`)
}

// Couverture : une source qui s'effondre d'un coup, même si le robot dit que tout va bien.
if (existsSync('sources/couverture.json')) {
  const l = lireJson('sources/couverture.json'), x = l.at(-1), avant = l.slice(0, -1), milieu = (v) => v.sort((a, b) => a - b)[Math.floor(v.length / 2)]
  if (avant.length > 2) {
    for (const k of new Set(avant.flatMap((y) => Object.keys(y.evenements)))) { const m = milieu(avant.map((y) => y.evenements[k] ?? 0)), n = x.evenements[k] ?? 0; if (m > 40 && n < m * 0.5) soucis.push(`**Événements, ${k}** : ${n} le ${x.jour}, contre ${m} d'habitude.`) }
    for (const [k, nom] of [['actualites', 'Actualités'], ['communesLues', 'Sites de communes lus'], ['agendasLus', 'Autres agendas lus']]) { const m = milieu(avant.map((y) => y[k])); if (x[k] < m * 0.6) soucis.push(`**${nom}** : ${x[k]} le ${x.jour}, contre ${m} d'habitude.`) }
  }
  if (x.detournes.length) soucis.push(`**Site de mairie détourné** : ${x.detournes.join(', ')}. Le nom de domaine mène à un site sans rapport.`)
  bilan.push(`Couverture du ${x.jour} : ${JSON.stringify(x.evenements)}, ${x.communesLues} sites sur ${x.communesAvecSite}`)
}

// Démarches officielles : une page disparue doit être remplacée. Un refus (401, 403, 503) ne prouve rien : ces sites bloquent les robots.
const morts = []
for (const { n, u } of lireJson('v1/demarches.json').groupes.flatMap((g) => g.l)) {
  const essai = () => fetch(u, { redirect: 'follow', signal: AbortSignal.timeout(20000), headers: { 'user-agent': 'Mozilla/5.0 (compatible; KoiKan/1.0; +https://github.com/geny-agencement/mairia-donnees)' } }).then((r) => (r.body?.cancel(), r.status === 404 || r.status === 410), (e) => /ENOTFOUND/.test(String(e.cause?.code)))
  if ((await essai()) && (await essai())) morts.push(`[${n}](${u})`)
}
bilan.push(`Liens de démarches disparus : ${morts.length}`)
if (morts.length) soucis.push(`**Démarches officielles** : page disparue pour ${morts.join(', ')}. À corriger dans v1/demarches.json.`)

// Chaque département pour lui-même : une panne locale disparaît dans le total.
soucis.push(...surveiller(jour))

// Dernier passage de chaque robot.
const { GH_TOKEN, GITHUB_REPOSITORY } = process.env
if (GH_TOKEN) {
  const api = async (u) => { const r = await fetch(`https://api.github.com/repos/${GITHUB_REPOSITORY}/${u}`, { headers: { authorization: `Bearer ${GH_TOKEN}`, accept: 'application/vnd.github+json' } }); if (!r.ok) throw new Error(`${u} ${r.status}`); return r.json() }
  for (const w of (await api('actions/workflows?per_page=100')).workflows) {
    if (!existsSync(w.path) || w.path.endsWith('veille.yml')) continue
    if (w.state !== 'active') { soucis.push(`**${w.name}** : robot arrêté par GitHub (${w.state}).`); continue }
    const [p] = (await api(`actions/workflows/${w.id}/runs?branch=main&status=completed&per_page=1`)).workflow_runs
    if (p) bilan.push(`${w.name} : ${p.conclusion} le ${p.created_at.slice(0, 10)}`)
    if (p && !['success', 'skipped', 'cancelled'].includes(p.conclusion)) soucis.push(`**${w.name}** : le dernier passage a échoué le ${p.created_at.slice(0, 10)}. [Voir](${p.html_url})`)
  }
}
console.log(bilan.map((x) => '@ ' + x).join('\n')); console.log(soucis.length ? '@ SOUCIS\n' + soucis.join('\n') : '@ Tout va bien')
if (soucis.length) writeFileSync('veille.md', soucis.map((x) => '- ' + x).join('\n') + '\n')
