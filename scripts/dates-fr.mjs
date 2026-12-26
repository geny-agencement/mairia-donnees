// Dates écrites en français et classement par mots-clés. Sans dépendance, pour être testé.
const MOIS = { janvier: 1, janv: 1, fevrier: 2, fevr: 2, fev: 2, mars: 3, avril: 4, avr: 4, mai: 5, juin: 6, juillet: 7, juil: 7, aout: 8, septembre: 9, sept: 9, octobre: 10, oct: 10, novembre: 11, nov: 11, decembre: 12, dec: 12 }
const M = Object.keys(MOIS).sort((a, b) => b.length - a.length).join('|')
const plat = (s) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().replace(/œ/g, 'oe').replace(/[’']/g, "'").replace(/\s+/g, ' ')
const iso = (a, m, j) => { const d = new Date(Date.UTC(a, m - 1, j)); return d.getUTCMonth() === m - 1 && d.getUTCDate() === +j ? d.toISOString().slice(0, 10) : '' }
const ecart = (a, b) => (Date.parse(b) - Date.parse(a)) / 864e5

/** Première date d'un texte. Sans année : `futur` choisit la prochaine, sinon la plus proche du jour. */
export function analyserDate(texte, jour, futur = false) {
  const t = plat(texte), an = +jour.slice(0, 4)
  const annee = (a) => (a ? (+a < 100 ? 2000 + +a : +a) : 0)
  const deviner = (m, j) => {
    const l = [an - 1, an, an + 1].map((a) => iso(a, m, j)).filter(Boolean)
    // Un agenda peut encore montrer un événement passé depuis peu : on ne le reporte pas d'un an.
    // Trop loin sans année écrite, c'est presque toujours une page de l'an dernier.
    if (futur) { const d = l.find((x) => ecart(jour, x) >= -60) ?? ''; return d && ecart(jour, d) > 150 ? '' : d }
    return l.sort((a, b) => Math.abs(ecart(jour, a)) - Math.abs(ecart(jour, b)))[0] ?? ''
  }
  const finir = (debut, fin, reste) => (debut ? { debut, fin: fin && fin > debut ? fin : '', heure: heure(reste) } : null)
  const cherche = []
  let m
  const J = '(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lun|mar|mer|jeu|ven|sam|dim)?\\.?,? ?'
  // du 10 (janvier) (2027) au 12 janvier 2027
  if ((m = t.match(new RegExp(`(?:du |de |^|\\b)${J}(\\d{1,2})(?:er)? ?(${M})?\\.? ?(20\\d\\d)? ?(?:au|et|-|–|&|a) ?(?:le )?${J}(\\d{1,2})(?:er)? (${M})\\b\\.? ?(20\\d\\d)?`)))) {
    const mf = MOIS[m[5]], md = m[2] ? MOIS[m[2]] : mf
    const fin = m[6] ? iso(annee(m[6]), mf, m[4]) : deviner(mf, m[4])
    const af = +fin.slice(0, 4)
    const debut = fin && iso(m[3] ? annee(m[3]) : md > mf ? af - 1 : af, md, m[1])
    if (debut && ecart(debut, fin) >= 0 && ecart(debut, fin) < 370) cherche.push([m.index, () => finir(debut, fin, t.slice(m.index))])
  }
  const s = t.match(new RegExp(`(?<![\\d/])(\\d{1,2})(?:er)? ?(${M})\\b\\.?(?: ?(20\\d\\d))?`))
  const jusqu = t.match(new RegExp(`jusqu'? ?au ${J}(\\d{1,2})(?:er)? (${M})\\b\\.?(?: ?(20\\d\\d))?`))
  if (futur && jusqu) cherche.push([jusqu.index, () => { const fin = jusqu[3] ? iso(annee(jusqu[3]), MOIS[jusqu[2]], jusqu[1]) : deviner(MOIS[jusqu[2]], jusqu[1]); return fin > jour ? { debut: jour, fin, heure: '' } : null }])
  if (s) cherche.push([s.index, () => finir(s[3] ? iso(annee(s[3]), MOIS[s[2]], s[1]) : deviner(MOIS[s[2]], s[1]), '', t.slice(s.index))])
  const n = t.match(/(?<![\d/.])(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d|\d\d)(?![\d/])(?: ?(?:au|-|–) ?(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d|\d\d))?/)
  if (n && +n[2] <= 12) cherche.push([n.index, () => finir(iso(annee(n[3]), n[2], n[1]), n[4] ? iso(annee(n[6]), n[5], n[4]) : '', t.slice(n.index))])
  for (const [, f] of cherche.sort((a, b) => a[0] - b[0])) { const r = f(); if (r) return r }
  return null
}
function heure(t) {
  const m = t.slice(0, 160).match(/\b([01]?\d|2[0-3]) ?(?:h|:|heures?) ?([0-5]\d)?\b/)
  return m ? m[1].padStart(2, '0') + ':' + (m[2] ?? '00') : ''
}

export const propreTitre = (s) => {
  let t = s.replace(/[\p{Extended_Pictographic}\u{FE0F}\u{200B}-\u{200D}]/gu, '').replace(/\s+/g, ' ').replace(/^[\s:;,.|–-]+|[\s:;,|–-]+$/g, '').trim()
  // Date recopiée derrière ou devant le titre : « Bal country17 janvier 2027 - 14h00 », « 31.01.27 : grand loto ».
  t = t.replace(/^permalien vers /i, '').replace(/\*\*/g, '').replace(/,? le \d{1,2}\/\d{1,2}\/20\d\d$/i, '').replace(/^\[[^\]]{3,20}\] ?/, '').replace(/(\S*\D)? ?\d{1,2}(?:er)? ?(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre) 20\d\d(?: ?[-–à] ?\d{1,2} ?h ?\d{0,2})?$/i, (m, avant) => (!avant?.trim() || /^(du|le|au|et|dès|avant|depuis|compter|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)$/i.test(avant.trim()) ? m : avant))
  t = t.replace(/(?:(?<=[^\d\s/]) ?|(?<=\d) )\d{1,2}\/\d{1,2}\/20\d\d$/, (m, i, tout) => (/\b(du|le|au|dès)$/i.test(tout.slice(0, i)) ? m : '')).replace(/^\d{1,2}[./]\d{1,2}[./]\d{2,4} ?[:–-] ?/, '').trim()
  // Titre tout en capitales : on le rend lisible.
  if (t.length > 8 && t === t.toUpperCase() && /[A-Z]{4}/.test(t)) t = t.charAt(0) + t.slice(1).toLowerCase()
  return t.length > 120 ? t.slice(0, 117).replace(/\s+\S*$/, '') + '…' : t
}
/** Un titre réduit à une date ou à une formule ne dit rien. */
export const titreVide = (s) => plat(s).replace(new RegExp(`\\b(${M}|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|jusqu|du|au|le|a partir|aujourd'hui|demain|ne manquez pas|a venir|a la une|\\d+ evenements?|\\d+ ?h|min|de|a|et)\\b`, 'g'), '').replace(/[^a-z]/g, '').length < 3
export const cleTitre = (s) => plat(s).replace(/[^a-z0-9]/g, '')

const EVT = [
  ['mairie', /conseil municipal|reunion (publique|de quartier)|voeux|ceremonie|commemoration/],
  ['brocante', /brocante|vide.?(grenier|maison|dressing)|bourse aux|bourse (de|des)|braderie|puces\b/],
  ['feu', /feux? d'?.?artifice|14 juillet|fete nationale|retraite aux flambeaux|feu de (la )?saint/],
  ['marche', /\bmarches? (de|artisan|gourmand|nocturne|fermier|aux)|salon (des|du) (producteurs|artisans|vins?|gout)/],
  ['sport', /tournoi|\bcourse|trail|randonnee|\brando\b|marche (nordique|gourmande)|cross\b|match|petanque|gala|cyclo|karting|equestre|stage/],
  ['spectacle', /concert|spectacle|theatre|cinema|comedie|musique|danse|choeur|chorale|cirque|festival|expo|salon|humour|opera|bal\b|projection|film|conference|visite/],
  ['fete', /\bfetes?\b(?! mare)|carnaval|loto\b|kermesse|noel|halloween|repas|soiree|nouvel an|banquet|diner|chasse aux oeufs|feu\b|animation|galette|karaoke|belote|jeux?\b|forum des asso/],
]
export const categorieEvenement = (t) => { const p = plat(t); return EVT.find(([, r]) => r.test(p))?.[0] ?? 'autre' }
/** Une annonce datée qui est bien une sortie, et pas une fermeture ou une date limite. */
export const estEvenement = (t) => { const p = plat(t); return !/ferme|fermeture|avant le|jusqu'au|inscription|date limite|travaux|coupure|collecte|dechet|horaires|enquete publique|decalage|report/.test(p) && (categorieEvenement(t) !== 'autre' || /ceremonie|commemoration|reunion publique|rencontre|atelier|don du sang|portes ouvertes/.test(p)) }
export function categorieActu(t) {
  const p = plat(t)
  if (/travaux|circulation|coupure|chantier|elagage|voirie|stationnement|deviation|route barree|\brd ?\d|rn ?\d|fibre|interruption|plantation/.test(p)) return 'travaux'
  if (/ecole|scolaire|cantine|garderie|periscolaire|creche|centre de loisirs|accueil de loisirs|\bapc\b|college|lycee|menus?\b|enfance|jeunes/.test(p)) return 'ecole'
  if (/collecte|dechet|tri\b|sictom|poubelle|encombrant|ordures|sapins?\b|compost/.test(p)) return 'dechets'
  if (/alerte|vigilance|secheresse|catastrophe|canicule|risque|incendie|inondation|arnaque|cambriol/.test(p)) return 'alerte'
  if (/conseil municipal|deliberation|compte rendu|proces verbal|enquete publique|\bplu\b|election|recensement/.test(p)) return 'mairie'
  return 'vie'
}
