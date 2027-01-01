// Fabrique v1/relais.json : consignes et points relais colis recensés dans OpenStreetMap (ODbL).
// Les transporteurs ne publient pas leur liste : celle-ci est partielle, et l'appli le dit.
import { existsSync } from 'node:fs'
import { cadres, chercheur, communesDe, ecrireJson, lireJson } from './outils.mjs'

const communes = communesDe(), proche = chercheur(communes), ZONES = cadres(communes, 0.08).map(([o, s, e, n]) => `(${s.toFixed(3)},${o.toFixed(3)},${n.toFixed(3)},${e.toFixed(3)})`)
const MARQUES = [[/vinted/i, 'Vinted Go'], [/mondial ?relay|inpost/i, 'Mondial Relay'], [/relais ?colis/i, 'Relais Colis'], [/amazon/i, 'Amazon Locker'], [/pick ?up|chronopost|\bdpd\b/i, 'Pickup'], [/colis ?priv[ée]/i, 'Colis Privé'], [/\bups\b/i, 'UPS'], [/\bdhl\b/i, 'DHL'], [/\bgls\b/i, 'GLS'], [/fedex/i, 'FedEx'], [/shop2shop/i, 'Pickup'], [/la ?poste|colissimo/i, 'La Poste']]
const requete = (zone) => `[out:json][timeout:170];(nwr["amenity"="parcel_locker"]${zone};nwr["vending"~"parcel"]${zone};nwr["amenity"="product_pickup"]${zone};nwr["post_office"="post_partner"]${zone};nwr["post_office:brand"]["amenity"!="post_office"]${zone};nwr["post_office:service_provider"]["amenity"!="post_office"]${zone};nwr["parcel_pickup"]${zone};nwr[~"^(name|brand|operator)$"~"mondial ?relay|vinted ?go|relais ?colis|amazon (hub )?locker|pickup station|relais pickup",i]${zone};);out tags center;`
let recu = new Map()
for (const zone of ZONES) {
  let lu
  for (let i = 0; i < 6 && !lu; i++) {
    const u = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'][i % 2]
    try {
      const r = await fetch(u, { method: 'POST', body: 'data=' + encodeURIComponent(requete(zone)), signal: AbortSignal.timeout(200000), headers: { 'user-agent': 'mairia-donnees (+https://github.com/geny-agencement/mairia-donnees)', 'content-type': 'application/x-www-form-urlencoded' } })
      if (r.ok) lu = JSON.parse(await r.text()).elements; else console.log(u, r.status)
    } catch (x) { console.log(u, x.message) }
    if (!lu) await new Promise((f) => setTimeout(f, 30000))
  }
  if (!lu) { recu = null; break }
  for (const x of lu) recu.set(x.type + x.id, x)
}
recu &&= [...recu.values()]
if (!recu) { console.log('@ ECHEC OpenStreetMap ne répond pas : la liste précédente reste en ligne'); process.exit(1) }
const inconnus = {}
const points = recu.flatMap(({ type, id, lat, lon, center, tags: t }) => {
  if (/^(private|no)$/.test(t.access ?? '') || Object.keys(t).some((k) => /^(disused|abandoned|removed):/.test(k))) return []
  const p = { lat: lat ?? center?.lat, lon: lon ?? center?.lon }, [km, c] = proche(p)
  if (!c || km > 8) return []
  const texte = [t.brand, t.operator, t.network, t.name, t['post_office:brand'], t['post_office:service_provider'], t['parcel_pickup:brand'], t.parcel_pickup].filter(Boolean).join(' ; ')
  const m = [...new Set(MARQUES.filter(([r]) => r.test(texte)).map(([, x]) => x))], casier = t.amenity === 'parcel_locker' || /parcel/.test(t.vending ?? '')
  if (!m.length) inconnus[texte || '(rien)'] = (inconnus[texte || '(rien)'] ?? 0) + 1
  // Un relais de La Poste figure déjà, avec ses horaires, dans v1/poste.json.
  if (!casier && (!m.length || (m.length === 1 && m[0] === 'La Poste'))) return []
  const nom = t.name && !MARQUES.some(([r]) => r.test(t.name)) ? t.name.trim() : ''
  return [{ i: type[0] + id, g: casier ? 'casier' : 'relais', m, n: nom, a: [t['addr:housenumber'], t['addr:street']].filter(Boolean).join(' '), v: t['addr:city'] ?? (km < 2.5 ? c.nom : ''), c: km < 2.5 ? c.code : '', p: [+p.lon.toFixed(5), +p.lat.toFixed(5)], h: t.opening_hours === '24/7' ? '24/7' : '' }]
}).map((x) => Object.fromEntries(Object.entries(x).filter(([, v]) => v !== ''))).sort((a, b) => a.i.localeCompare(b.i))
const compte = {}
for (const x of points) for (const m of x.m.length ? x.m : ['?']) compte[`${m} ${x.g}`] = (compte[`${m} ${x.g}`] ?? 0) + 1
console.log('@ Relais', points.length, JSON.stringify(compte)); console.log('@ Sans marque', JSON.stringify(inconnus).slice(0, 900)); console.log('@ Avec commune', points.filter((x) => x.c).length, 'avec adresse', points.filter((x) => x.a).length, '24/7', points.filter((x) => x.h).length)
const avant = existsSync('v1/relais.json') ? lireJson('v1/relais.json').points.length : 0
if (points.length < 20 || points.length < avant * 0.7) { console.log('@ ECHEC', points.length, 'points contre', avant); process.exit(1) }
ecrireJson('v1/relais.json', { date: new Date().toISOString().slice(0, 10), points })
