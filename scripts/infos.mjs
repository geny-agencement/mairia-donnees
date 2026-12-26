// Lecture quotidienne : infos.json (actualités et événements) et commerces.json.
// Des sites de communes, on ne garde que titre, date, lieu et lien vers la page d'origine.
// Autres sources : OpenAgenda (événements publics), OpenStreetMap (commerces, licence ODbL).
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import * as cheerio from 'cheerio'
import { analyserDate, categorieActu, categorieEvenement, cleTitre, estEvenement, propreTitre as nettoyer, titreVide } from './dates-fr.mjs'
import { cadre, chercheur, communesDe, ecrireJson, zoneDe } from './outils.mjs'

const AGENT = 'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees ; annuaire de liens vers les sites de mairie)'
const JOUR = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris' }).format(new Date())
const communes = communesDe(), plusProche = chercheur(communes)
const attendre = (ms) => new Promise((r) => setTimeout(r, ms))
const plus = (d, n) => new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10)
const norme = (s) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().replace(/[-'’_]/g, ' ').replace(/\s+/g, ' ').trim()

// Un titre passé en minuscules retrouve ses noms propres.
// Les noms très courts ou courants (« Is », « Bû », « Prunay ») abîmeraient des mots ordinaires.
const NOMS_PROPRES = [...communes.map((c) => c.nom).filter((n) => n.length > 5), 'SICTOM', 'PLU', 'CCAS', 'SNCF', 'SITREVA', 'Rambouillet', 'Yvelines', 'Eure-et-Loir', 'Noël', 'RN10'].map((n) => [new RegExp(`(?<![\\p{L}-])${norme(n).replace(/ /g, "[ '’-]")}(?![\\p{L}-])`, 'giu'), n])
function propreTitre(s) {
  const t = nettoyer(s)
  if (t.slice(1) !== t.slice(1).toLowerCase()) return t
  return NOMS_PROPRES.reduce((x, [r, n]) => { const plat = x.normalize('NFD').replace(/\p{Diacritic}/gu, ''); if (plat.length !== x.normalize('NFC').length) return x; return x.normalize('NFC').replace(/^[\s\S]*$/, (y) => { let res = '', i = 0; for (const m of plat.matchAll(r)) { res += y.slice(i, m.index) + n; i = m.index + m[0].length } return res + y.slice(i) }) }, t)
}

async function lire(url, ms = 20000) {
  const r = await fetch(url, { redirect: 'follow', signal: AbortSignal.timeout(ms), headers: { 'user-agent': AGENT, accept: 'text/html,application/json,*/*' } })
  return { ok: r.ok, statut: r.status, url: r.url, corps: await r.text() }
}
/** robots.txt : règles du groupe * (ou du nôtre). En cas de doute, on s'abstient. */
async function robots(origine) {
  const { ok, statut, corps } = await lire(origine + '/robots.txt', 15000)
  if (statut === 404 || statut === 410 || /<html/i.test(corps)) return () => true
  if (!ok) return () => false
  let actif = false, entete = false
  const regles = []
  for (const l of corps.split(/\r?\n/)) {
    const m = l.replace(/#.*/, '').match(/^\s*([\w-]+)\s*:\s*(.*?)\s*$/)
    if (!m) continue
    const k = m[1].toLowerCase()
    if (k === 'user-agent') { const c = m[2] === '*' || /mairiabot/i.test(m[2]); actif = entete ? actif || c : c; entete = true }
    else { entete = false; if (actif && (k === 'disallow' || k === 'allow') && m[2]) regles.push([k === 'allow', m[2]]) }
  }
  const re = (p) => new RegExp('^' + p.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$'))
  return (u) => { const x = new URL(u), c = x.pathname + x.search; const g = regles.filter(([, p]) => re(p).test(c)).sort((a, b) => b[1].length - a[1].length || b[0] - a[0])[0]; return !g || g[0] }
}

// Une espace entre les balises, sinon « Loto » et « 18h » se collent.
const texte = (x) => cheerio.load(`<i>${String(x ?? '').replace(/</g, ' <')}</i>`)('i').text().replace(/\s+/g, ' ').trim()
const VAGUE = /^(lire|voir|en savoir|savoir|plus|details?|suite|cliquez|telecharg|toutes?|tous|retour|agenda|actualites?|evenements?|accueil|suivante?|precedente?|partager|imprimer|contact|decouvr|read more|ajouter|inscri|reserv|nos |mentions|politique|plan du|accessib|bienvenue|page |non classe|horaires$|rappel$|edito$|iliwap|illiwap|restons|image par|navigation|recherche|acces rapide)/
/** Pages d'une liste : chaque bloc qui contient un lien, un titre et une date. */
function blocs(html, base, agenda) {
  const $ = cheerio.load(html)
  $('script,style,noscript,nav,footer,form,select,iframe,svg').remove()
  const hote = new URL(base).hostname.replace(/^www\./, ''), res = new Map()
  $('a[href]').each((_, a) => {
    let u
    try { u = new URL($(a).attr('href'), base) } catch { return }
    if (!/^https?:$/.test(u.protocol) || u.hostname.replace(/^www\./, '') !== hote || /\.(jpe?g|png|gif|webp|ics)$/i.test(u.pathname)) return
    u.hash = ''
    if (u.href === base || u.pathname === '/' || res.has(u.href) || /\/(author|auteur|category|categorie|tag|wp-content)\//.test(u.pathname)) return
    let b = $(a), ok = null
    for (let i = 0; i < 6 && b.length && !/^(body|main|html)$/i.test(b[0].tagName ?? ''); i++, b = b.parent()) {
      const liens = new Set(b.find('a[href]').addBack('a[href]').map((_, x) => $(x).attr('href')).get().filter((h) => !/^(#|mailto|tel|javascript)|facebook|twitter|whatsapp|linkedin/.test(h)))
      if (liens.size > 3) break
      // Un espace entre les balises, sinon « 12janvier » et « Loto18h » se collent.
      const c = b.clone(); c.find('*').each((_, x) => { $(x).append(' ') })
      const t = c.text().replace(/\s+/g, ' ').trim()
      if (t.length > 900) break
      const iso = b.find('time[datetime]').attr('datetime')
      const d = analyserDate(t, JOUR, agenda) ?? (/^\d{4}-\d\d-\d\d/.test(iso ?? '') ? { debut: iso.slice(0, 10), fin: '', heure: '' } : null)
      const titres = [...b.find('h1,h2,h3,h4,h5,h6,[class*=title],[class*=titre]').map((_, x) => texte($(x).html())).get(), texte($(a).html()), $(a).attr('title') ?? '', b.find('img[alt]').attr('alt') ?? '']
      const titre = titres.map(propreTitre).find((x) => x.length > 4 && x.length < 140 && !VAGUE.test(norme(x)) && !titreVide(x))
      if (titre && (d || !agenda)) { ok = { titre, d, t }; if (d) break }
    }
    if (ok) res.set(u.href, { titre: ok.titre, url: u.href, date: ok.d, texte: ok.t })
  })
  return [...res.values()]
}

const TYPES_ACTU = /^(actualites?|news|a-la-une|flash-info|actus?)$/, TYPES_EVT = /^(evenements?|events?|agendas?|representations)$/
async function commune(c, ancien) {
  const actus = new Map(), evts = new Map(), notes = []
  const actu = (brut, url, date, genre) => {
    const titre = propreTitre(brut)
    if (/\b(obseques|deces|condoleances|avis de naissance|naissances|carnet)\b/.test(norme(titre))) return // vie privée : jamais republié
    if (titre.length < 5 || titreVide(titre) || VAGUE.test(norme(titre)) || !/^https?:/.test(url)) return
    // Un titre qui parle d'une année passée est une archive.
    const annees = [...titre.matchAll(/\b20[0-3]\d\b/g)].map((m) => +m[0])
    if (annees.length && Math.max(...annees) < +JOUR.slice(0, 4)) return
    // « 31.01.27 : grand loto » dans les actualités est aussi un événement.
    const d = analyserDate(brut, date ?? JOUR, true)
    if (d && d.debut >= JOUR && estEvenement(titre)) evt(titre, url, d)
    if (date && (date < plus(JOUR, -120) || date > JOUR)) return
    const k = cleTitre(titre)
    if (!actus.has(k)) actus.set(k, { t: titre, u: url, d: date ?? '', g: genre ?? categorieActu(titre) })
  }
  const evt = (titre, url, d, lieu = '') => {
    titre = propreTitre(titre)
    if (titreVide(titre) || /panneau ?pocket|illiwap/i.test(titre) || (d.fin && Date.parse(d.fin) - Date.parse(d.debut) > 200 * 864e5)) return
    if (titre.length < 4 || (d.fin || d.debut) < JOUR || d.debut > plus(JOUR, 400)) return
    const k = d.debut + cleTitre(titre)
    if (!evts.has(k)) evts.set(k, { t: titre, d: d.debut, f: d.fin && d.fin !== d.debut ? d.fin : '', h: d.heure ?? '', l: lieu, c: c.code, g: categorieEvenement(titre), u: url, s: 'site' })
  }
  if (!c.site) return { actus: [], evts: [], ok: true, note: 'pas de site' }
  let accueil, libre
  try {
    libre = await robots(new URL(c.site).origin)
    if (!libre(c.site)) return { ok: false, note: 'lecture refusée par le site' }
    accueil = await lire(c.site)
    if (!accueil.ok) throw new Error(accueil.statut)
  } catch (e) { return { ok: false, note: `injoignable (${e.cause?.code ?? e.message})` } }
  const org = new URL(accueil.url).origin
  const json = async (chemin) => { const u = org + chemin; if (!libre(u)) return null; await attendre(500); try { const r = await lire(u); return r.ok ? JSON.parse(r.corps) : null } catch { return null } }

  if (/wp-content|wp-json/.test(accueil.corps)) {
    const agenda = await json(`/wp-json/tribe/events/v1/events?per_page=50&start_date=${JOUR}`)
    for (const e of agenda?.events ?? []) evt(texte(e.title), e.url, { debut: e.start_date.slice(0, 10), fin: e.end_date?.slice(0, 10) ?? '', heure: e.all_day ? '' : e.start_date.slice(11, 16) }, texte(e.venue?.venue ?? ''))
    if (agenda) notes.push(`agenda ${agenda.events?.length ?? 0}`)
    const types = (await json('/wp-json/wp/v2/types')) ?? {}
    for (const [nom, t] of [['post', { rest_base: 'posts' }], ...Object.entries(types)]) {
      const estActu = nom === 'post' || TYPES_ACTU.test(nom), estEvt = TYPES_EVT.test(nom)
      if (!t.rest_base || !(estActu || estEvt)) continue
      const l = await json(`/wp-json/wp/v2/${t.rest_base}?per_page=25&_fields=date,title,link`)
      if (!Array.isArray(l)) continue
      notes.push(`${nom} ${l.length}`)
      // La date d'un article WordPress est celle de sa publication ; celle de l'événement est dans le titre, sinon dans sa page.
      for (const x of l) if (estActu) actu(texte(x.title?.rendered), x.link, x.date?.slice(0, 10))
    }
  }
  /* Pages d'agenda et d'actualités, trouvées depuis l'accueil */
  const $ = cheerio.load(accueil.corps), pages = new Map()
  $('a[href]').each((_, a) => {
    const n = norme(texte($(a).html())); let u
    try { u = new URL($(a).attr('href'), accueil.url) } catch { return }
    u.hash = ''
    if (n.length > 60 || !/^https?:$/.test(u.protocol) || u.hostname.replace(/^www\./, '') !== new URL(org).hostname.replace(/^www\./, '') || u.pathname === '/' || /\.(pdf|png|jpe?g|ics)$/i.test(u.pathname)) return
    if (/collecte|dechet|chasse|scolaire|comite|salle|organiser|declarer|association|exterieur/.test(n)) return
    const genre = /\bagendas?\b|evenements?\b|manifestations?$/.test(n) ? 'agenda' : /actualit|\bactus?\b|^infos$/.test(n) ? 'actu' : ''
    if (genre && !pages.has(u.href)) pages.set(u.href, genre)
  })
  const retenues = ['agenda', 'actu'].flatMap((g) => [...pages].filter(([, x]) => x === g).sort((a, b) => a[0].length - b[0].length).slice(0, g === 'agenda' ? 3 : 2))
  const parApi = actus.size >= 3
  for (const [u, genre] of [[accueil.url, 'accueil'], ...retenues]) {
    if (!libre(u) || (genre === 'actu' && parApi)) continue
    try {
      const page = genre === 'accueil' ? accueil : (await attendre(700), await lire(u))
      if (!page.ok) continue
      const l = blocs(page.corps, page.url, genre === 'agenda')
      let n = 0
      for (const x of l) {
        if (genre === 'agenda') { if (x.date.debut >= JOUR || x.date.fin >= JOUR) { evt(x.titre, x.url, x.date); n++ } }
        else if (genre === 'actu') {
          // Sans date, on n'accepte qu'un article rangé sous la page d'actualités : le reste est le menu du site.
          const racine = new URL(page.url).pathname.replace(/\/$|\.html?$/, ''), chemin = new URL(x.url).pathname
          const date = x.date?.debut === JOUR ? null : x.date
          if (!date && x.titre.split(' ').length < 3) continue
          if (!date && !(racine.length > 1 && chemin.startsWith(racine) && chemin.length > racine.length + 1) && !/actualit|\/actus?\/|\/news\/|\/nw\//.test(chemin)) continue
          actu(x.titre, x.url, date && date.debut <= JOUR && !date.fin ? date.debut : undefined); n++ }
        // Page d'accueil : on n'en retient que les annonces datées dans le futur qui sont clairement des événements.
        else if (x.date && x.date.debut >= JOUR && x.date.debut <= plus(JOUR, 200) && estEvenement(x.titre)) { evt(x.titre, x.url, x.date); n++ }
      }
      notes.push(`${genre} ${n}/${l.length}`)
    } catch (e) { notes.push(`${genre} ${e.name}`) }
  }
  // Une actualité sans date garde le jour où on l'a vue pour la première fois.
  const avant = new Map((ancien?.actus ?? []).map((x) => [x.u, x]))
  const l = [...actus.values()].map((x) => { const v = avant.get(x.u); return x.d ? x : { ...x, v: v?.v ?? (ancien?.actus ? JOUR : '') } })
  return { actus: l.sort((a, b) => (b.d || b.v || '').localeCompare(a.d || a.v || '')).slice(0, 25), evts: [...evts.values()], ok: true, note: notes.join(', ') }
}

const FICHIER = 'infos.json'
const ancien = existsSync(FICHIER) ? JSON.parse(readFileSync(FICHIER, 'utf8')) : { communes: {}, evenements: [] }
// Deuxième passage du jour : seulement les communes qui n'ont pas répondu au premier.
const faites = new Set(ancien.date === JOUR ? Object.entries(ancien.communes).filter(([, x]) => x.lu === JOUR).map(([c]) => c) : [])
const res = {}, file = communes.filter((c) => !faites.has(c.code))
await Promise.all(Array.from({ length: 24 }, async () => { for (let c; (c = file.shift()); ) res[c.code] = await commune(c, ancien.communes[c.code]).catch((e) => ({ ok: false, note: e.message })) }))

// Seconde chance pour les sites lents.
await Promise.all(Array.from({ length: 12 }, ((l) => async () => { for (let c; (c = l.shift()); ) res[c.code] = await commune(c, ancien.communes[c.code]).catch((e) => ({ ok: false, note: e.message })) })(communes.filter((c) => res[c.code] && !res[c.code].ok && /injoignable/.test(res[c.code].note)))))

const evenements = [], sortie = {}
for (const c of communes) {
  const r = res[c.code] ?? { ok: false, note: 'déjà lue aujourd’hui' }, v = ancien.communes[c.code]
  // Site en panne aujourd'hui : on garde la dernière lecture.
  sortie[c.code] = r.ok ? { lu: JOUR, actus: r.actus } : { lu: v?.lu ?? '', actus: v?.actus ?? [] }
  evenements.push(...(r.ok ? r.evts : ancien.evenements.filter((e) => e.s === 'site' && e.c === c.code && (e.f || e.d) >= JOUR)))
  console.log(`@ ${c.nom} : ${r.ok ? `${r.actus.length} actus, ${r.evts.length} événements` : faites.has(c.code) ? 'à jour' : 'ECHEC'} [${r.note}]`)
}

/* OpenAgenda */
let oa = []
try {
  const [x0, y0, x1, y1] = cadre(communes, 0.12)
  const ou = encodeURIComponent(`in_bbox(location_coordinates, ${y0}, ${x0}, ${y1}, ${x1}) and lastdate_end >= date'${JOUR}'`)
  const champs = 'title_fr,longdescription_fr,location_coordinates,location_insee,location_city,location_name,timings,firstdate_begin,lastdate_end,canonicalurl'
  {
    const r = await lire(`https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/evenements-publics-openagenda/exports/json?select=${champs}&where=${ou}`, 180000)
    if (!r.ok) throw new Error(r.statut)
    const l = JSON.parse(r.corps)
    for (const x of l) {
        if (genre === 'agenda') { if (x.date.debut >= JOUR || x.date.fin >= JOUR) { evt(x.titre, x.url, x.date); n++ } }
        else if (genre === 'actu') {
          // Sans date, on n'accepte qu'un article rangé sous la page d'actualités : le reste est le menu du site.
          const racine = new URL(page.url).pathname.replace(/\/$|\.html?$/, ''), chemin = new URL(x.url).pathname
          const date = x.date?.debut === JOUR ? null : x.date
          if (!date && x.titre.split(' ').length < 3) continue
          if (!date && !(racine.length > 1 && chemin.startsWith(racine) && chemin.length > racine.length + 1) && !/actualit|\/actus?\/|\/news\/|\/nw\//.test(chemin)) continue
          actu(x.titre, x.url, date && date.debut <= JOUR && !date.fin ? date.debut : undefined); n++ }
        // Page d'accueil : on n'en retient que les annonces datées dans le futur qui sont clairement des événements.
        else if (x.date && x.date.debut >= JOUR && x.date.debut <= plus(JOUR, 200) && estEvenement(x.titre)) { evt(x.titre, x.url, x.date); n++ }
      }
      notes.push(`${genre} ${n}/${l.length}`)
    } catch (e) { notes.push(`${genre} ${e.name}`) }
  }
  // Une actualité sans date garde le jour où on l'a vue pour la première fois.
  const avant = new Map((ancien?.actus ?? []).map((x) => [x.u, x]))
  const l = [...actus.values()].map((x) => { const v = avant.get(x.u); return x.d ? x : { ...x, v: v?.v ?? (ancien?.actus ? JOUR : '') } })
  return { actus: l.sort((a, b) => (b.d || b.v || '').localeCompare(a.d || a.v || '')).slice(0, 25), evts: [...evts.values()], ok: true, note: notes.join(', ') }
}

const FICHIER = 'infos.json'
const ancien = existsSync(FICHIER) ? JSON.parse(readFileSync(FICHIER, 'utf8')) : { communes: {}, evenements: [] }
// Deuxième passage du jour : seulement les communes qui n'ont pas répondu au premier.
const faites = new Set(ancien.date === JOUR ? Object.entries(ancien.communes).filter(([, x]) => x.lu === JOUR).map(([c]) => c) : [])
const res = {}, file = communes.filter((c) => !faites.has(c.code))
await Promise.all(Array.from({ length: 24 }, async () => { for (let c; (c = file.shift()); ) res[c.code] = await commune(c, ancien.communes[c.code]).catch((e) => ({ ok: false, note: e.message })) }))

// Seconde chance pour les sites lents.
await Promise.all(Array.from({ length: 12 }, ((l) => async () => { for (let c; (c = l.shift()); ) res[c.code] = await commune(c, ancien.communes[c.code]).catch((e) => ({ ok: false, note: e.message })) })(communes.filter((c) => res[c.code] && !res[c.code].ok && /injoignable/.test(res[c.code].note)))))

const evenements = [], sortie = {}
for (const c of communes) {
  const r = res[c.code] ?? { ok: false, note: 'déjà lue aujourd’hui' }, v = ancien.communes[c.code]
  // Site en panne aujourd'hui : on garde la dernière lecture.
  sortie[c.code] = r.ok ? { lu: JOUR, actus: r.actus } : { lu: v?.lu ?? '', actus: v?.actus ?? [] }
  evenements.push(...(r.ok ? r.evts : ancien.evenements.filter((e) => e.s === 'site' && e.c === c.code && (e.f || e.d) >= JOUR)))
  console.log(`@ ${c.nom} : ${r.ok ? `${r.actus.length} actus, ${r.evts.length} événements` : faites.has(c.code) ? 'à jour' : 'ECHEC'} [${r.note}]`)
}

/* OpenAgenda */
let oa = []
try {
  const ou = encodeURIComponent(`within_distance(location_coordinates, geom'POINT(${centre.lon} ${centre.lat})', 30km) and lastdate_end >= date'${JOUR}'`)
  for (let o = 0; o < 1000; o += 100) {
    const r = await lire(`https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/evenements-publics-openagenda/records?limit=100&offset=${o}&order_by=firstdate_begin&where=${ou}`, 60000)
    if (!r.ok) throw new Error(r.statut)
    const l = JSON.parse(r.corps).results
    for (const x of l) {
      if (!x.title_fr || !x.location_coordinates || /version demo|c[ée]libataires/i.test(`${x.title_fr} ${x.longdescription_fr ?? ''}`)) continue
      if (/webinaire|en ligne|appel à candidature|fermeture|sensibilisation à la sécurité|scolaires?\b|march[ée] du travail/i.test(x.title_fr) || /^(en ligne|france)$/i.test(x.location_name ?? '')) continue
      const paris = (d) => new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Paris', dateStyle: 'short', timeStyle: 'short' }).format(new Date(d))
      const LOIN = plus(JOUR, 400), seances = (() => { try { return JSON.parse(x.timings ?? '[]') } catch { return [] } })().map((t) => paris(t.begin)).filter((t) => t.slice(0, 10) >= JOUR && t.slice(0, 10) <= LOIN).sort()
      if (x.timings && !seances.length) continue
      const debut = seances[0] ?? paris(x.firstdate_begin), fin = paris(x.lastdate_end).slice(0, 10)
      const p = { lon: x.location_coordinates.lon, lat: x.location_coordinates.lat }
      const proche = plusProche(p)
      if (proche[0] > 8) continue
      const chezNous = communes.find((c) => c.code === x.location_insee) ?? (norme(x.location_city ?? '') === norme(proche[1].nom) ? proche[1] : null)
      let t = propreTitre(x.title_fr), g = categorieEvenement(t)
      if (/^don du sang/i.test(t)) { t = 'Don du sang'; g = 'autre' }
      if (g === 'autre' && /th[ée][aâ]tre|sc[eè]ne|colis[ée]e|merise|barbacane|bel ebat|cultur|cin[ée]ma|mus[ée]e|galerie|chouette spec|l'atelier à spec/i.test(x.location_name ?? '') && t !== 'Don du sang') g = 'spectacle'
      const ville = (x.location_city ?? '').toLowerCase().replace(/(^|[ '-])(\p{L})/gu, (_, a, b) => a + b.toUpperCase()).replace(/([ -])(Le|La|Les|Sur|Sous|En|De|Du|L)(?=[ '-])/g, (_, a, b) => a + b.toLowerCase())
      oa.push({ t, d: debut.slice(0, 10), f: fin > debut.slice(0, 10) ? fin : '', h: debut.slice(11, 16).replace('00:00', ''), l: x.location_name ?? '', c: chezNous?.code ?? '', ...(chezNous ? {} : { v: ville }), p: [+p.lon.toFixed(4), +p.lat.toFixed(4)], g, u: x.canonicalurl, s: 'openagenda' })
    }
  }
  console.log('@ OpenAgenda', oa.length)
} catch (e) { console.log('@ OpenAgenda ECHEC', e.message); oa = ancien.evenements.filter((e) => e.s === 'openagenda' && (e.f || e.d) >= JOUR) }
// Le même événement annoncé des deux côtés n'apparaît qu'une fois ; le site de la commune l'emporte.
const cle = (e) => (e.c || cleTitre(e.v ?? '').replace(/^saint/, 'st')) + (e.d < JOUR ? JOUR : e.d) + (e.t === 'Don du sang' || /^collecte de sang/i.test(e.t) ? 'sang' : cleTitre(e.t).slice(0, 10))
const pris = new Set(evenements.map(cle))
for (const e of oa) { const k = cle(e); if (!pris.has(k)) { pris.add(k); evenements.push(e) } }
evenements.sort((a, b) => a.d.localeCompare(b.d) || a.t.localeCompare(b.t))
writeFileSync(FICHIER, JSON.stringify({ date: JOUR, communes: sortie, evenements })) // état complet, lu aussi par les anciennes versions de l'appli

/* Découpage pour l'appli : actualités par commune, événements par zone */
const parCode = new Map(communes.map((c) => [c.code, c]))
function parZone(dossier, liste, point, cle) {
  mkdirSync(`v1/${dossier}`, { recursive: true })
  const z = {}
  for (const x of liste) { const p = point(x); if (p) (z[zoneDe(p[0], p[1])] ??= []).push(x) }
  for (const f of readdirSync(`v1/${dossier}`)) if (!z[f.replace('.json', '')]) rmSync(`v1/${dossier}/${f}`)
  for (const [k, l] of Object.entries(z)) ecrireJson(`v1/${dossier}/${k}.json`, { date: JOUR, [cle]: l })
}
mkdirSync('v1/actus', { recursive: true })
for (const [code, x] of Object.entries(sortie)) ecrireJson(`v1/actus/${code}.json`, x)
parZone('evenements', evenements, (e) => e.p ?? (parCode.has(e.c) ? [parCode.get(e.c).lon, parCode.get(e.c).lat] : null), 'evenements')

/* Commerces et artisans : une fois par semaine suffit */
const TEMOIN = 'sources/commerces.json'
const vieux = existsSync(TEMOIN) ? JSON.parse(readFileSync(TEMOIN, 'utf8')) : null
if (!vieux || vieux.date <= plus(JOUR, -7) || process.argv.includes('--commerces')) {
  const NOMS = { bakery: ['Boulangerie', 'manger'], pastry: ['Pâtisserie', 'manger'], butcher: ['Boucherie', 'manger'], supermarket: ['Supermarché', 'manger'], convenience: ['Épicerie', 'manger'], farm: ['Vente à la ferme', 'manger'], greengrocer: ['Primeur', 'manger'], cheese: ['Fromagerie', 'manger'], deli: ['Traiteur', 'manger'], chocolate: ['Chocolatier', 'manger'], wine: ['Caviste', 'manger'], alcohol: ['Caviste', 'manger'], seafood: ['Poissonnerie', 'manger'], frozen_food: ['Surgelés', 'manger'], beverages: ['Boissons', 'manger'], restaurant: ['Restaurant', 'restaurant'], cafe: ['Café', 'restaurant'], bar: ['Bar', 'restaurant'], pub: ['Bar', 'restaurant'], fast_food: ['Restauration rapide', 'restaurant'], pharmacy: ['Pharmacie', 'services'], hairdresser: ['Coiffeur', 'services'], beauty: ['Institut de beauté', 'services'], optician: ['Opticien', 'services'], florist: ['Fleuriste', 'boutiques'], garden_centre: ['Jardinerie', 'boutiques'], doityourself: ['Bricolage', 'boutiques'], hardware: ['Quincaillerie', 'boutiques'], books: ['Librairie', 'boutiques'], newsagent: ['Presse', 'boutiques'], tobacco: ['Tabac', 'boutiques'], clothes: ['Vêtements', 'boutiques'], shoes: ['Chaussures', 'boutiques'], jewelry: ['Bijouterie', 'boutiques'], furniture: ['Meubles', 'boutiques'], second_hand: ['Occasion', 'boutiques'], antiques: ['Antiquités', 'boutiques'], bicycle: ['Vélos', 'boutiques'], pet: ['Animalerie', 'boutiques'], toys: ['Jouets', 'boutiques'], gift: ['Cadeaux', 'boutiques'], sports: ['Sport', 'boutiques'], car_repair: ['Garage', 'services'], laundry: ['Laverie', 'services'], dry_cleaning: ['Pressing', 'services'], travel_agency: ['Agence de voyages', 'services'], pet_grooming: ['Toilettage', 'services'], marketplace: ['Marché', 'manger'] }
  const METIERS = { plumber: 'Plombier', electrician: 'Électricien', carpenter: 'Menuisier', joiner: 'Menuisier', roofer: 'Couvreur', painter: 'Peintre', gardener: 'Jardinier', caterer: 'Traiteur', brewery: 'Brasserie', photographer: 'Photographe', upholsterer: 'Tapissier', dressmaker: 'Couturier', shoemaker: 'Cordonnier', window_construction: 'Fenêtres', tiler: 'Carreleur', stonemason: 'Tailleur de pierre', metal_construction: 'Métallerie', hvac: 'Chauffagiste', locksmith: 'Serrurier', pottery: 'Potier', builder: 'Maçon', beekeeper: 'Apiculteur', winery: 'Vigneron', sawmill: 'Scierie', blacksmith: 'Ferronnier', jeweller: 'Bijoutier', glaziery: 'Vitrier', handicraft: 'Artisanat', interior_decorator: 'Décorateur', chimney_sweeper: 'Ramoneur', cleaning: 'Nettoyage' }
  try {
    const [x0, y0, x1, y1] = cadre(communes, 0.08), e = [], BANDES = 6, vus = new Set()
    for (let b = 0; b < BANDES; b++) {
      const zone = `(${y0 + ((y1 - y0) * b) / BANDES},${x0},${y0 + ((y1 - y0) * (b + 1)) / BANDES},${x1})`
      const q = `[out:json][timeout:170];(nwr["shop"]["name"]${zone};nwr["craft"]["name"]${zone};nwr["amenity"~"^(restaurant|cafe|bar|pub|fast_food|pharmacy|marketplace)$"]["name"]${zone};);out tags center;`
      let recu
      for (let i = 0; i < 4 && !recu; i++) {
        const s = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'][i % 2]
        try { const r = await fetch(s, { method: 'POST', body: 'data=' + encodeURIComponent(q), signal: AbortSignal.timeout(200000), headers: { 'user-agent': AGENT, 'content-type': 'application/x-www-form-urlencoded' } }); if (r.ok) recu = JSON.parse(await r.text()).elements; else console.log(s, r.status) } catch (x) { console.log(s, x.message) }
        await attendre(recu ? 5000 : 20000)
      }
      if (!recu) throw new Error(`bande ${b} sans réponse`)
      for (const x of recu) { const k = x.type + x.id; if (!vus.has(k)) { vus.add(k); e.push(x) } }
    }
    const l = e.flatMap(({ type, id, lat, lon, center, tags: t }) => {
      const metier = METIERS[t.craft], [nom, genre] = metier ? [metier, 'artisans'] : NOMS[(t.shop ?? t.amenity ?? '').split(';')[0]] ?? NOMS[t.amenity] ?? []
      if (!nom || t.amenity === 'fuel' || t.disused || t['disused:shop']) return []
      const p = { lat: lat ?? center?.lat, lon: lon ?? center?.lon }
      const proche = plusProche(p)
      if (proche[0] > 8) return []
      const site = t.website ?? t['contact:website'] ?? ''
      return [{ i: type[0] + id, n: t.name, k: nom, g: genre, p: [+p.lon.toFixed(4), +p.lat.toFixed(4)], v: t['addr:city'] ?? (proche[0] < 2.5 ? proche[1].nom : ''), a: [t['addr:housenumber'], t['addr:street']].filter(Boolean).join(' '), t: t.phone ?? t['contact:phone'] ?? '', u: /^https?:/.test(site) ? site : '', h: t.opening_hours ?? '' }]
    }).map((x) => Object.fromEntries(Object.entries(x).filter(([, v]) => v !== '')))
    parZone('commerces', l, (x) => x.p, 'commerces')
    ecrireJson(TEMOIN, { date: JOUR, nombre: l.length })
    console.log('@ Commerces', l.length)
  } catch (e) { console.log('@ Commerces ECHEC', e.message) }
}
console.log('@ TOTAL', evenements.length, 'événements,', Object.values(sortie).reduce((n, x) => n + x.actus.length, 0), 'actualités')
if (process.argv.includes('--voir')) {
  for (const e of evenements) console.log('@E', e.d, e.f, e.h, '|', e.c || e.v, '|', e.g, '|', e.t, '|', e.l, '|', e.s)
  for (const c of communes) for (const a of sortie[c.code].actus.slice(0, 7)) console.log('@A', c.nom, '|', a.d || '-', '|', a.g, '|', a.t)
}
