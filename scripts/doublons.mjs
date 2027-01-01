// Une seule fiche par commerce. OpenStreetMap, Sirene, l'ADEME et l'Agence Bio écrivent souvent le même lieu de façons différentes.
// Principe : deux fiches ne sont réunies que si deux indices concordent (nom, métier, lieu, téléphone). Deux succursales restent deux fiches.
const norme = (s) => (s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/œ/gi, 'oe').toLowerCase().replace(/['’]/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim()
const VIDES = new Set('sarl eurl sas sasu sa snc earl gaec scea ets ste etablissement etablissements entreprise societe la le les l de du des d et au aux a en un une bio chez'.split(' '))
const METIERS = new Set('restaurant resto bar cafe brasserie pizzeria auberge creperie bistrot boulangerie patisserie boulanger patissier artisan boucherie charcuterie traiteur epicerie alimentation supermarche superette coiffure coiffeur salon institut esthetique beaute garage automobile automobiles auto pharmacie fleuriste fleurs tabac presse loto pmu optique opticien pressing laverie caviste cave boutique magasin ferme hotel snack kebab pizza construction batiment renovation renov menuiserie menuisier peinture electricite electricien couverture couvreur charpente plomberie plombier chauffage chauffagiste maconnerie macon isolation carrelage clim climatisation platrerie serrurerie paysage paysagiste jardin jardinage espaces verts carrosserie mecanique depannage service services maison market drive centre center delice delices saveur saveurs vetement vetements viande viandes pain pains super hyper barber shop phone coiff pare brise bike literie galerie fast food tasty croc concept asie oriental orient sante quai plateau lounge chaussures sushi tacos burger glass developpement holding immo groupe group france'.split(' '))
const mots = (s) => norme((s ?? '').replace(/\b\p{L}(\.\p{L})+\b\.?/gu, (m) => m.replace(/\./g, ''))).split(' ').filter((m) => m && !VIDES.has(m))
const un = (t) => t.replace(/s$/, '')
const tel = (t) => { const c = (t ?? '').split(/[;,/]/)[0].replace(/\D/g, '').replace(/^(00)?33/, '0').replace(/^00/, '0'); return /^0\d{9}$/.test(c) ? c : '' }
const voie = (a) => { const m = norme(a).match(/^(\d+) ?(bis|ter)? (.+)$/); return m ? m[1] + (m[2] ?? '') + ' ' + m[3].split(' ').filter((x) => !VIDES.has(x)).join(' ') : '' }
const km = (a, b) => 111.2 * Math.hypot((a[0] - b[0]) * Math.cos(((a[1] + b[1]) * Math.PI) / 360), a[1] - b[1])
const lettre = (a, b) => { // un même mot à une lettre près : « Crenn » et « Creen », jamais « MJ » et « MC », ni « T1 » et « T2 »
  if (Math.min(a.length, b.length) < 5 || Math.abs(a.length - b.length) > 1 || a[0] !== b[0] || /\d/.test(a + b)) return false
  let i = 0; while (a[i] === b[i] && i < a.length) i++
  return a.slice(i + 1) === b.slice(i + 1) || a.slice(i) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2))
}
const osm = (x) => /^[nwr]\d{1,12}$/.test(x.i)
const RANG = (x) => (x.i[0] === 'a' ? 9 : osm(x) ? 5 : x.i[0] === 'b' ? 4 : x.i[0] === 'r' ? 4 : 1) + ['t', 'u', 'h', 'a'].filter((k) => x[k]).length / 10

