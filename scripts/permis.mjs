// Fabrique v1/permis/<code>.json : autorisations d'urbanisme accordées depuis 2013, rattachées aux parcelles.
// Sources, Licence Ouverte : Sitadel (SDES, ministère chargé de l'urbanisme), cadastre (DGFiP, Etalab).
// Les noms des demandeurs ne sont pas repris.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { ensemble } from './outils.mjs'

const { communes } = JSON.parse(readFileSync('sources/communes.json', 'utf8'))
const pause = (ms) => new Promise((r) => setTimeout(r, ms))
async function prendre(url, essais = 4) {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(180000), headers: { 'user-agent': 'mairia-donnees' } })
      if (r.status === 400 || r.status === 404) { const m = (await r.text()).slice(0, 300); if (!url.includes('etalab')) console.log(r.status, url.slice(-90), m); return null }
      if (!r.ok) throw new Error(String(r.status))
      const b = Buffer.from(await r.arrayBuffer())
      return (b[0] === 0x1f && b[1] === 0x8b ? gunzipSync(b) : b).toString('utf8')
    } catch (e) { if (i >= essais) throw new Error(`${url} : ${e.message}`); await pause(i * 3000) }
  }
}

/* Communes fusionnées : les vieux dossiers gardent l'ancien code. */
const actuel = {}
await ensemble(communes, 8, async (c) => {
  actuel[c.code] = c.code
  const g = JSON.parse((await prendre(`https://geo.api.gouv.fr/communes/${c.code}?fields=anciensCodes`)) ?? '{}')
  for (const a of g.anciensCodes ?? []) actuel[a] = c.code
})
console.log('Codes suivis', Object.entries(actuel).filter(([a, b]) => a !== b))

/* Dossiers */
const DIDO = 'https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/'
const FICHIERS = { logements: '8b35affb-55fc-4c1f-915b-7750f974446a', locaux: 'f8f0700f-806c-40a7-83b1-f21cf507e7c4', amenager: '96883f50-538b-41f9-a059-c6eb97e6a23a', demolir: '1a9a2f0c-56fe-4e69-84a7-fbbda2121f02' }
const decouper = (l) => [...l.matchAll(/(?:^|;)(?:"((?:[^"]|"")*)"|([^;]*))/g)].map((m) => (m[1] ?? m[2] ?? '').replace(/""/g, '"').trim())
let edition = ''
async function lire(id) {
  const d = new Date()
  // Le mois en cours est annoncé avant d'être ouvert : on recule jusqu'à la dernière édition publique.
  for (let i = 0; i < 6; i++, d.setUTCMonth(d.getUTCMonth() - 1)) {
    const mois = d.toISOString().slice(0, 7), lignes = []
    let ouvert = true
    for (const dep of new Set(Object.keys(actuel).map((c) => c.slice(0, 2)))) {
      const t = await prendre(`${DIDO}${id}/csv?millesime=${mois}&withColumnName=true&withColumnDescription=false&withColumnUnit=false&DEP_CODE=eq:${dep}`)
      if (t === null) { ouvert = false; break }
      const l = t.split(/\r?\n/).filter(Boolean), H = decouper(l[0]), k = H.indexOf('COMM')
      for (const x of l.slice(1)) { const v = decouper(x); if (actuel[v[k]]) lignes.push(Object.fromEntries(H.map((h, i) => [h, v[i] ?? '']))) }
    }
    if (ouvert) { edition = mois; return lignes }
    d.setUTCDate(1)
  }
  throw new Error('Aucune édition ouverte')
}

