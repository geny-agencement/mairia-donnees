// Fabrique sources/rubriques.json : pages et documents des sites de mairie, classés par rubrique,
// complétés par des fichiers publics. On garde des liens et des titres, jamais le texte des sites.
import { readFileSync, writeFileSync } from 'node:fs'
import { nettoyer } from './nettoyer.mjs'
import { DEPARTEMENTS } from './outils.mjs'

const AGENT = 'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees ; annuaire de liens vers les sites de mairie)'
const PAGES_MAX = 16, PAUSE = 700
const { communes } = JSON.parse(readFileSync('sources/communes.json', 'utf8'))
const attendre = (ms) => new Promise((r) => setTimeout(r, ms))
const norme = (s) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().replace(/[-'’_]/g, ' ').replace(/\s+/g, ' ').trim()
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', eacute: 'é', egrave: 'è', agrave: 'à', ecirc: 'ê', ccedil: 'ç', rsquo: '’', laquo: '«', raquo: '»', ocirc: 'ô', icirc: 'î', ucirc: 'û', acirc: 'â', ugrave: 'ù', deg: '°', ndash: '–', Eacute: 'É', euml: 'ë', iuml: 'ï', oelig: 'œ', hellip: '…' }
const texteDe = (h) => h.replace(/<[^>]+>/g, ' ').replace(/&#x([0-9a-f]+);/gi, (_, x) => String.fromCodePoint(parseInt(x, 16))).replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&([a-z]+);/gi, (m, e) => ENT[e] ?? m).replace(/\s+/g, ' ').trim()

// Mots-clés par rubrique : le premier motif est le plus précis.
const MOTS = {
  conseil: [/^(le )?conseil municipal$|equipe municipale|vos elus|les elus|elus du conseil|maire et (les |ses )?(elus|adjoints)/, /conseil municipal(?! des (enfants|jeunes))|conseils municipaux|commissions? (municipales|communales)|deliberations?|proces verba|comptes? rendus?/],
  demarches: [/demarches? administratives?|vos demarches|mes demarches|guide des demarches|etat civil|carte.*identite|passeport/, /demarches?|listes? electorales?|elections|recensement/],
  urbanisme: [/^(l )?urbanisme|plan local d urbanisme|\bplui?\b/, /urbanisme|permis de construire|declaration prealable|autorisations? d urba/],
  publications: [/bulletins? municipa|journal municipal|magazine|gazette|petit journal|bulletin d information/, /^publications?$|bulletin|journal de la commune|lettre d information|\bmag\b/],
  intercommunalite: [/^(l )?intercommunalite|communaute de communes|communaute d agglomeration|rambouillet territoires|chartres metropole|portes euroliennes/, /syndicats? intercommuna|intercommuna/],
  ecole: [/^(l |les )?ecoles?\b|groupe scolaire|scolarite|cantine|restaura(nt|tion) scolaire|periscolaire|vie scolaire/, /scolaire|garderie|creche|petite enfance|assistantes? maternelles?|accueil de loisirs|centre de loisirs|enfance|jeunesse/],
  solidarite: [/\bccas\b|\bcias\b|\bcas\b.*social|action sociale|actions sociales|solidarites?|aide a domicile/, /social|seniors?|nos aines|personnes agees/],
  salles: [/salles? (des fetes|polyvalente|communale|municipale)|locations? (de |des )?salles?|salles? (a louer|et materiel)/, /\bsalles?\b/],
  associations: [/^(les |nos )?associations?( (locales|communales|sportives|culturelles|du village|de la commune))?$|annuaire des associations|liste des associations|tissu associatif|vie associative/, /associations?\b|associati(f|ve)s?\b|clubs?\b|sports? (et|&) loisirs|culture (et )?loisirs/],
  randos: [/randonnees?\b|\bbalades?\b|sentiers? (de|du|pedestre|botanique|decouverte)|circuits? (pedestre|de randonnee|de promenade)|chemins de randonnee/, /promenades?\b|sentiers?\b|circuits? touristiques?/],
  transports: [/^(les )?transports?\b|\bbus\b|\bcars?\b (scolaires?|horaires)|transport a la demande|covoiturage/, /transports?|mobilites?|navette/],
  commerces: [/commerces?\b|commercants|artisans|entreprises/, /vie economique|activites? economiques?|producteurs|marche hebdo/],
  decouvrir: [/histoire|patrimoine|decouvrir|tourisme/, /presentation (de la commune|du village)?|randonnees?|la commune en|le village|blason/],
}
const EXCLURE = /arrete|marches? publics?|recrutement|offre d emploi|mentions|cookies|connexion|panier|facebook|instagram|obseques|deces|naissances|mariages|cimetiere|prefector|prefecture/

async function lire(url, ms = 25000) {
  const r = await fetch(url, { redirect: 'follow', signal: AbortSignal.timeout(ms), headers: { 'user-agent': AGENT, accept: 'text/html,*/*' } })
  return { r, type: r.headers.get('content-type') ?? '' }
}
/** robots.txt : règles du groupe * (ou du nôtre). En cas de doute, on s'abstient. */
async function robots(origine) {
  try {
    const { r } = await lire(origine + '/robots.txt', 15000)
    if (r.status === 404 || r.status === 410) return () => true
    if (!r.ok) return () => false
    const t = await r.text()
    if (/<html/i.test(t)) return () => true
    let actif = false, entete = false
    const regles = []
    for (const l of t.split(/\r?\n/)) {
      const m = l.replace(/#.*/, '').match(/^\s*([\w-]+)\s*:\s*(.*?)\s*$/)
      if (!m) continue
      const k = m[1].toLowerCase()
      if (k === 'user-agent') { const c = m[2] === '*' || /mairiabot/i.test(m[2]); actif = entete ? actif || c : c; entete = true } else { entete = false; if (actif && (k === 'disallow' || k === 'allow') && m[2]) regles.push([k === 'allow', m[2]]) }
    }
    const re = (p) => new RegExp('^' + p.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$'))
    return (u) => { const x = new URL(u), c = x.pathname + x.search; const ok = regles.filter(([, p]) => re(p).test(c)).sort((a, b) => b[1].length - a[1].length || b[0] - a[0])[0]; return !ok || ok[0] }
  } catch { return () => false }
}
function liens(html, base) {
  const res = []
  for (const m of html.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/gi)) {
    const h = m[1].match(/href\s*=\s*("([^"]*)"|'([^']*)')/i)
    if (!h) continue
    let u
    try { u = new URL(texteDe(h[2] ?? h[3] ?? ''), base) } catch { continue }
    if (!/^https?:$/.test(u.protocol)) continue
    u.hash = ''
    const titre = m[1].match(/title\s*=\s*"([^"]*)"/i)
    const nom = texteDe(m[2]) || (titre ? texteDe(titre[1]) : '')
    if (nom) res.push({ nom: nom.slice(0, 140), url: u.href })
  }
  return res
}
const memeSite = (a, b) => new URL(a).hostname.replace(/^www\./, '') === new URL(b).hostname.replace(/^www\./, '')
const estDoc = (l) => /\.(pdf|docx?|odt|xlsx?)(\?|$)/i.test(l.url) || /download|telecharg|\/file\/|\/documents?\/.*\d{4}/i.test(l.url) && /pdf|telecharg|\bko\b|\bmo\b/i.test(l.nom)
const propre = (s) => s.replace(/\s*[([]?\s*(pdf|docx?|odt)?\s*[-–,]?\s*[\d.,]+\s*(ko|mo|kb|mb)\s*[)\]]?/gi, '').replace(/\.(pdf|docx?|odt|xlsx?)$/i, '').replace(/^(telecharger|télécharger)\s*(le|la|les)?\s*(fichier|document)?\s*:?\s*/i, '').replace(/_/g, ' ').replace(/\s+/g, ' ').trim()
const annee = (s) => Math.max(0, ...[...s.matchAll(/20[12]\d/g)].map((m) => +m[0]).filter((a) => a <= 2027))

const sortie = {}, bilan = []
async function site(c) {
  const res = {}
  if (!c.site) return res
  let html = '', base = c.site, libre
  try {
    libre = await robots(new URL(c.site).origin)
    if (!libre(c.site)) { bilan.push(`${c.nom} : interdit par robots.txt ou injoignable`); return res }
    const { r } = await lire(c.site)
    base = r.url; html = await r.text()
  } catch (e) { bilan.push(`${c.nom} : injoignable (${e.cause?.code ?? e.name})`); return res }
  const vus = new Map()
  for (const l of liens(html, base)) if (memeSite(l.url, base) && l.nom.length < 70 && !vus.has(l.url)) vus.set(l.url, l)
  const accueil = [...vus.values()].filter((l) => !estDoc(l) && !EXCLURE.test(norme(l.nom)) && new URL(l.url).pathname !== '/' && libre(l.url))
  let pages = 0
  for (const [cle, motifs] of Object.entries(MOTS)) {
    const note = (l) => { const n = norme(l.nom); const i = motifs.findIndex((m) => m.test(n)); return i < 0 ? 9 : i + n.length / 200 }
    const choix = accueil.map((l) => ({ ...l, n: note(l) })).filter((l) => l.n < 9).sort((a, b) => a.n - b.n)
    const gardes = []
    const docs = new Map()
    for (const l of choix) {
      if (gardes.length >= 4) break
      if (gardes.some((g) => norme(g.nom) === norme(l.nom))) continue
      if (pages >= PAGES_MAX * 1.6 || gardes.length >= 3) { continue }
      await attendre(PAUSE); pages++
      try {
        const { r, type } = await lire(l.url)
        if (!r.ok || !/html/.test(type)) continue
        const h = await r.text()
        gardes.push({ nom: propre(l.nom), url: l.url })
        for (const d of liens(h, r.url)) {
          if (!estDoc(d) || vus.has(d.url) || docs.has(d.url) || EXCLURE.test(norme(d.nom))) continue
          const nom = propre(d.nom)
          if (nom.length < 4 || /^(ici|lire|voir|cliquez|telecharg|document|pdf|en savoir)/i.test(norme(nom))) continue
          docs.set(d.url, { nom, url: d.url, a: annee(nom + ' ' + decodeURIComponent(d.url)) })
        }
      } catch { /* page suivante */ }
    }
    const l = [...docs.values()].map((d, i) => ({ ...d, i })).sort((a, b) => b.a - a.a || a.i - b.i).slice(0, 8).map(({ nom, url }) => ({ nom, url }))
    if (gardes.length || l.length) res[cle] = { liens: gardes, docs: l }
  }
  bilan.push(`${c.nom} : ${Object.keys(res).length} rubriques, ${Object.values(res).reduce((n, x) => n + x.docs.length, 0)} documents, ${pages} pages`)
  return res
}

/* Fichiers publics */
const json = async (u) => { for (let i = 0; ; i++) try { const r = await fetch(u, { signal: AbortSignal.timeout(60000) }); if (!r.ok) throw new Error(r.status); return await r.json() } catch (e) { if (i > 2) { console.log('ECHEC', u, e.message); return null } await attendre(2000) } }
const infos = {}
for (const c of communes) infos[c.code] = {}
for (const d of DEPARTEMENTS) for (const x of (await json(`https://geo.api.gouv.fr/departements/${d}/communes?fields=code,epci`)) ?? []) if (infos[x.code]) infos[x.code].epci = x.epci?.nom
const q = encodeURIComponent(`code_departement in (${DEPARTEMENTS.map((d) => `"${d.padStart(3, '0')}"`).join(',')}) and etat="OUVERT"`)
// Sans ordre fixé, des fiches sautent d'une page à l'autre et d'autres reviennent deux fois.
let attendues = 0, lues = new Set()
for (let o = 0; ; o += 100) {
  const x = await json(`https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-annuaire-education/records?where=${q}&limit=100&offset=${o}&order_by=identifiant_de_l_etablissement&select=identifiant_de_l_etablissement,nom_etablissement,type_etablissement,statut_public_prive,adresse_1,code_postal,telephone,mail,web,code_commune,restauration`)
  for (const e of x?.results ?? []) if (/ecole|coll|lyc/i.test(norme(e.type_etablissement ?? '')) && infos[e.code_commune]) (infos[e.code_commune].ecoles ??= []).push({ nom: e.nom_etablissement, type: e.type_etablissement, statut: e.statut_public_prive, adresse: e.adresse_1 ?? '', tel: e.telephone ?? '', mail: e.mail ?? '', site: /^https?:\/\//.test(e.web ?? '') ? e.web : '', cantine: Number(e.restauration) === 1 })
  attendues = x?.total_count ?? attendues
  for (const e of x?.results ?? []) lues.add(e.identifiant_de_l_etablissement)
  if (!x || x.results.length < 100) break
}
console.log('@ Annuaire éducation', lues.size, 'sur', attendues)
// Quelques fiches figurent deux fois dans l'annuaire : on tolère cet écart, pas une page manquante.
if (!attendues || lues.size < attendues * 0.995) throw new Error(`annuaire de l'éducation incomplet : ${lues.size} sur ${attendues}`)
const jeu = await json('https://www.data.gouv.fr/api/1/datasets/repertoire-national-des-elus-1/')
const f = jeu?.resources.find((r) => /maires/i.test(r.title) && !/delegu/i.test(norme(r.title)))
if (f) {
  console.log('RNE', f.title, f.last_modified)
  const L = (await (await fetch(f.url)).text()).split(/\r?\n/), sep = L[0].includes(';') ? ';' : ','
  const cell = (l) => l.split(sep).map((x) => x.replace(/^"|"$/g, ''))
  const H = cell(L[0]).map(norme), col = (m) => H.findIndex((h) => m.test(h))
  const [ic, inom, ipre, idate] = [col(/code de la commune/), col(/^nom de l elu/), col(/^prenom de l elu/), col(/date de debut de la fonction/)]
  console.log(H.join('|'), ic, inom, ipre)
  for (const l of L.slice(1)) { const x = cell(l); if (infos[x[ic]]) infos[x[ic]].maire = { nom: `${x[ipre]} ${x[inom]}`, depuis: x[idate] ?? '' } }
}

const file = [...communes]
await Promise.all(Array.from({ length: 24 }, async () => { for (let c; (c = file.shift()); ) sortie[c.code] = { ...infos[c.code], rubriques: await site(c) } }))
writeFileSync('sources/rubriques.json', JSON.stringify(nettoyer({ date: new Date().toISOString().slice(0, 10), communes: Object.fromEntries(communes.map((c) => [c.code, sortie[c.code]])) })) + '\n')
console.log(bilan.sort().join('\n'))
console.log('@ Écoles', Object.values(infos).reduce((n, x) => n + (x.ecoles?.length ?? 0), 0), 'maires', Object.values(infos).filter((x) => x.maire).length)