/** Rend { l : fiches gardées, retires : [[gardée, retirée, raison]] }. centres : coordonnées des communes, où tombent les fiches sans point précis. */
export function sansDoublons(l, centres) {
  const vague = new Set(centres.map((p) => p.map((v) => (+v).toFixed(4)).join())), cases = new Map()
  const freq = new Map(), N = l.length
  const F = l.map((x, rang) => {
    const commune = norme(x.v), tous = mots(x.n.replace(/\bmac ?donald ?'?s?\b/i, "McDonald's").replace(/\bmc ?do(nald)?\b(?!')/i, "McDonald's")).map(un)
    for (const m of new Set(tous)) freq.set(m, (freq.get(m) ?? 0) + 1)
    return { x, rang, commune, tous, colle: tous.join(''), trie: [...tous].sort().join(' '), m: norme(x.k).split(' ')[0], tel: tel(x.t), voie: voie(x.a), vague: vague.has(x.p.map((v) => (+v).toFixed(4)).join()) }
  })
  // Poids d'un mot : plus il est rare, plus il désigne un commerce précis. Métiers, noms de commune et initiales ne comptent pas.
  for (const f of F) { const c = new Set(f.commune.split(' ').map(un)); f.poids = new Map([...new Set(f.tous)].map((m) => [m, METIERS.has(m) || METIERS.has(m + 's') || c.has(m) || m.length < 3 || /^\d+$/.test(m) ? 0 : Math.log(N / freq.get(m))])) }
  const ordre = [...F].sort((a, b) => RANG(b.x) - RANG(a.x) || a.rang - b.rang), retires = [], morts = new Set()
  const auMemeEndroit = new Map(); for (const f of F) if (f.voie) { const k = f.commune + '|' + f.voie; auMemeEndroit.set(k, (auMemeEndroit.get(k) ?? 0) + 1) }
  const debute = (a, b) => a.tous.length < b.tous.length && a.tous.every((m, i) => m === b.tous[i]) && a.colle.length > 3 && a.tous.some((m) => !METIERS.has(m) && !METIERS.has(m + 's') && m.length > 3)
  const seul = (p, q) => !F.some((f) => f !== q && f !== p && f.commune === p.commune && f.x.k === p.x.k && debute(p, f))
  const raison = (a, b) => {
    const A = a.x, B = b.x
    if (A.g !== B.g || /^(Marché|Déchèterie)$/.test(A.k) || B.k === 'Marché') return ''
    const d = km(A.p, B.p), flou = a.vague || b.vague, commune = a.commune && a.commune === b.commune, adresse = commune && !!a.voie && a.voie === b.voie
    const metier = a.m === b.m, famille = metier || A.g === 'restaurant', registres = !osm(A) && !osm(B)
    const commun = Math.max(0, ...[...a.poids].map(([m, w]) => (b.poids.has(m) ? w : 0)))
    const pareil = a.colle.length > 2 && (a.trie === b.trie || a.colle === b.colle || (a.tous.length === b.tous.length && a.tous.filter((m, i) => m !== b.tous[i]).length === 1 && a.tous.every((m, i) => m === b.tous[i] || (a.poids.get(m) && lettre(m, b.tous[i])))))
    if (a.tel && a.tel === b.tel && A.k !== 'Laverie' && (d < 0.3 || flou) && (pareil || commun > 6.5)) return 'téléphone'
    // Deux adresses ou deux numéros différents : deux succursales.
    if (flou && a.voie && b.voie && a.voie !== b.voie) return ''
    if (a.tel && b.tel && a.tel !== b.tel) return ''
    if (pareil && famille && (adresse || d < 0.1 || (flou && commune))) return 'nom'
    if (registres && A.g === 'artisans') return ''
    if (!metier && !(A.g === 'restaurant' && (adresse || d < 0.05) && !flou)) return ''
    const [p, q] = a.tous.length <= b.tous.length ? [a, b] : [b, a], poids = Math.max(0, ...p.poids.values()), suite = debute(p, q)
    if (poids > 8 && (!registres || adresse || suite) && [...p.poids].every(([m, w]) => (!w && !/\d/.test(m)) || q.poids.has(m)) && (adresse || (osm(A) && osm(B) ? d < 0.05 : d < 0.15 || (flou && commune)))) return 'nom court'
    if (suite && seul(p, q) && A.k === B.k && osm(A) !== osm(B) && (adresse || d < 0.15 || (flou && commune))) return 'début du nom'
    if (adresse && A.k === B.k && /^(Boulangerie|Pharmacie|Restaurant|Bar)$/.test(A.k) && osm(A) !== osm(B) && auMemeEndroit.get(a.commune + '|' + a.voie) === 2) return 'adresse'
    return ''
  }
  for (const f of ordre) for (const k of cle(f)) { if (!cases.has(k)) cases.set(k, []); cases.get(k).push(f) }
  function cle(f) { const r = []; if (f.commune) r.push(f.x.g + f.commune); r.push(f.x.g + Math.round(f.x.p[0] * 100) + '_' + Math.round(f.x.p[1] * 100)); return r }
  for (const c of cases.values()) for (let i = 0; i < c.length; i++) {
    if (morts.has(c[i])) continue
    for (let j = i + 1; j < c.length; j++) {
      const a = c[i], b = c[j]; if (morts.has(b) || a === b) continue
      const r = raison(a, b); if (!r) continue
      morts.add(b); retires.push([a.x, b.x, r])
      // La fiche gardée prend ce qui lui manque.
      for (const k of ['a', 't', 'u', 'h', 'v']) if (!a.x[k] && b.x[k]) a.x[k] = b.x[k]
      if (a.vague && !b.vague) { a.x.p = b.x.p; a.vague = false }
      a.tel ||= b.tel; a.voie ||= b.voie
    }
  }
  return { l: F.filter((f) => !morts.has(f)).map((f) => f.x), retires }
}
