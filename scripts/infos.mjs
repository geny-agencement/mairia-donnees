// Lecture quotidienne : infos.json (actualités et événements) et commerces.json.
// Des sites de communes, on ne garde que titre, date, lieu et lien vers la page d'origine.
// Autres sources : OpenAgenda et DATAtourisme (événements), OpenStreetMap (commerces, licence ODbL), annuaires RGE (ADEME) et Agence Bio.
import { sansDoublons } from './doublons.mjs'
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import * as cheerio from 'cheerio'
import { analyserDate, categorieActu, categorieEvenement, cleTitre, estEvenement, propreTitre as nettoyer, titreVide } from './dates-fr.mjs'
import { DEPARTEMENTS, cadres, chercheur, communesDe, ecrireJson, km, lireJson, zoneDe } from './outils.mjs'

const AGENT = 'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees ; annuaire de liens vers les sites de mairie)'
const JOUR = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris' }).format(new Date())
const communes = communesDe(), plusProche = chercheur(communes)
const parCode = new Map(communes.map((c) => [c.code, c]))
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
const VAGUE = /cookies|donnees personnelles|^(lire|voir|en savoir|savoir|plus|details?|suite|cliquez|telecharg|toutes?|tous|retour|agenda|actualites?|evenements?|accueil|suivante?|precedente?|partager|imprimer|contact|decouvr|read more|ajouter|inscri|reserv|nos |mentions|politique|plan du|accessib|bienvenue|page |non classe|horaires$|rappel$|edito$|iliwap|illiwap|restons|image par|navigation|recherche|acces rapide|aller a|meteo|page suivante|haut de page)/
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
      if (d && agenda && !d.heure) { const h = t.match(/\b(1\d|2[0-3]|0?[7-9]) ?[hH:] ?([0-5]\d)?\b/); if (h) d.heure = h[1].padStart(2, '0') + ':' + (h[2] ?? '00') }
      if (titre && (d || !agenda)) { ok = { titre, d, t }; if (d) break }
    }
    if (ok) res.set(u.href, { titre: ok.titre, url: u.href, date: ok.d, texte: ok.t })
  })
  return [...res.values()]
}

// Retrouver la commune d'une annonce : le nom le plus long d'abord ; les noms qui sont aussi des mots courants sont écartés.
const COURANTS = new Set(['bu', 'is', 'nonvilliers', 'marcq', 'mere', 'thoiry lumieres', 'la ville', 'fontaine', 'brou', 'vert', 'us', 'janvier', 'moisson', 'issou', 'flins', 'gilles', 'cernay', 'perche', 'la chapelle', 'chapelle'])
const LIEUX = communes.map((c) => [norme(c.nom).replace(/^st /, 'saint '), c]).filter(([n]) => n.length > 3 && !COURANTS.has(n)).sort((a, b) => b[0].length - a[0].length).map(([n, c]) => [new RegExp(`(?<![a-z])${n.replace(/[^a-z0-9 ]/g, '.')}(?![a-z])`), c])
/** `pres` : commune du site lu. Un nom porté par deux communes, ou trop loin de là, ne désigne pas n'importe laquelle. */
const communeDans = (t, pres) => {
  const x = norme(t).replace(/\bst(e?) /g, 'saint$1 '), l = LIEUX.filter(([re, c]) => (!pres || km(c, pres) < 60) && re.test(x)).map(([, c]) => c)
  const m = l.filter((c) => norme(c.nom) === norme(l[0].nom))
  return m.length < 2 ? m[0] : pres ? m.sort((a, b) => km(a, pres) - km(b, pres))[0] : undefined
}
const parPostal = new Map(); for (const c of communes) for (const p of c.codesPostaux) parPostal.set(p, [...(parPostal.get(p) ?? []), c])
/** Dans la page d'une annonce : adresse déclarée, sinon code postal suivi du nom. */
function lieuDePage(html, pres) {
  const $ = cheerio.load(html), ville = $('[itemprop=addressLocality]').first().text() || html.match(/"addressLocality"\s*:\s*"([^"]+)"/)?.[1]
  const v = ville && communeDans(ville, pres)
  if (v) return v
  $('script,style,nav,footer,header,form,aside').remove()
  const t = texte($('main').html() ?? $('body').html())
  for (const m of t.matchAll(/\b(\d{5})\b(.{0,45})/g)) { const l = parPostal.get(m[1]), c = l && (communeDans(m[2], pres ?? l[0]) ?? (l.length === 1 ? l[0] : null)); if (c && l.includes(c)) return c }
  return null
}

/** Événements déclarés pour les moteurs de recherche (schema.org). */
function declares(html) {
  const res = [], voir = (x) => {
    if (Array.isArray(x)) return x.forEach(voir)
    if (!x || typeof x !== 'object') return
    if (/Event$/.test([x['@type']].flat().join(' ')) && x.name && /^\d{4}-\d\d-\d\d/.test(x.startDate ?? '') && !/Cancelled|Online/.test(`${x.eventStatus} ${x.eventAttendanceMode}`)) {
      const l = [x.location].flat()[0] ?? {}
      res.push({ titre: texte(x.name), url: /^https?:/.test(x.url ?? '') ? x.url : '', date: { debut: x.startDate.slice(0, 10), fin: String(x.endDate ?? '').slice(0, 10), heure: x.startDate.slice(11, 16).replace('00:00', '') }, lieu: texte(l.name ?? ''), ville: texte(l.address?.addressLocality ?? (typeof l.address === 'string' ? l.address : '')) })
    }
    for (const k of ['@graph', 'itemListElement', 'item', 'subEvent']) if (x[k]) voir(x[k])
  }
  for (const m of html.matchAll(/<script[^>]*application\/ld\+json[^>]*>([\s\S]*?)<\/script>/gi)) try { voir(JSON.parse(m[1])) } catch { /* déclaration mal écrite */ }
  return res
}
/** Lien vers la page suivante d'une liste. */
function suivante(html, base) {
  const $ = cheerio.load(html), a = $('link[rel=next],a[rel=next],a.next,li.next a,.pagination-next a,.pager__item--next a').first().attr('href') ?? $('a[href]').filter((_, x) => /^(page )?suivante?s?( ?[»›>])?$|^[»›]$/.test(norme(`${$(x).text()}`.trim() || $(x).attr('aria-label') || $(x).attr('title') || ''))).first().attr('href')
  try { const u = new URL(a, base); u.hash = ''; return a && u.origin === new URL(base).origin && u.href !== base ? u.href : null } catch { return null }
}