const n = (x) => Number(x) || 0
const vrai = (x) => x === 'true' || x === '1'
const pl = (k, un, des) => `${k} ${k > 1 ? des : un}`
const USAGES = { 2: 'hôtel', 3: 'bureaux', 4: 'commerce ou services', 6: 'industrie', 7: 'bâtiment agricole', 8: 'entrepôt', 9: 'équipement public ou collectif' }
function objet(f, x) {
  if (f === 'amenager') return "Aménagement d'un terrain"
  if (f === 'demolir') return 'Démolition'
  const s = []
  const nature = { 1: 'Construction neuve', 2: "Transformation d'un bâtiment", 3: 'Transformation avec extension', 4: 'Transformation avec réduction de surface', 5: 'Extension', 6: 'Réduction de surface' }[x.NATURE_PROJET_COMPLETEE] ?? { 1: 'Construction neuve', 2: 'Travaux sur une construction existante' }[x.NATURE_PROJET_DECLAREE] ?? 'Travaux'
  s.push(nature)
  if (f === 'logements') { const l = n(x.NB_LGT_TOT_CREES); if (l) s.push(pl(l, 'logement', 'logements')) } else if (USAGES[x.DESTINATION_PRINCIPALE]) s.push(USAGES[x.DESTINATION_PRINCIPALE])
  const m2 = n(x.SURF_HAB_CREEE) + n(x.SURF_LOC_CREEE)
  if (m2) s.push(`${m2} m² créés`)
  for (const [k, t] of [['I_PISCINE', 'piscine'], ['I_GARAGE', 'garage'], ['I_VERANDA', 'véranda'], ['I_ABRI_JARDIN', 'abri de jardin']]) if (vrai(x[k])) s.push(t)
  return s.join(', ')
}
const ETATS = { 2: 'autorise', 4: 'annule', 5: 'commence', 6: 'termine' }
const dossiers = {}
for (const [f, id] of Object.entries(FICHIERS)) {
  const l = await lire(id)
  console.log(f, edition, l.length, 'lignes')
  for (const x of l) {
    const code = actuel[x.COMM], num = x.NUM_DAU || x.NUM_PA || x.NUM_PD, type = { amenager: 'PA', demolir: 'PD' }[f] ?? x.TYPE_DAU
    const etat = ETATS[x.ETAT_DAU || x.ETAT_PA || x.ETAT_PD]
    if (!code || !num || !etat) { console.log('Ignoré', f, x.COMM, num, x.ETAT_DAU || x.ETAT_PA || x.ETAT_PD); continue }
    const refs = []
    for (let i = 1; i <= 25; i++) {
      const s = (x[`SEC_CADASTRE${i}`] ?? '').toUpperCase().replace(/\s/g, ''), k = (x[`NUM_CADASTRE${i}`] ?? '').replace(/\s/g, '')
      if (s || k) refs.push([s, k])
    }
    const cle = type + num, deja = (dossiers[code] ??= new Map()).get(cle)
    // Un projet mixte figure dans deux fichiers : on garde une seule ligne avec les deux objets.
    if (deja) { const o = objet(f, x); if (!deja.o.includes(o)) deja.o += ' ; ' + o; continue }
    const date = (y) => (/^\d{4}-\d\d-\d\d/.test(y ?? '') ? y.slice(0, 10) : '')
    dossiers[code].set(cle, { n: num, t: type, e: etat, d: [date(x.DATE_REELLE_AUTORISATION), date(x.DATE_REELLE_DOC), date(x.DATE_REELLE_DAACT)], o: objet(f, x), refs, ancien: x.COMM, a: [x.ADR_NUM_TER, x.ADR_LIBVOIE_TER].filter(Boolean).join(' ') || x.ADR_LIEUDIT_TER || '' })
  }
}

/* Parcelles : celles d'aujourd'hui, et le dessin des anciennes pour suivre les divisions */
const dedans = (x, y, a) => { let d = false; for (let i = 0, j = a.length - 1; i < a.length; j = i++) { const [xi, yi] = a[i], [xj, yj] = a[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) d = !d } return d }
const polys = (g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates)
const contient = (g, x, y) => polys(g).some((p) => dedans(x, y, p[0]) && !p.slice(1).some((t) => dedans(x, y, t)))
const cadre = (g) => { const P = polys(g).flatMap((p) => p[0]), X = P.map((p) => p[0]), Y = P.map((p) => p[1]); return [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)] }
async function parcelles(date, code) {
  const t = await prendre(`https://cadastre.data.gouv.fr/data/etalab-cadastre/${date}/geojson/communes/${code.slice(0, 2)}/${code}/cadastre-${code}-parcelles.json.gz`)
  return t && new Map(JSON.parse(t).features.map((f) => [(f.properties.id ?? f.id).slice(5), { g: f.geometry, b: cadre(f.geometry) }]))
}
const ANCIENS = ['2017-07-06', '2018-06-29', '2019-07-01', '2020-07-01', '2021-07-01', '2022-07-01', '2023-07-01', '2024-07-01', '2025-04-01', '2025-12-01', '2026-06-01']
/** Parcelles actuelles couvrant au moins 5 % de l'ancienne. */
function heritieres(vieux, neuves) {
  const [x0, y0, x1, y1] = vieux.b, K = 24, compte = {}
  let total = 0
  const proches = [...neuves].filter(([, p]) => p.b[0] < x1 && p.b[2] > x0 && p.b[1] < y1 && p.b[3] > y0)
  for (let i = 0; i < K; i++) for (let j = 0; j < K; j++) {
    const x = x0 + ((i + 0.5) * (x1 - x0)) / K, y = y0 + ((j + 0.5) * (y1 - y0)) / K
    if (!contient(vieux.g, x, y)) continue
    total++
    const t = proches.find(([, p]) => contient(p.g, x, y))
    if (t) compte[t[0]] = (compte[t[0]] ?? 0) + 1
  }
  return Object.entries(compte).filter(([, k]) => k >= total * 0.05).map(([id]) => id)
}

