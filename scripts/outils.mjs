import { readFileSync, writeFileSync } from 'node:fs'
export const DEPARTEMENTS = JSON.parse(readFileSync('zone.json', 'utf8')).departements
export const lireJson = (f) => JSON.parse(readFileSync(f, 'utf8'))
export const ecrireJson = (f, x) => writeFileSync(f, JSON.stringify(x) + '\n')
export const communesDe = () => lireJson('sources/communes.json').communes
/** Traite la liste à plusieurs, sans arrêter tout le monde pour une erreur. */
export async function ensemble(liste, n, f) {
  const file = [...liste]
  await Promise.all(Array.from({ length: n }, async () => { for (let x; (x = file.shift()) !== undefined; ) await f(x) }))
}
export const km = (a, b) => { const r = Math.PI / 180, x = (b.lon - a.lon) * r * Math.cos(((a.lat + b.lat) / 2) * r), y = (b.lat - a.lat) * r; return 6371 * Math.hypot(x, y) }
/** Carré d'environ 37 km sur 33 km. L'appli calcule la même chose (src/donnees.ts). */
export const zoneDe = (lon, lat) => `${Math.floor(lon / 0.5)}_${Math.floor(lat / 0.3)}`
export const cadre = (l, marge) => { const X = l.map((c) => c.lon), Y = l.map((c) => c.lat); return [Math.min(...X) - marge, Math.min(...Y) - marge, Math.max(...X) + marge, Math.max(...Y) + marge] }
/** Un cadre par département : un seul engloberait tout ce qui les sépare. */
export const cadres = (l, marge) => [...new Set(l.map((c) => c.code.slice(0, 2)))].map((d) => cadre(l.filter((c) => c.code.startsWith(d)), marge))
/** Recherche rapide de la commune la plus proche. */
export function chercheur(communes) {
  const g = new Map(), k = (x, y) => x + ',' + y, i = (v) => Math.floor(v * 10)
  for (const c of communes) { const q = k(i(c.lon), i(c.lat)); if (!g.has(q)) g.set(q, []); g.get(q).push(c) }
  return (p) => { let m = [Infinity, null]; for (let x = i(p.lon) - 2; x <= i(p.lon) + 2; x++) for (let y = i(p.lat) - 1; y <= i(p.lat) + 1; y++) for (const c of g.get(k(x, y)) ?? []) { const d = km(p, c); if (d < m[0]) m = [d, c] } return m }
}