// Nom de domaine abandonné par une mairie, repris par un site de jeux ou de vente.
const PIEGE = /casino|slot|togel|poker|\bbet\b|betting|\d{3}manis|judi|gacor|viagra|porn|\bsex|crypto|domain (is )?for sale|domaine (est )?(a|à) vendre|paris sportifs/i
const TYPES_ACTU = /^(actualites?|news|a-la-une|flash-info|actus?)$/, TYPES_EVT = /^(evenements?|events?|agendas?|representations)$/
async function commune(c, ancien) {
  const actus = new Map(), evts = new Map(), notes = [], ici = communes.find((x) => x.code === c.code) ?? (c.p ? { lon: c.p[0], lat: c.p[1] } : undefined)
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
  const sansLieu = []
  const evt = (titre, url, d, lieu = '', autour = '') => {
    titre = propreTitre(titre.replace(/^(?:janv|févr|mars|avr|mai|juin|juil|août|sept|oct|nov|déc)\.? \d{1,2} .*?\d\d\/\d\d\/20\d\d(?: \d\d:\d\d)? /i, ''))
    if (/^[\w-]*\d{4,}[\w-]*( copie)?$|^\w+_\w*\d{3,}\w*$/.test(titre)) return // nom de fichier image
    if (c.pages && /^(mise en sc[eè]ne|dans le cadre|avec |de et |d'apr[eè]s |tarif|r[ée]server|cr[ée]ation, reprise)/i.test(titre)) return
    if (c.pages && /scolaires?\b|\bcomplet$|\b(cm1|cm2|ce1|ce2)\b/i.test(titre)) return
    if (/^(fermeture|ferme\b|exposition virtuelle)/i.test(titre)) return
    if (titreVide(titre) || /panneau ?pocket|illiwap/i.test(titre) || (d.fin && Date.parse(d.fin) - Date.parse(d.debut) > 200 * 864e5)) return
    if (titre.length < 4 || (d.fin || d.debut) < JOUR || d.debut > plus(JOUR, 400)) return
    const k = d.debut + cleTitre(titre)
    if (evts.has(k)) return
    if (c.t) {
      const v = communeDans(titre, ici) ?? communeDans(lieu, ici) ?? communeDans(autour, ici)
      if (!v) { sansLieu.push(k) }
      evts.set(k, { t: titre.replace(/\s*[-–|]\s*([^-–|]{3,})$/, (m, x) => (v && norme(x) === norme(v.nom) ? '' : m)), d: d.debut, f: d.fin && d.fin !== d.debut ? d.fin : '', h: d.heure && d.heure >= '06' ? d.heure : '', l: lieu, c: v?.code ?? '', g: categorieEvenement(titre), u: url, s: 'site' })
      return
    }
    if (!evts.has(k)) evts.set(k, { t: titre, d: d.debut, f: d.fin && d.fin !== d.debut ? d.fin : '', h: d.heure && d.heure >= '06' ? d.heure : '', l: lieu || (c.pages && !c.t ? c.nom : ''), c: c.code, g: categorieEvenement(titre), u: url, s: 'site' })
  }
  if (!c.site) return { actus: [], evts: [], ok: true, note: 'pas de site' }
  let accueil, libre
  try {
    libre = await robots(new URL(c.site).origin)
    if (!libre(c.site)) return { ok: false, note: 'lecture refusée par le site' }
    accueil = await lire(c.site)
    if (!accueil.ok) throw new Error(accueil.statut)
  } catch (e) { return { ok: false, note: `injoignable (${e.cause?.code ?? e.message})` } }
  if (PIEGE.test(texte(accueil.corps.match(/<title[^>]*>([\s\S]*?)<\/title>/i)?.[1]) + ' ' + accueil.url)) return { ok: false, note: 'SITE DÉTOURNÉ' }
  if (!c.pages && !norme(accueil.corps + ' ' + accueil.url).replace(/[^a-z0-9]+/g, '').includes(norme(c.nom).replace(/[^a-z0-9]+/g, ''))) notes.push('NOM ABSENT')
  const org = new URL(accueil.url).origin
  const json = async (chemin) => { const u = org + chemin; if (!libre(u)) return null; await attendre(500); try { const r = await lire(u); return r.ok ? JSON.parse(r.corps) : null } catch { return null } }

  const fiches = [] // annonces d'événements dont la date n'est écrite que dans leur page
  if (/wp-content|wp-json/.test(accueil.corps)) {
    const agenda = await json(`/wp-json/tribe/events/v1/events?per_page=50&start_date=${JOUR}`)
    for (const e of agenda?.events ?? []) evt(texte(e.title), e.url, { debut: e.start_date.slice(0, 10), fin: e.end_date?.slice(0, 10) ?? '', heure: e.all_day ? '' : e.start_date.slice(11, 16) }, texte(e.venue?.venue ?? ''), texte(e.venue?.city ?? ''))
    if (agenda) notes.push(`agenda ${agenda.events?.length ?? 0}`)
    const types = (await json('/wp-json/wp/v2/types')) ?? {}
    for (const [nom, t] of [['post', { rest_base: 'posts' }], ...Object.entries(types)]) {
      const estActu = nom === 'post' || TYPES_ACTU.test(nom), estEvt = TYPES_EVT.test(nom)
      if (!t.rest_base || !(estActu || estEvt)) continue
      const l = await json(`/wp-json/wp/v2/${t.rest_base}?per_page=${estEvt ? 60 : 25}&_fields=date,title,link`)
      if (!Array.isArray(l)) continue
      notes.push(`${nom} ${l.length}`)
      // La date d'un article WordPress est celle de sa publication ; celle de l'événement est dans le titre, sinon dans sa page.
      if (estEvt && !agenda) fiches.push(...l.map((x) => ({ u: x.link, t: texte(x.title?.rendered) })))
      for (const x of l) if (estActu) actu(texte(x.title?.rendered), x.link, x.date?.slice(0, 10))
    }
  }
  /* Pages d'agenda et d'actualités, trouvées depuis l'accueil */
  const $ = cheerio.load(accueil.corps), pages = new Map()
  $('a[href]').each((_, a) => {
    const n = norme(texte($(a).html())); let u
    try { u = new URL($(a).attr('href'), accueil.url) } catch { return }
    u.hash = ''
    if (n.length > 60 || !n || !/^https?:$/.test(u.protocol) || u.hostname.replace(/^www\./, '') !== new URL(org).hostname.replace(/^www\./, '') || u.pathname === '/' || /\.(pdf|png|jpe?g|ics)$/i.test(u.pathname)) return
    if (/collecte|dechet|chasse|scolaire|comite|salle|organiser|declarer|association|exterieur/.test(n)) return
    const genre = (/\bagendas?\b|evenements?\b|manifestations?$/.test(n) || (c.pages && /programm|spectacles?\b|\bsaison\b|concerts?\b|expositions?\b|que faire|\bsortir\b|a l'affiche|calendrier|rendez vous/.test(n))) ? 'agenda' : /actualit|\bactus?\b|^infos$/.test(n) ? 'actu' : ''
    if (genre && !pages.has(u.href)) pages.set(u.href, genre)
  })
  const retenues = ['agenda', 'actu'].flatMap((g) => [...pages].filter(([, x]) => x === g).sort((a, b) => a[0].length - b[0].length).slice(0, g === 'agenda' ? (c.pages ? 6 : 3) : c.pages ? 0 : 2))
  const parApi = actus.size >= 3
  // Un site ajouté pour sa page d'agenda (« …/agenda/ ») commence par elle.
  if (c.pages && new URL(c.site).pathname.length > 1 && !retenues.some(([u]) => u === accueil.url)) retenues.unshift([accueil.url, 'agenda'])
  for (const u of c.plus ?? []) retenues.unshift([u, 'agenda'])
  const aLire = [[accueil.url, 'accueil'], ...retenues], lues = new Set()
  for (let i = 0; i < aLire.length; i++) {
    const [u, genre, rang = 1] = aLire[i]
    if (lues.has(u + genre)) continue
    lues.add(u + genre)
    if (!libre(u) || (genre === 'actu' && parApi)) continue
    try {
      const page = genre === 'accueil' ? accueil : (await attendre(700), await lire(u))
      if (!page.ok) continue
      const l = blocs(page.corps, page.url, genre === 'agenda')
      if (genre === 'agenda') {
        for (const e of declares(page.corps)) evt(e.titre, e.url || page.url, e.date, e.lieu, e.ville)
        // La suite de la liste, tant qu'elle apporte des dates à venir.
        if (rang < 5 && l.some((x) => (x.date.fin || x.date.debut) >= JOUR)) { const s = suivante(page.corps, page.url); if (s && !lues.has(s + genre)) aLire.splice(i + 1, 0, [s, genre, rang + 1]) }
      }
      let n = 0
      for (const x of l) {
        if (genre === 'agenda') { if (x.date.debut >= JOUR || x.date.fin >= JOUR) { evt(x.titre, x.url, x.date, '', x.texte); n++ } }
        else if (genre === 'actu') {
          // Sans date, on n'accepte qu'un article rangé sous la page d'actualités : le reste est le menu du site.
          const racine = new URL(page.url).pathname.replace(/\/$|\.html?$/, ''), chemin = new URL(x.url).pathname
          const date = x.date?.debut === JOUR ? null : x.date
          if (!date && x.titre.split(' ').length < 3) continue
          if (!date && !(racine.length > 1 && chemin.startsWith(racine) && chemin.length > racine.length + 1) && !/actualit|\/actus?\/|\/news\/|\/nw\/|\/articles?\/|\/post\//.test(chemin) && x.texte.length < x.titre.length + 60) continue
          actu(x.titre, x.url, date && date.debut <= JOUR && !date.fin ? date.debut : undefined); n++ }
        // Page d'accueil : on n'en retient que les annonces datées dans le futur qui sont clairement des événements.
        else if (x.date && x.date.debut >= JOUR && x.date.debut <= plus(JOUR, 200) && estEvenement(x.titre)) { evt(x.titre, x.url, x.date, '', x.texte); n++ }
        else if (!c.pages && !parApi && x.date && !x.date.fin && x.date.debut <= JOUR && x.date.debut >= plus(JOUR, -120) && x.titre.split(' ').length > 1) { actu(x.titre, x.url, x.date.debut); n++ }
      }
      notes.push(`${genre} ${n}/${l.length}`)
    } catch (e) { notes.push(`${genre} ${e.name}`) }
  }
  if (fiches.length) {
    const connues = new Set([...evts.values()].map((e) => e.u)); let n = 0
    for (const x of fiches.filter((x) => !connues.has(x.u) && x.u?.startsWith(org) && libre(x.u)).slice(0, 60)) {
      try {
        await attendre(300); const p = await lire(x.u)
        if (!p.ok) continue
        const l = declares(p.corps), $ = cheerio.load(p.corps); $('script,style,nav,footer,header,form,aside,[class*=related],[class*=sidebar],[class*=similaire]').remove()
        const t = texte($('main').html() ?? $('article').html() ?? $('body').html()).slice(0, 900), d = l.length ? l.map((e) => e.date).sort((a, b) => a.debut.localeCompare(b.debut)).find((e) => (e.fin || e.debut) >= JOUR) : analyserDate(t, JOUR, true)
        if (d && !d.heure) { const h = t.match(/\b(1\d|2[0-3]|0?[7-9]) ?[hH:] ?([0-5]\d)?\b/); if (h) d.heure = h[1].padStart(2, '0') + ':' + (h[2] ?? '00') }
        if (d && (d.fin || d.debut) >= JOUR) { evt(x.t, x.u, d, l[0]?.lieu ?? '', l[0]?.ville ?? t); n++ }
      } catch { /* fiche injoignable */ }
    }
    notes.push(`fiches ${n}/${fiches.length}`)
  }
  // Site d'un territoire : la commune est cherchée dans la page de l'annonce. Introuvable, l'annonce est écartée.
  let perdus = 0
  for (const [i, k] of sansLieu.entries()) {
    const e = evts.get(k), garde = i < 60 && new URL(e.u).origin === org && libre(e.u)
    let v = null
    if (garde) try { await attendre(400); const p = await lire(e.u); if (p.ok) v = lieuDePage(p.corps, ici) } catch { /* page injoignable */ }
    if (v) e.c = v.code; else { evts.delete(k); perdus++ }
  }
  if (perdus) notes.push(`sans commune ${perdus}`)
  // Une actualité sans date garde le jour où on l'a vue pour la première fois.
  const avant = new Map((ancien?.actus ?? []).map((x) => [x.u, x]))
  const l = [...actus.values()].map((x) => { const v = avant.get(x.u); return x.d ? x : { ...x, v: v?.v ?? (ancien?.actus ? JOUR : '') } })
  return { actus: l.sort((a, b) => (b.d || b.v || '').localeCompare(a.d || a.v || '')).slice(0, 25), evts: [...evts.values()], ok: true, note: notes.join(', ') }
}

const FICHIER = 'infos.json'
const ancien = existsSync(FICHIER) ? JSON.parse(readFileSync(FICHIER, 'utf8')) : { communes: {}, evenements: [] }
// Deuxième passage du jour : seulement les communes qui n'ont pas répondu au premier.
const faites = new Set(ancien.date === JOUR ? Object.entries(ancien.communes).filter(([, x]) => x.lu === JOUR).map(([c]) => c) : [])
// Relais actif (v1/reglages.json) : une commune est relue quand un habitant la consulte (COMMUNES), et sinon une fois par semaine environ,
// pas toutes le même jour. Sans relais, tout est relu chaque jour.
if (lireJson('v1/reglages.json').relais) for (const c of communes) { const x = ancien.communes[c.code]; if (x?.lu && Math.max(Date.parse(x.lu), Date.parse(x.essai ?? x.lu)) > Date.parse(JOUR) - (5 + (Number(c.code.replace(/[AB]/, '0')) % 4)) * 864e5) faites.add(c.code) }
// COMMUNES=78557 : lecture à la demande. Seules ces communes changent ; le reste d'infos.json est repris tel quel.
if (process.env.COMMUNES) {
  const codes = process.env.COMMUNES.split(',').filter((c) => parCode.has(c)), fichier = process.env.LECTURE ?? 'lecture.json'
  // Deux temps : lire une fois, puis appliquer autant de fois qu'il faut si un autre robot a publié entre-temps.
  if (!existsSync(fichier)) { const x = {}; for (const c of codes) x[c] = await commune(parCode.get(c), ancien.communes[c]).catch((e) => ({ ok: false, note: e.message })); writeFileSync(fichier, JSON.stringify(x)) }
  const lus = JSON.parse(readFileSync(fichier, 'utf8')), cleSimple = (e) => e.c + e.d + cleTitre(e.t).slice(0, 10)
  for (const c of codes) {
    const r = lus[c], v = ancien.communes[c]
    ancien.communes[c] = r.ok ? { lu: JOUR, actus: r.actus } : { lu: v?.lu ?? '', essai: JOUR, actus: v?.actus ?? [] }
    if (r.ok) {
      const neufs = new Set(r.evts.map((e) => e.u)), garde = ancien.evenements.filter((e) => !(e.s === 'site' && !e.x && e.c === c && neufs.has(e.u))), pris = new Set(garde.filter((e) => e.c === c).map(cleSimple))
      // Un événement retiré du site disparaît à la prochaine lecture complète : ici, on ajoute et on corrige seulement.
      ancien.evenements = [...garde, ...r.evts.filter((e) => !pris.has(cleSimple(e)))].sort((a, b) => a.d.localeCompare(b.d) || a.t.localeCompare(b.t))
    }
    ecrireJson(`v1/actus/${c}.json`, ancien.communes[c]); console.log('@ Demande', c, r.ok ? `${r.actus.length} actus, ${r.evts.length} événements` : 'ECHEC', r.note)
  }
  writeFileSync(FICHIER, JSON.stringify(ancien)); parZone('evenements', ancien.evenements, (e) => e.p ?? (parCode.has(e.c) ? [parCode.get(e.c).lon, parCode.get(e.c).lat] : null), 'evenements'); process.exit(0)
}
// DEP=29 : ne lit que les sites de ce département et dépose le résultat dans partiel/29.json. --partiels : réunit ces lectures sans rien relire.
// Un département en panne garde ainsi ses données précédentes, et les autres sont à jour.
const DEP = process.env.DEP ?? '', LUS = process.argv.includes('--partiels') ? { sites: {}, agendas: {} } : null
if (LUS) for (const f of existsSync('partiel') ? readdirSync('partiel') : []) { const x = lireJson('partiel/' + f); Object.assign(LUS.sites, x.sites); Object.assign(LUS.agendas, x.agendas); console.log('@ Partie', f, Object.keys(x.sites).length, 'communes,', Object.keys(x.agendas).length, 'agendas') }
const res = LUS ? LUS.sites : {}, file = LUS ? [] : communes.filter((c) => !faites.has(c.code) && c.code.startsWith(DEP))
await Promise.all(Array.from({ length: 40 }, async () => { for (let c; (c = file.shift()); ) res[c.code] = await commune(c, ancien.communes[c.code]).catch((e) => ({ ok: false, note: e.message })) }))

// Seconde chance pour les sites lents.
await Promise.all(Array.from({ length: 12 }, ((l) => async () => { for (let c; (c = l.shift()); ) res[c.code] = await commune(c, ancien.communes[c.code]).catch((e) => ({ ok: false, note: e.message })) })(communes.filter((c) => !LUS && res[c.code] && !res[c.code].ok && /injoignable/.test(res[c.code].note)))))

const hote = (u) => new URL(u).hostname.replace(/^www\./, '')
const AGENDAS = existsSync('sources/agendas.json') ? lireJson('sources/agendas.json') : []
const agendaLu = (h) => ancien.agendas?.[h] === JOUR && ancien.date === JOUR && !process.argv.includes('--agendas')
const lireAgenda = (x) => commune({ code: x.c, nom: x.n, site: x.u, pages: true, t: x.t, plus: x.pages, p: x.p }).catch((e) => ({ ok: false, note: e.message }))
if (DEP) {
  const lus = {}, l = AGENDAS.filter((x) => (x.c || plusProche({ lon: x.p[0], lat: x.p[1] })[1]?.code || DEPARTEMENTS[0]).startsWith(DEP) && !agendaLu(hote(x.u)))
  await Promise.all(Array.from({ length: 24 }, async () => { for (let x; (x = l.shift()); ) lus[hote(x.u)] = await lireAgenda(x) }))
  mkdirSync('partiel', { recursive: true }); ecrireJson(`partiel/${DEP}.json`, { sites: res, agendas: lus })
  console.log('@ Département', DEP, Object.values(res).filter((x) => x.ok).length, 'sites lus sur', Object.keys(res).length, ';', Object.values(lus).filter((x) => x.ok).length, 'agendas'); process.exit(0)
}
const evenements = [], sortie = {}
for (const c of communes) {
  const r = res[c.code] ?? { ok: false, note: 'déjà lue aujourd’hui' }, v = ancien.communes[c.code]
  // Site en panne aujourd'hui : on garde la dernière lecture.
  sortie[c.code] = r.ok ? { lu: JOUR, actus: r.actus } : { lu: v?.lu ?? '', ...(res[c.code] ? { essai: JOUR } : v?.essai && { essai: v.essai }), actus: v?.actus ?? [] }
  evenements.push(...(r.ok ? r.evts : ancien.evenements.filter((e) => e.s === 'site' && !e.x && e.c === c.code && (e.f || e.d) >= JOUR)))
  console.log(`@ ${c.nom} : ${r.ok ? `${r.actus.length} actus, ${r.evts.length} événements` : faites.has(c.code) ? 'à jour' : 'ECHEC'} [${r.note}]`)
}

/* Salles, musées, médiathèques, offices de tourisme, intercommunalités */
const agendas = {}, extras = []
{
  const l = [...AGENDAS]
  await Promise.all(Array.from({ length: 40 }, async () => {
    for (let x; (x = l.shift()); ) {
      const h = hote(x.u), vu = ancien.agendas?.[h], garder = () => ancien.evenements.filter((e) => e.x === h && (e.f || e.d) >= JOUR)
      if (agendaLu(h)) { agendas[h] = vu; extras.push(...garder()); continue }
      const r = LUS ? LUS.agendas[h] ?? { ok: false, note: 'partie manquante' } : await lireAgenda(x)
      agendas[h] = r.ok ? JOUR : vu ?? ''
      extras.push(...(r.ok ? r.evts.map((e) => ({ ...e, ...(!x.t && { p: x.p }), ...(!x.t && !x.c && { v: x.v }), x: h })) : garder()))
      console.log(`@+ ${h} (${x.n}) : ${r.ok ? r.evts.length + ' événements' : 'ECHEC'} [${r.note}]`)
    }
  }))
  console.log('@ Autres agendas', AGENDAS.length, 'sites,', extras.length, 'événements')
}

/* OpenAgenda */
let oa = []
try {
  const vusOa = new Set()
  for (const [x0, y0, x1, y1] of cadres(communes, 0.12)) {
  const ou = encodeURIComponent(`in_bbox(location_coordinates, ${y0}, ${x0}, ${y1}, ${x1}) and lastdate_end >= date'${JOUR}'`)
  const champs = 'title_fr,longdescription_fr,location_coordinates,location_insee,location_city,location_name,timings,firstdate_begin,lastdate_end,canonicalurl'
  {
    const r = await lire(`https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/evenements-publics-openagenda/exports/json?select=${champs}&where=${ou}`, 180000)
    if (!r.ok) throw new Error(r.statut)
    const l = JSON.parse(r.corps)
    for (const x of l) {
      if (vusOa.has(x.canonicalurl)) continue
      vusOa.add(x.canonicalurl)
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
      if (!t) continue // titre fait d'une date ou d'émojis
      if (/^don du sang/i.test(t)) { t = 'Don du sang'; g = 'autre' }
      if (g === 'autre' && /th[ée][aâ]tre|sc[eè]ne|colis[ée]e|merise|barbacane|bel ebat|cultur|cin[ée]ma|mus[ée]e|galerie|chouette spec|l'atelier à spec/i.test(x.location_name ?? '') && t !== 'Don du sang') g = 'spectacle'
      const ville = (x.location_city ?? '').toLowerCase().replace(/(^|[ '-])(\p{L})/gu, (_, a, b) => a + b.toUpperCase()).replace(/([ -])(Le|La|Les|Sur|Sous|En|De|Du|L)(?=[ '-])/g, (_, a, b) => a + b.toLowerCase())
      oa.push({ t, d: debut.slice(0, 10), f: fin > debut.slice(0, 10) ? fin : '', h: debut.slice(11, 16).replace('00:00', ''), l: x.location_name ?? '', c: chezNous?.code ?? '', ...(chezNous ? {} : { v: ville }), p: [+p.lon.toFixed(4), +p.lat.toFixed(4)], g, u: x.canonicalurl, s: 'openagenda' })
    }
  }
  }
  console.log('@ OpenAgenda', oa.length)
} catch (e) { console.log('@ OpenAgenda ECHEC', e.message); oa = ancien.evenements.filter((e) => e.s === 'openagenda' && (e.f || e.d) >= JOUR) }
// Le même événement annoncé des deux côtés n'apparaît qu'une fois ; le site de la commune l'emporte.
const cle = (e) => (e.c || cleTitre(e.v ?? '').replace(/^saint/, 'st')) + (e.d < JOUR ? JOUR : e.d) + (e.t === 'Don du sang' || /^collecte de sang/i.test(e.t) ? 'sang' : cleTitre(e.t).slice(0, 10))
const pris = new Set(evenements.map(cle))
for (const e of oa) { const k = cle(e); if (!pris.has(k)) { pris.add(k); evenements.push(e) } }

/* DATAtourisme : fêtes et manifestations des offices de tourisme */
const MARCHES = []
let dt = []
try {
  const fiche = await lire('https://www.data.gouv.fr/api/1/datasets/5b598be088ee387c0c353714/', 60000)
  const source = JSON.parse(fiche.corps).resources.find((x) => x.title === 'datatourisme-fma.csv')
  const r = await lire(source.url, 300000)
  if (!r.ok) throw new Error(r.statut)
  const CADRES = cadres(communes, 0.12), LOIN = plus(JOUR, 400), vus = new Set()
  for (const l of r.corps.split('\n')) {
    if (!/^("|[^,]).*datatourisme\.fr/.test(l) || l.startsWith('Nom_du_POI')) continue
    const ch = [...l.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map((m) => (m[1] ?? m[2] ?? '').replace(/""/g, '"'))
    const [nom, types, lat, lon, adresse, ville, periodes, , , , , contacts] = ch, p = { lon: +lon, lat: +lat }
    if (!nom || !CADRES.some(([x0, y0, x1, y1]) => p.lon > x0 && p.lon < x1 && p.lat > y0 && p.lat < y1)) continue
    const proche = plusProche(p)
    if (proche[0] > 8) continue
    const nomVille = ville.split('#')[1] ?? '', chezNous = norme(nomVille) === norme(proche[1].nom) ? proche[1] : communes.find((c) => norme(c.nom) === norme(nomVille) && c.codesPostaux.includes(ville.split('#')[0])) ?? null
    const u = contacts.match(/https?:\/\/[^<>|#\s]+/)?.[0] ?? ''
    // La prochaine date, et non la première de la saison.
    const dates = periodes.split('|').map((x) => x.split('<->')).map(([a, b]) => [a, b || a]).filter(([a, b]) => /^\d{4}-\d\d-\d\d$/.test(a) && b >= JOUR && a <= LOIN).sort((a, b) => a[0].localeCompare(b[0]))
    if (!dates.length || /conference on|m[ée]ditation|webinaire|en ligne|book club|^bar /i.test(nom) || /^75/.test(ville)) continue
    const [d, f] = dates[0], long = Date.parse(f) - Date.parse(d) > 200 * 864e5, point = [+p.lon.toFixed(4), +p.lat.toFixed(4)]
    // Un marché de toute l'année est un commerce, pas une sortie.
    if (long) { if (/#Market\b/.test(types) && /march[ée]/i.test(nom)) MARCHES.push({ i: 'd' + cleTitre(nom + nomVille), n: nettoyer(nom), k: 'Marché', g: 'manger', p: point, v: nomVille, a: adresse, u }); continue }
    const t = propreTitre(nom.replace(/\s*[–-]\s*(saison \d{4}.*|bicentenaire de la photographie|conservatoire)$/i, '')), k = d + cleTitre(t) + nomVille
    if (vus.has(k) || t.length < 4) continue
    vus.add(k)
    let g = categorieEvenement(t)
    if (g === 'autre' && /#(CulturalEvent|Concert|Theater\w*|ShowEvent|Exhibition\w*|Festival|Recital|ScreeningEvent|ArtistSigning|Reading|Conference|VisualArtsEvent)\b/.test(types)) g = 'spectacle'
    if (g === 'autre' && /#(SportsEvent|SportsCompetition|Rambling)\b/.test(types)) g = 'sport'
    dt.push({ t, d, f: f > d ? f : '', h: '', l: adresse.length < 60 ? adresse : '', c: chezNous?.code ?? '', ...(chezNous ? {} : { v: nomVille }), p: point, g, u, s: 'datatourisme' })
  }
  console.log('@ DATAtourisme', dt.length, 'marchés', MARCHES.length)
  if (!dt.length) throw new Error('fichier illisible')
} catch (e) { console.log('@ DATAtourisme ECHEC', e.message); dt = ancien.evenements.filter((e) => e.s === 'datatourisme' && (e.f || e.d) >= JOUR) }
// Même jour, même commune et des mots rares en commun : c'est la même sortie, écrite autrement.
const BANALS = /^(spectacle|concert|theatre|exposition|visite|guidee|atelier|conference|festival|soiree|marche|grande?|petite?|annee|nouvel|salle|enfants?|famille|jeunes?|musique|musical|danse|chartres|chateaudun|versailles|dreux|rambouillet|pour|dans|avec|janvier|fevrier|mars|avril|juin|juillet|aout|septembre|octobre|novembre|decembre)$/
const rares = (t) => new Set(norme(t).split(/[^a-z0-9]+/).filter((m) => m.length > 3 && !BANALS.test(m)))
const parJour = new Map(); for (const e of evenements) { const k = e.d + (e.c || norme(e.v ?? '')); if (!parJour.has(k)) parJour.set(k, []); parJour.get(k).push(rares(e.t)) }
let doublons = 0, ajoutes = 0
const inscrire = (e) => {
  const k = cle(e), m = rares(e.t), memes = (parJour.get(e.d + (e.c || norme(e.v ?? ''))) ?? []).some((x) => { const n = [...m].filter((y) => x.has(y)).length; return n >= 2 || (n === 1 && Math.min(m.size, x.size) === 1) })
  if (pris.has(k) || memes) { doublons++; return false }
  pris.add(k); evenements.push(e); parJour.set(e.d + (e.c || norme(e.v ?? '')), [...(parJour.get(e.d + (e.c || norme(e.v ?? ''))) ?? []), m]); return true
}
// Les salles d'abord : leur page est la plus juste. Puis les sites de territoire.
for (const e of extras.sort((a, b) => !!b.p - !!a.p)) if (inscrire(e)) ajoutes++
console.log('@ Autres agendas ajoutés', ajoutes, 'en double', doublons); doublons = 0
for (const e of dt) inscrire(e)
console.log('@ DATAtourisme en double', doublons)
// Calendriers des fêtes et bulletins des mairies (calendriers.mjs) : souvent la seule annonce d'un loto ou d'une brocante.
let fetes = 0
for (const { t, d, f, h, l, c, u } of existsSync('sources/calendriers-fetes.json') ? lireJson('sources/calendriers-fetes.json').evenements : []) if ((f || d) >= JOUR && inscrire({ t, d, f, h, l, c, g: categorieEvenement(t), u, s: 'site' })) fetes++
console.log('@ Calendriers des fêtes ajoutés', fetes)
evenements.sort((a, b) => a.d.localeCompare(b.d) || a.t.localeCompare(b.t))
writeFileSync(FICHIER, JSON.stringify({ date: JOUR, communes: sortie, agendas, evenements })) // état complet, lu aussi par les anciennes versions de l'appli

/* Découpage pour l'appli : actualités par commune, événements par zone */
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

/* Annuaires officiels : artisans certifiés RGE (ADEME) et producteurs ou commerces bio qui vendent aux particuliers (Agence Bio) */
const PETITS = /^(de|du|des|la|le|les|et|en|au|aux|sur|sous|rue|bio|eco|chez|aux|d|l)$/i
const joli = (s) => s.trim().replace(/\s+/g, ' ').split(' ').map((m, i) => {
  if (m !== m.toUpperCase() || !/\p{L}/u.test(m)) return m
  if (/^STE?$/.test(m)) return m[0] + m.slice(1).toLowerCase()
  if (PETITS.test(m) && s !== m) return i && !/^(bio|eco)$/i.test(m) ? m.toLowerCase() : m[0] + m.slice(1).toLowerCase()
  if (m.length < 4 || /^\(?(SARL|EURL|SASU|SCEA|EARL|GAEC)\)?$|\d|\./.test(m)) return m
  return m.toLowerCase().replace(/(^|[-'’&(])(\p{L})/gu, (_, a, b) => a + b.toUpperCase()).replace(/([-'’])(De|Du|Des|La|Le|Les|Et|En|Sur)(?=[-'’])/g, (_, a, b) => a + b.toLowerCase())
}).join(' ')
const METIER_RGE = [[/pompe|chauffe-eau|chaudi|radiateur|chauffage et/i, 'Chauffagiste'], [/poêle|bois$/i, 'Poêles et cheminées'], [/fen[êe]tre|vitr/i, 'Fenêtres et volets'], [/isol/i, 'Isolation'], [/photovolt|solaire/i, 'Panneaux solaires'], [/ventil/i, 'Ventilation'], [/projet complet|vente et pose/i, 'Rénovation'], [/audit/i, 'Audit énergétique'], [/architecte/i, 'Architecte']]
async function annuaires(osm) {
  const json = async (u) => { for (let i = 0; ; i++) try { const r = await lire(u, 90000); if (!r.ok) throw new Error(r.statut); return JSON.parse(r.corps) } catch (e) { if (i > 1) throw e; await attendre(15000) } }
  const sansMots = (n) => norme(n).replace(/[^a-z0-9 ]/g, ' ').replace(/\b(sarl|eurl|sas|sasu|earl|gaec|scea|ets|etablissements?|entreprise|societe|la|le|les|l|de|du|des|d|et|au|aux|bio)\b/g, '').replace(/\s+/g, '')
  const parCodeP = new Map(), res = []
  // Un annuaire en panne : on garde ce qu'il avait donné la dernière fois.
  const avant = existsSync('v1/commerces') ? readdirSync('v1/commerces').flatMap((f) => JSON.parse(readFileSync('v1/commerces/' + f, 'utf8')).commerces) : []
  const garder = (lettre) => res.push(...avant.filter((x) => x.i.startsWith(lettre)))
  for (const c of communes) for (const p of c.codesPostaux) parCodeP.set(p + sansMots(c.nom), c)
  const connus = new Map(osm.map((x) => [x, sansMots(x.n)]))
  const deja = (n, p, km) => { const q = sansMots(n); return [...connus].some(([x, m]) => Math.abs(x.p[0] - p[0]) < km / 73 && Math.abs(x.p[1] - p[1]) < km / 111 && (m === q || (Math.min(m.length, q.length) > 5 && (m.includes(q) || q.includes(m))))) }
  // Ajouts à la main d'abord : demandés par le commerçant ou l'artisan, ils passent devant les annuaires.
  for (const { c, ...x } of lireJson('sources/ajouts.json').commerces) { const v = parCode.get(c), y = { a: '', t: '', u: '', h: '', p: [v?.lon, v?.lat], v: v?.nom, ...x }; if (v) { res.push(y); connus.set(y, sansMots(y.n)) } }
  const ajouter = (x, km) => { if (x.n && !deja(x.n, x.p, km)) { res.push(x); connus.set(x, sansMots(x.n)) } }
  try {
    const parSiret = new Map()
    for (const d of DEPARTEMENTS) for (let u = `https://data.ademe.fr/data-fair/api/v1/datasets/liste-des-entreprises-rge-2/lines?size=2000&code_postal_starts=${d}`; u; ) {
      const r = await json(u); u = r.results.length ? r.next : null
      for (const x of r.results) { if (!x.particulier || !x.siret || (x.lien_date_fin && x.lien_date_fin < JOUR)) continue; const y = parSiret.get(x.siret) ?? { ...x, metiers: new Set() }; for (const [re, m] of METIER_RGE) if (re.test(x.domaine ?? '')) { y.metiers.add(m); break } parSiret.set(x.siret, y) }
    }
    let n = 0
    for (const x of parSiret.values()) {
      const c = parCodeP.get(x.code_postal + sansMots(x.commune ?? ''))
      // Beaucoup d'artisans travaillent chez eux : la commune et le téléphone suffisent, jamais l'adresse.
      if (!c || !x.metiers.size) continue
      n++; ajouter({ i: 'r' + x.siret, n: joli(x.nom_entreprise), k: [...x.metiers].slice(0, 3).join(', ') + ' (RGE)', g: 'artisans', p: [c.lon, c.lat], v: c.nom, a: '', t: x.telephone ?? '', u: /^https?:\/\/(?!wwww)/.test(x.site_internet ?? '') ? x.site_internet : '', h: '' }, 6)
    }
    if (n < 200) throw new Error(`${n} artisans seulement`)
    console.log('@ RGE', n)
  } catch (e) { console.log('@ RGE ECHEC', e.message); garder('r') }
  try {
    const FERME = /culture|maraîchage|elevage|apiculture|arboriculture|producteurs/i, COMMERCE = /boulangerie|boucherie|chocolaterie|brasserie|magasin|proxi|epicerie|primeur|éventaires|cave|fromagerie/i
    let n = 0
    for (const d of DEPARTEMENTS) for (let i = 0; i < 5000; i += 100) {
      const { items } = await json(`https://opendata.agencebio.org/api/gouv/operateurs?departements=${d}&nb=100&debut=${i}`)
      for (const x of items) {
        const a = (x.annuaireActivites ?? []).map((y) => y.nom).join(' '), l = x.adressesOperateurs?.find((y) => y.active && y.typeAdresseOperateurs?.includes('Lieux de vente')) ?? x.adressesOperateurs?.find((y) => y.active && y.typeAdresseOperateurs?.some((t) => /activité/.test(t)))
        if (!x.venteAnnuaire?.venteParticuliers || !l?.lat || !(x.certificats ?? []).some((y) => y.etatCertification === 'ENGAGEE' && !y.dateArret && !y.dateSuspension)) continue
        const ferme = FERME.test(a), k = ferme ? 'Producteur bio' : /boulangerie/i.test(a) ? 'Boulangerie bio' : /boucherie/i.test(a) ? 'Boucherie bio' : /brasserie/i.test(a) ? 'Brasserie bio' : COMMERCE.test(a) ? 'Commerce bio' : ''
        const c = parCode.get(l.codeCommune)
        if (!k || !c || x.reseau === 'Carrefour' || /grande surface/i.test(a)) continue
        const web = (x.siteWebs ?? []).map((y) => y.url).find((y) => /^https?:\/\//.test(y ?? '')) ?? ''
        n++; ajouter({ i: 'b' + x.numeroBio + '-' + l.id, n: joli(x.denominationcourante || x.raisonSociale || ''), k, g: 'manger', p: [+(+l.long).toFixed(4), +(+l.lat).toFixed(4)], v: c.nom, a: joli((l.lieu ?? '').replace(/\s*\d{5}.*$/, '')), t: x.telephoneCommerciale || x.telephone || '', u: web, h: '' }, 0.4)
      }
      if (items.length < 100) break
      await attendre(400)
    }
    console.log('@ Bio', n)
  } catch (e) { console.log('@ Bio ECHEC', e.message); garder('b') }
  // Sirene (scripts/artisans.py) : presque tous les artisans, mais sans téléphone. En dernier, pour ne combler que les trous.
  if (existsSync('sources/artisans.json')) {
    const { artisans, edition } = lireJson('sources/artisans.json'), rge = new Set(res.map((x) => x.i.slice(1, 10) + x.v)), avant = res.length
    for (const [siret, n, k, code] of artisans) { const c = parCode.get(code); if (c && !rge.has(siret.slice(0, 9) + c.nom)) ajouter({ i: 's' + siret, n: joli(n), k, g: 'artisans', p: [c.lon, c.lat], v: c.nom, a: '', t: '', u: '', h: '' }, 3) }
    console.log('@ Sirene', edition, res.length - avant, 'ajoutés sur', artisans.length)
  }
  // Commerces de Sirene : seulement ceux qu'OpenStreetMap ne connaît ni par le nom, ni au même endroit.
  if (existsSync('sources/etablissements.json')) {
    const { etablissements } = lireJson('sources/etablissements.json'), avant = res.length, tous = [...connus.keys()]
    // Une société sans enseigne connue n'est ajoutée que s'il manque des commerces de ce métier dans la commune :
    // sinon, c'est presque toujours la raison sociale d'une boutique déjà présente sous son nom.
    const mot = (k) => norme(k).split(/[ ,]/)[0], compter = (l) => l.reduce((m, x) => m.set(x, (m.get(x) ?? 0) + 1), new Map())
    const presents = compter(tous.map((x) => x.v + '|' + mot(x.k))), attendus = compter(etablissements.map((x) => parCode.get(x[4])?.nom + '|' + mot(x[2])))
    for (const [siret, n, k, g, code, a, lon, lat] of [...etablissements].sort((x, y) => !!y[5] - !!x[5])) {
      const c = parCode.get(code); if (!c) continue
      const cleM = c.nom + '|' + mot(k)
      if (!a && (presents.get(cleM) ?? 0) >= (attendus.get(cleM) ?? 0)) continue
      const p = lon ? [lon, lat] : [c.lon, c.lat]
      if (lon && tous.some((x) => x.g === g && Math.abs(x.p[0] - lon) < 0.0007 && Math.abs(x.p[1] - lat) < 0.00045)) continue
      ajouter({ i: 's' + siret, n: joli(n), k, g, p, v: c.nom, a: a ? joli(a) : '', t: '', u: '', h: '' }, 3)
      if (res.at(-1)?.i === 's' + siret) presents.set(cleM, (presents.get(cleM) ?? 0) + 1)
    }
    console.log('@ Sirene commerces', res.length - avant, 'ajoutés sur', etablissements.length)
  }
  for (const m of MARCHES) if (![...connus].some(([x]) => x.k === 'Marché' && Math.abs(x.p[0] - m.p[0]) < 0.006 && Math.abs(x.p[1] - m.p[1]) < 0.004)) { res.push({ ...m, t: '', h: '' }); connus.set(m, '') }
  console.log('@ Annuaires ajoutés', res.length, JSON.stringify(res.reduce((a, x) => ((a[x.k] = (a[x.k] ?? 0) + 1), a), {})))
  if (process.argv.includes('--voir')) for (const x of res.filter((_, i) => i % 12 === 0)) console.log('@C', JSON.stringify(x))
  return res
}

/* Commerces et artisans : une fois par semaine suffit */
const TEMOIN = 'sources/commerces.json'
const vieux = existsSync(TEMOIN) ? JSON.parse(readFileSync(TEMOIN, 'utf8')) : null
const enLigne = existsSync('v1/commerces') ? readdirSync('v1/commerces').map((f) => readFileSync('v1/commerces/' + f, 'utf8')).join('') : ''
const ajoutNeuf = lireJson('sources/ajouts.json').commerces.some((x) => !enLigne.includes(JSON.stringify(x.i)))
if (!vieux || vieux.date <= plus(JOUR, -7) || ajoutNeuf || process.argv.includes('--commerces')) {
  const NOMS = { bakery: ['Boulangerie', 'manger'], pastry: ['Pâtisserie', 'manger'], butcher: ['Boucherie', 'manger'], supermarket: ['Supermarché', 'manger'], convenience: ['Épicerie', 'manger'], farm: ['Vente à la ferme', 'manger'], greengrocer: ['Primeur', 'manger'], cheese: ['Fromagerie', 'manger'], deli: ['Traiteur', 'manger'], chocolate: ['Chocolatier', 'manger'], wine: ['Caviste', 'manger'], alcohol: ['Caviste', 'manger'], seafood: ['Poissonnerie', 'manger'], frozen_food: ['Surgelés', 'manger'], beverages: ['Boissons', 'manger'], restaurant: ['Restaurant', 'restaurant'], cafe: ['Café', 'restaurant'], bar: ['Bar', 'restaurant'], pub: ['Bar', 'restaurant'], fast_food: ['Restauration rapide', 'restaurant'], pharmacy: ['Pharmacie', 'services'], hairdresser: ['Coiffeur', 'services'], beauty: ['Institut de beauté', 'services'], optician: ['Opticien', 'services'], florist: ['Fleuriste', 'boutiques'], garden_centre: ['Jardinerie', 'boutiques'], doityourself: ['Bricolage', 'boutiques'], hardware: ['Quincaillerie', 'boutiques'], books: ['Librairie', 'boutiques'], newsagent: ['Presse', 'boutiques'], tobacco: ['Tabac', 'boutiques'], clothes: ['Vêtements', 'boutiques'], shoes: ['Chaussures', 'boutiques'], jewelry: ['Bijouterie', 'boutiques'], furniture: ['Meubles', 'boutiques'], second_hand: ['Occasion', 'boutiques'], antiques: ['Antiquités', 'boutiques'], bicycle: ['Vélos', 'boutiques'], pet: ['Animalerie', 'boutiques'], toys: ['Jouets', 'boutiques'], gift: ['Cadeaux', 'boutiques'], sports: ['Sport', 'boutiques'], car_repair: ['Garage', 'services'], laundry: ['Laverie', 'services'], dry_cleaning: ['Pressing', 'services'], travel_agency: ['Agence de voyages', 'services'], pet_grooming: ['Toilettage', 'services'], marketplace: ['Marché', 'manger'], recycling: ['Déchèterie', 'services'] }
  const METIERS = { plumber: 'Plombier', electrician: 'Électricien', carpenter: 'Menuisier', joiner: 'Menuisier', roofer: 'Couvreur', painter: 'Peintre', gardener: 'Jardinier', caterer: 'Traiteur', brewery: 'Brasserie', photographer: 'Photographe', upholsterer: 'Tapissier', dressmaker: 'Couturier', shoemaker: 'Cordonnier', window_construction: 'Fenêtres', tiler: 'Carreleur', stonemason: 'Tailleur de pierre', metal_construction: 'Métallerie', hvac: 'Chauffagiste', locksmith: 'Serrurier', pottery: 'Potier', builder: 'Maçon', beekeeper: 'Apiculteur', winery: 'Vigneron', sawmill: 'Scierie', blacksmith: 'Ferronnier', jeweller: 'Bijoutier', glaziery: 'Vitrier', handicraft: 'Artisanat', interior_decorator: 'Décorateur', chimney_sweeper: 'Ramoneur', cleaning: 'Nettoyage' }
  try {
    const CADRES = cadres(communes, 0.08), e = [], PAR = 4, vus = new Set()
    let panne = false
    for (let k = 0; k < CADRES.length * PAR; k++) {
      const [x0, y0, x1, y1] = CADRES[Math.floor(k / PAR)], b = k % PAR, BANDES = PAR
      const zone = `(${y0 + ((y1 - y0) * b) / BANDES},${x0},${y0 + ((y1 - y0) * (b + 1)) / BANDES},${x1})`
      const q = `[out:json][timeout:170];(nwr["shop"]["name"]${zone};nwr["craft"]["name"]${zone};nwr["amenity"~"^(restaurant|cafe|bar|pub|fast_food|pharmacy|marketplace)$"]["name"]${zone};nwr["amenity"="recycling"]["recycling_type"="centre"]${zone};);out tags center;`
      let recu
      for (let i = 0; i < 4 && !recu; i++) {
        const s = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'][i % 2]
        try { const r = await fetch(s, { method: 'POST', body: 'data=' + encodeURIComponent(q), signal: AbortSignal.timeout(200000), headers: { 'user-agent': AGENT, 'content-type': 'application/x-www-form-urlencoded' } }); if (r.ok) recu = JSON.parse(await r.text()).elements; else console.log(s, r.status) } catch (x) { console.log(s, x.message) }
        await attendre(recu ? 5000 : 20000)
      }
      if (!recu) { console.log('@ OpenStreetMap ECHEC bande', b); panne = true; break }
      for (const x of recu) { const k = x.type + x.id; if (!vus.has(k)) { vus.add(k); e.push(x) } }
    }
    const lus = e.flatMap(({ type, id, lat, lon, center, tags: t }) => {
      const metier = METIERS[t.craft], [nom, genre] = metier ? [metier, 'artisans'] : NOMS[(t.shop ?? t.amenity ?? '').split(';')[0]] ?? NOMS[t.amenity] ?? []
      if (!nom || t.amenity === 'fuel' || /private|no/.test(t.access ?? '') || t.disused || t['disused:shop']) return []
      const p = { lat: lat ?? center?.lat, lon: lon ?? center?.lon }
      const proche = plusProche(p)
      if (proche[0] > 8) return []
      const site = t.website ?? t['contact:website'] ?? ''
      return [{ i: type[0] + id, n: t.name?.trim() || nom, k: nom, g: genre, p: [+p.lon.toFixed(4), +p.lat.toFixed(4)], v: t['addr:city'] ?? (proche[0] < 2.5 ? proche[1].nom : ''), a: [t['addr:housenumber'], t['addr:street']].filter(Boolean).join(' '), t: t.phone ?? t['contact:phone'] ?? '', u: /^https?:\/\/\S+$/.test(site) ? site : '', h: t.opening_hours ?? '' }]
    })
    // OpenStreetMap en panne : on garde ses commerces de la dernière fois, et on réessaie demain.
    const l = panne ? readdirSync('v1/commerces').flatMap((f) => lireJson('v1/commerces/' + f).commerces).filter((x) => /^[nwr]\d{1,12}$/.test(x.i)).map((x) => ({ ...x, n: x.n || x.k })) : lus
    l.push(...(await annuaires(l)))
    const net = sansDoublons(l, communes.map((c) => [c.lon, c.lat]))
    console.log('@ Doublons réunis', net.retires.length, JSON.stringify(net.retires.filter((_, i) => i % 40 === 0).map(([a, b, r]) => `${a.n} <= ${b.n} (${a.v ?? ''}, ${r})`)))
    if (net.retires.length > l.length * 0.05) throw new Error(`${net.retires.length} doublons : règle trop large`)
    parZone('commerces', net.l.map((x) => Object.fromEntries(Object.entries(x).filter(([, v]) => v !== ''))), (x) => x.p, 'commerces')
    ecrireJson(TEMOIN, panne ? { date: plus(JOUR, -7), nombre: net.l.length } : { date: JOUR, nombre: net.l.length })
    console.log('@ Commerces', net.l.length)
  } catch (e) { console.log('@ Commerces ECHEC', e.message) }
}
/* Couverture : lue chaque matin par la veille, qui alerte si une source s'effondre */
{
  const F = 'sources/couverture.json', v = existsSync(F) ? lireJson(F) : [], par = {}
  for (const e of evenements) { const k = e.x ? 'autres agendas' : e.s === 'site' ? 'sites des communes' : e.s; par[k] = (par[k] ?? 0) + 1 }
  const vues = communes.filter((c) => c.site), lues = vues.filter((c) => sortie[c.code].lu > plus(JOUR, lireJson('v1/reglages.json').relais ? -10 : -1))
  ecrireJson(F, [...v.filter((x) => x.jour !== JOUR).slice(-20), { jour: JOUR, evenements: par, actualites: Object.values(sortie).reduce((n, x) => n + x.actus.length, 0), communesLues: lues.length, communesAvecSite: vues.length, agendasLus: Object.values(agendas).filter((x) => x === JOUR).length, detournes: [...new Set([...(faites.size ? v.find((x) => x.jour === JOUR)?.detournes ?? [] : []), ...communes.filter((c) => res[c.code]?.note === 'SITE DÉTOURNÉ').map((c) => c.nom)])] }])
}
console.log('@ TOTAL', evenements.length, 'événements,', Object.values(sortie).reduce((n, x) => n + x.actus.length, 0), 'actualités')
if (process.argv.includes('--voir')) {
  for (const e of evenements) console.log('@E', e.d, e.f, e.h, '|', e.c || e.v, '|', e.g, '|', e.t, '|', e.l, '|', e.s)
  for (const c of communes) for (const a of sortie[c.code].actus.slice(0, 7)) console.log('@A', c.nom, '|', a.d || '-', '|', a.g, '|', a.t)
}