/* Secours : la parcelle de l'adresse du dossier, si le numéro cadastral ne mène nulle part */
const ABREGE = { rte: 'route', av: 'avenue', ave: 'avenue', avenu: 'avenue', che: 'chemin', chem: 'chemin', r: 'rue', all: 'allee', imp: 'impasse', pl: 'place', sq: 'square', bd: 'boulevard', bld: 'boulevard', res: 'residence', st: 'saint', ste: 'sainte', gal: 'general', mal: 'marechal' }
const VIDES = new Set(['de', 'du', 'des', 'la', 'le', 'les', 'd', 'l', 'a', 'au', 'aux', 'et', '0'])
const cleAdresse = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().split(/[^a-z0-9]+/).map((m) => ABREGE[m] ?? m).filter((m) => m && !VIDES.has(m)).join(' ')

mkdirSync('v1/permis', { recursive: true })
const bilan = { dossiers: 0, direct: 0, suivies: 0, perdues: 0, sansRef: 0, parAdresse: 0, sansParcelle: 0 }
await ensemble(communes, 6, async (c) => { try {
  const neuves = await parcelles('latest', c.code), vieilles = []
  const ds = [...(dossiers[c.code]?.values() ?? [])], cache = new Map()
  let dates = [...ANCIENS]
  async function suivre(id) {
    if (cache.has(id)) return cache.get(id)
    let r = []
    for (let i = 0; i < ANCIENS.length; i++) {
      if (i >= vieilles.length) vieilles.push(await parcelles(dates[i], c.code))
      const v = vieilles[i]?.get(id)
      if (v) { r = heritieres(v, neuves); break }
    }
    cache.set(id, r)
    return r
  }
  const parAdresse = new Map(JSON.parse(readFileSync(`v1/cadastre/${c.code}.json`, 'utf8')).voies.flatMap(([v, l]) => l.map(([k, ids]) => [cleAdresse(`${k} ${v}`), ids])))
  const permis = []
  for (const { refs, ancien, ...d } of ds) {
    const p = new Set(), x = [] // p : parcelles actuelles ; x : anciens numéros
    if (!refs.length) bilan.sansRef++
    const ici = (/^[1-9]/.test(d.a) && parAdresse.get(cleAdresse(d.a))) || []
    for (const [s, brut] of refs) {
      const k = brut.replace(/[A-Z]$/i, '') // « 66P », « 952a » : une partie de la parcelle
      if (!/^[A-Z0-9]{1,2}$/.test(s) || !/^\d{1,4}$/.test(k) || !Number(k)) { bilan.perdues++; if (s + k) x.push([`${s} ${k}`.trim(), []]); continue }
      const fin = s.padStart(2, '0') + k.padStart(4, '0'), ids = [...new Set([ancien !== c.code ? ancien.slice(2) : '000', '000'])].map((z) => z + fin)
      const id = ids.find((i) => neuves.has(i))
      if (id) { p.add(id); bilan.direct++; continue }
      let h = []
      for (const i of ids) if ((h = await suivre(i)).length) break
      bilan[h.length ? 'suivies' : 'perdues']++
      // Ancienne parcelle divisée : l'adresse désigne souvent le bon morceau. Un aménagement, lui, les concerne tous.
      const vise = d.t === 'PA' ? [] : h.filter((i) => ici.includes(i))
      x.push([`${s.replace(/^0/, '')} ${Number(k)}`, (vise.length ? vise : h).filter((i) => !p.has(i))])
    }
    // v : parcelles déduites de l'adresse seulement, donc à vérifier.
    const v = !p.size && !x.some(([, h]) => h.length) ? ici.filter((i) => neuves.has(i)) : []
    if (v.length) bilan.parAdresse++
    else if (!p.size && !x.some(([, h]) => h.length)) bilan.sansParcelle++
    permis.push({ ...d, p: [...p], ...(x.length && { x }), ...(v.length && { v }) })
  }
  permis.sort((a, b) => b.d[0].localeCompare(a.d[0]))
  bilan.dossiers += permis.length
  writeFileSync(`v1/permis/${c.code}.json`, JSON.stringify({ edition, permis }))
  console.log(c.code, c.nom, permis.length, 'dossiers', vieilles.map((v) => (v ? 1 : 0)).join(''))
} catch (e) { console.log('ECHEC', c.nom, e.message.slice(0, 160)) } })
console.log('@ BILAN', JSON.stringify(bilan))
