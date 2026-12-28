// Fabrique v1/cadastre/<code>.json (adresses, parcelles, surfaces) et sources/urbanisme.json (documents d'urbanisme).
// Sources, Licence Ouverte : Base Adresse Nationale, cadastre (DGFiP, Etalab), Géoportail de l'urbanisme (API Carto IGN).
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { ensemble } from './outils.mjs'

const { communes } = JSON.parse(readFileSync('sources/communes.json', 'utf8'))
const pause = (ms) => new Promise((r) => setTimeout(r, ms))
async function prendre(url, essais = 4) {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(120000), headers: { 'user-agent': 'mairia-donnees' } })
      if (!r.ok) throw new Error(`${r.status} ${(await r.text()).slice(0, 160)}`)
      return Buffer.from(await r.arrayBuffer())
    } catch (e) { if (i >= essais) throw new Error(`${url} : ${e.message}`); await pause(i * 2000) }
  }
}
const texte = async (u) => { const b = await prendre(u); return (b[0] === 0x1f && b[1] === 0x8b ? gunzipSync(b) : b).toString('utf8') }
const json = async (u) => JSON.parse(await texte(u))

/* Adresses par commune */
const voulus = new Set(communes.map((c) => c.code)), adresses = {}
for (const d of new Set(communes.map((c) => c.code.slice(0, 2)))) {
  const l = (await texte(`https://adresse.data.gouv.fr/data/ban/adresses/latest/csv/adresses-${d}.csv.gz`)).split('\n')
  const H = l[0].trim().split(';'), k = Object.fromEntries(H.map((h, i) => [h, i]))
  console.log(d, l.length, H.join(','))
  for (const x of l.slice(1)) {
    const v = x.trim().split(';')
    if (!voulus.has(v[k.code_insee]) || !v[k.numero] || v[k.numero] === '0' || +v[k.numero] >= 5000) continue
    ;(adresses[v[k.code_insee]] ??= []).push({ n: v[k.numero] + (v[k.rep] ? ' ' + v[k.rep] : ''), voie: v[k.nom_voie], lon: +v[k.lon], lat: +v[k.lat], cad: (v[k.cad_parcelles] ?? '').split('|').filter(Boolean) })
  }
}

