// Bilan de chaque département, rubrique par rubrique : ETAT.md (tableau à lire) et sources/departements.json (historique).
// Rend les soucis à la veille : rubrique vide, ou chute d'un coup dans un seul département, invisible dans le total.
import { existsSync, readdirSync, writeFileSync } from 'node:fs'
import { DEPARTEMENTS, chercheur, communesDe, ecrireJson, lireJson } from './outils.mjs'
const F = 'sources/departements.json'
// Rubrique, minimum attendu par commune du département (0 : seulement « pas vide » ; -1 : peut manquer).
const RUBRIQUES = [['communes', 'Communes', 0], ['sites', 'Sites lus', 0], ['actus', 'Actualités', 0], ['sorties', 'Sorties', 0], ['commerces', 'Commerces', 5], ['soignants', 'Soignants', 3], ['associations', 'Associations', 0], ['poste', 'Poste', 0], ['laveries', 'Laveries', 0], ['randos', 'Randos', 0], ['loisirs', 'Loisirs', 0], ['visiter', 'À visiter', 0], ['cinemas', 'Cinémas', 0], ['cadastre', 'Cadastre', 0.95], ['permis', 'Permis', 0.8], ['poubelles', 'Calendriers de poubelles', -1], ['decheteries', 'Déchetteries', -1]]
export function bilan() {
  const communes = communesDe(), proche = chercheur(communes), dep = new Map(communes.map((c) => [c.code, c.code.slice(0, 2)]))
  const B = Object.fromEntries(DEPARTEMENTS.map((d) => [d, Object.fromEntries(RUBRIQUES.map(([k]) => [k, 0]))]))
  const plus = (d, k, n = 1) => { if (B[d]) B[d][k] += n }
  const parPoint = (k, l) => { for (const x of l) { const p = x.p, [km, c] = p ? proche({ lon: p[0], lat: p[1] }) : [99]; if (km < 6) plus(c.code.slice(0, 2), k) } }
  const lire = (f, cle) => (existsSync(f) ? lireJson(f)[cle] ?? [] : []), dossier = (d) => (existsSync('v1/' + d) ? readdirSync('v1/' + d) : [])
  const recent = new Date(Date.now() - 4 * 864e5).toISOString().slice(0, 10)
  for (const c of communes) {
    const d = dep.get(c.code); plus(d, 'communes')
    if (existsSync(`v1/actus/${c.code}.json`)) { const x = lireJson(`v1/actus/${c.code}.json`); if (c.site && x.lu >= recent) plus(d, 'sites'); plus(d, 'actus', x.actus.length) }
    for (const k of ['cadastre', 'permis']) if (existsSync(`v1/${k}/${c.code}.json`)) plus(d, k)
    if (existsSync(`v1/collectes/${c.code}.json`) && lireJson(`v1/collectes/${c.code}.json`).collectes.length) plus(d, 'poubelles')
    if (existsSync(`v1/associations/${c.code}.json`)) plus(d, 'associations')
  }
  for (const f of dossier('evenements')) for (const e of lireJson(`v1/evenements/${f}`).evenements) if (e.c) plus(e.c.slice(0, 2), 'sorties')
  for (const [k, cle] of [['commerces', 'commerces'], ['sante', 'pros']]) for (const f of dossier(k)) parPoint(k === 'sante' ? 'soignants' : k, lireJson(`v1/${k}/${f}`)[cle])
  parPoint('poste', lire('v1/poste.json', 'points'))
  for (const [k, f, cle] of [['laveries', 'laveries', 'lieux'], ['randos', 'randos', 'randos'], ['loisirs', 'loisirs', 'lieux'], ['visiter', 'visiter', 'lieux'], ['cinemas', 'cinemas', 'lieux'], ['decheteries', 'decheteries', 'sites']]) parPoint(k, lire(`v1/${f}.json`, cle))
  return B
}
export function surveiller(jour) {
  const B = bilan(), H = existsSync(F) ? lireJson(F) : [], soucis = [], avant = H.filter((x) => x.jour !== jour), milieu = (v) => v.sort((a, b) => a - b)[Math.floor(v.length / 2)]
  for (const [d, x] of Object.entries(B)) {
    const mal = []
    for (const [k, nom, min] of RUBRIQUES) {
      const v = avant.slice(-7).map((y) => y.b[d]?.[k]).filter((n) => n !== undefined), m = v.length ? milieu(v) : 0
      if (!x[k] && min >= 0) mal.push(`${nom} : rien`)
      else if (min > 0 && x[k] < min * x.communes) mal.push(`${nom} : ${x[k]} seulement`)
      else if (m > 10 && x[k] < m * 0.6) mal.push(`${nom} : ${x[k]}, contre ${m} d'habitude`)
    }
    if (mal.length) soucis.push(`**Département ${d}** : ${mal.join(' ; ')}.`)
  }
  ecrireJson(F, [...avant.slice(-30), { jour, b: B }])
  const D = Object.keys(B)
  writeFileSync('ETAT.md', `# État des départements au ${jour}\n\nÉcrit chaque matin par la veille.\n\n| Rubrique | ${D.join(' | ')} |\n|---|${D.map(() => '---:').join('|')}|\n${RUBRIQUES.map(([k, nom]) => `| ${nom} | ${D.map((d) => B[d][k]).join(' | ')} |`).join('\n')}\n\n${soucis.length ? '## À surveiller\n\n' + soucis.map((s) => '- ' + s).join('\n') : 'Aucun département en difficulté.'}\n`)
  return soucis
}
if (process.argv[1]?.endsWith('departements.mjs')) { console.log(surveiller(new Date().toISOString().slice(0, 10)).join('\n')) }