const dansAnneau = (x, y, a) => { let d = false; for (let i = 0, j = a.length - 1; i < a.length; j = i++) { const [xi, yi] = a[i], [xj, yj] = a[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) d = !d } return d }
/** Distance en mètres d'un point au bord d'un anneau. */
function distance(x, y, a) {
  const kx = 111320 * Math.cos((y * Math.PI) / 180), ky = 111320
  let m = Infinity
  for (let i = 1; i < a.length; i++) {
    const ax = (a[i - 1][0] - x) * kx, ay = (a[i - 1][1] - y) * ky, bx = (a[i][0] - x) * kx, by = (a[i][1] - y) * ky
    const dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy || 1)))
    m = Math.min(m, Math.hypot(ax + t * dx, ay + t * dy))
  }
  return m
}
const PROCHE = 20 // mètres
const PAS = 0.002
mkdirSync('v1/cadastre', { recursive: true })
const documents = {}
let total = 0, sans = 0
const rates = []
await ensemble(communes, 6, async (c) => { try {
  const dep = c.code.slice(0, 2)
  const { features } = await json(`https://cadastre.data.gouv.fr/data/etalab-cadastre/latest/geojson/communes/${dep}/${c.code}/cadastre-${c.code}-parcelles.json.gz`)
  const surface = new Map(), grille = new Map()
  for (const f of features) {
    const id = f.properties.id ?? f.id
    surface.set(id, f.properties.contenance ?? 0)
    for (const poly of f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates) {
      const xs = poly[0].map((p) => p[0]), ys = poly[0].map((p) => p[1])
      const p = { id, poly }
      for (let i = Math.floor(Math.min(...xs) / PAS); i <= Math.floor(Math.max(...xs) / PAS); i++) for (let j = Math.floor(Math.min(...ys) / PAS); j <= Math.floor(Math.max(...ys) / PAS); j++) { const q = i + ',' + j; if (!grille.has(q)) grille.set(q, []); grille.get(q).push(p) }
    }
  }
  const voies = new Map(), utiles = {}
  let manque = 0, declarees = 0, trouvees = 0, proches = 0
  for (const a of adresses[c.code] ?? []) {
    let sur = 0 // 0 déclarée par la commune, 1 sous le point de l'adresse, 2 la plus proche
    let ids = [...new Set(a.cad)].filter((x) => surface.has(x))
    if (ids.length) declarees++
    else {
      const p = (grille.get(Math.floor(a.lon / PAS) + ',' + Math.floor(a.lat / PAS)) ?? []).find((p) => dansAnneau(a.lon, a.lat, p.poly[0]) && !p.poly.slice(1).some((t) => dansAnneau(a.lon, a.lat, t)))
      if (p) { ids = [p.id]; sur = 1; trouvees++ } else {
        let m = PROCHE, id = ''
        const gi = Math.floor(a.lon / PAS), gj = Math.floor(a.lat / PAS), vu = new Set()
        for (let i = gi - 1; i <= gi + 1; i++) for (let j = gj - 1; j <= gj + 1; j++) for (const q of grille.get(i + ',' + j) ?? []) if (!vu.has(q)) { vu.add(q); const d = distance(a.lon, a.lat, q.poly[0]); if (d < m) { m = d; id = q.id } }
        if (id) { ids = [id]; sur = 2; proches++ } else manque++
      }
    }
    for (const i of ids) utiles[i.slice(5)] = surface.get(i)
    if (!voies.has(a.voie)) voies.set(a.voie, [])
    voies.get(a.voie).push([a.n, ids.map((i) => i.slice(5)), sur])
  }
  const tri = (a, b) => parseInt(a[0]) - parseInt(b[0]) || a[0].localeCompare(b[0], 'fr')
  const V = [...voies].sort((a, b) => a[0].localeCompare(b[0], 'fr')).map(([v, l]) => [v, l.sort(tri)])
  writeFileSync(`v1/cadastre/${c.code}.json`, JSON.stringify({ parcelles: surface.size, voies: V, surfaces: utiles }))
  const n = adresses[c.code]?.length ?? 0; total += n; sans += manque

  const geom = encodeURIComponent(JSON.stringify({ type: 'Point', coordinates: [c.lon, c.lat] }))
  let doc = null, mun = null
  try { doc = await json(`https://apicarto.ign.fr/api/gpu/document?geom=${geom}`) } catch (e) { console.log('  document', c.nom, e.message.slice(0, 160)) }
  try { mun = await json(`https://apicarto.ign.fr/api/gpu/municipality?insee=${c.code}`) } catch (e) { console.log('  municipality', c.nom, e.message.slice(0, 160)) }
  const D = (doc?.features ?? []).map((f) => f.properties)
  documents[c.code] = { rnu: !!mun?.features?.[0]?.properties?.is_rnu, docs: D.map((d) => ({ id: d.gpu_doc_id ?? d.id, type: d.du_type, nom: d.grid_title ?? d.name, partition: d.partition })) }
  console.log(`${c.nom} : ${n} adresses (${declarees} déclarées, ${trouvees} par position, ${proches} proches, ${manque} sans), ${surface.size} parcelles, ${D.map((d) => d.du_type + ' ' + d.partition).join(' / ') || 'aucun document'}${documents[c.code].rnu ? ' RNU' : ''}`)
  await pause(250)
} catch (e) { rates.push(c.nom); console.log('ECHEC', c.nom, e.message.slice(0, 160)) } })
writeFileSync('sources/urbanisme.json', JSON.stringify({ date: new Date().toISOString().slice(0, 10), communes: documents }) + '\n')
console.log('@ Cadastre : communes ratées', rates.length, rates.join(', '))
console.log('@ TOTAL', total, 'sans parcelle', sans)
