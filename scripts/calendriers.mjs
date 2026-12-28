// Calendriers des fêtes : listes sans lien, PDF et bulletins des sites de mairie. Écrit sources/calendriers-fetes.json, repris par infos.mjs.
// On ne garde que le nom de l'événement, sa date, son heure et le lien vers le document. robots.txt est respecté.
import { execFile, execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, rmSync, writeFileSync } from 'node:fs'
import { promisify } from 'node:util'
import * as cheerio from 'cheerio'
import { cleTitre, propreTitre } from './dates-fr.mjs'
import { communesDe, ecrireJson, lireJson } from './outils.mjs'

const AGENT = 'MairiaBot/1.0 (+https://github.com/geny-agencement/mairia-donnees ; annuaire de liens vers les sites de mairie)'
const JOUR = process.env.JOUR || new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris' }).format(new Date()), AN = +JOUR.slice(0, 4)
const attendre = (ms) => new Promise((r) => setTimeout(r, ms))
export const plat = (s) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().replace(/œ/g, 'oe').replace(/[’`´]/g, "'").replace(/\s+/g, ' ').trim()
const MOIS = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre', 'octobre', 'novembre', 'decembre']
const JOURS = ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi']
const reM = '(janvier|janv|fevrier|fevr|fev|mars|avril|avr|mai|juin|juillet|juil|aout|septembre|sept|octobre|oct|novembre|nov|decembre|dec)', reJ = '(dimanche|lundi|mardi|mercredi|jeudi|vendredi|samedi|dim|lun|mar|mer|jeu|ven|sam)'
const mois = (m) => MOIS.findIndex((x) => x.startsWith(m === 'juil' ? 'juillet' : m)) + 1
const iso = (a, m, j) => { const d = new Date(Date.UTC(a, m - 1, j)); return d.getUTCMonth() === m - 1 && d.getUTCDate() === +j ? d.toISOString().slice(0, 10) : '' }
const semaine = (d) => new Date(d).getUTCDay()

/** Les sorties qui ont un nom sans ambiguïté. */
export const EVT = /\b(lotos?|brocantes?|vide[ -]?(?:grenier|dressing|maison|jardin|jouet|bibliotheque|atelier)s?|foires? (?:a tout|aux?)|bric a brac|braderies?|bourses? aux?|bourse d'|puces\b|kermesses?|carnaval|bals?\b|feux? d'artifice|feu de la saint|fete (?:de|du|des|nationale|patronale|communale|foraine|au|votive)|the dansant|soiree (?:dansante|theatre|jeux|moules|couscous|paella|choucroute|disco|celtique|bavaroise|beaujolais|karaoke|crepes|galettes?|tartiflette|a theme)|concours de (?:belote|petanque|tarot|peche)|chasse (?:aux oeufs|au tresor)|concert|marche (?:de noel|de printemps|artisanal|gourmand|nocturne|fermier|du terroir)|repas dansant|theatre|spectacle|exposition|randonnee|salon (?:du|des|de)|festival|banquet|journees? du patrimoine|comice|forum des associations|telethon|cyclo-?cross|course (?:cycliste|pedestre))/
const NON = /annul|report[ée]|complet\b|inscription|reserv(?:er|ation) (?:avant|jusqu)|avant le|jusqu'au|date limite|reunion|assemblee|preparation|nous avons|a eu lieu|s'est deroule|ont participe|a rassemble|a connu|etait|etaient|merci (?:a|aux)|bilan|article|page \d|subvention|euros? (?:de|pour)|deliberation|seance du|chasse (?:a courre|gardee)|obseques/

/** Toutes les dates d'une ligne, avec le jour de la semaine s'il est écrit. */
export function datesDe(l, ctx) {
  const t = plat(l), r = []
  for (const m of t.matchAll(new RegExp(`(?:\\b${reJ}\\.?,? (?:le )?)?(?<![\\d/])(\\d{1,2})(?:er)?(?: ?(?:et|&|-|au|/) ?(?:${reJ}\\.? )?(\\d{1,2}))? ${reM}\\b\\.?(?: (20\\d\\d))?`, 'g'))) r.push({ i: m.index, n: m[0].length, js: m[1], j: +m[2], f: m[4] ? +m[4] : 0, m: mois(m[5]), a: +(m[6] ?? 0) })
  for (const m of t.matchAll(new RegExp(`(?:\\b${reJ}\\.?,? (?:le )?)?(?<![\\d/.])(\\d{1,2})[/.](\\d{1,2})(?:[/.](20\\d\\d|\\d\\d))?(?![\\d/h€%])`, 'g'))) if (+m[3] <= 12 && (m[1] || m[4])) r.push({ i: m.index, n: m[0].length, js: m[1], j: +m[2], f: 0, m: +m[3], a: m[4] ? (+m[4] < 100 ? 2000 : 0) + +m[4] : 0 })
  if (!r.length && ctx.mois) { const m = t.match(new RegExp(`^(?:[-•*] ?)?(?:${reJ}\\.? )?(\\d{1,2})(?:er)?(?: ?(?:et|&|-) ?(\\d{1,2}))?\\b(?! ?(?:h|€|euros|ans|%|:\\d|/))`)); if (m && +m[2] <= 31 && m[1]) r.push({ i: 0, n: m[0].length, js: m[1], j: +m[2], f: +(m[3] ?? 0), m: ctx.mois, a: ctx.moisAn ?? 0 }) }
  return r.map((d) => ({ ...d, d: resoudre(d, ctx) }))
}
/** L'année n'est retenue que si elle est écrite, ou prouvée par le jour de la semaine et le document. */
function resoudre({ js, j, m, a }, ctx) {
  const n = js ? JOURS.findIndex((x) => x.startsWith(js)) : -1, bon = (d) => d && (n < 0 || semaine(d) === n)
  if (a) { const d = iso(a, m, j); return bon(d) ? d : '' }
  if (n >= 0) return [AN, AN + 1].map((x) => iso(x, m, j)).filter((d) => bon(d) && (ctx.annees.length === 2 ? d >= ctx.annees[0] + '-09' && d < ctx.annees[1] + '-09' : !ctx.annees.length || d.slice(0, 4) <= ctx.annees[0] + 1))[0] ?? ''
  if (!ctx.sur) return ''
  return ctx.annees.length === 2 ? iso(m >= 9 ? ctx.annees[0] : ctx.annees[1], m, j) : ctx.annees.length === 1 ? iso(ctx.annees[0], m, j) : ''
}
/** Années du document : son nom, son adresse, son titre. Un vieux document ne donne rien. */
export function anneesDe(nom, debut) {
  const t = nom + ' ' + debut, s = t.match(/\b(20[2-3]\d) ?[-–/] ?(20[2-3]\d|\d\d)\b/)
  if (s) { const a = +s[1], b = +s[2] < 100 ? 2000 + +s[2] : +s[2]; if (b === a + 1) return b >= AN ? [a, b] : null }
  const l = [...new Set([...t.matchAll(/\b(20[2-3]\d)\b/g)].map((m) => +m[1]))].filter((a) => a <= AN + 1)
  if (!l.length) return []
  const max = Math.max(...l)
  return max < AN ? null : [max]
}
const LIEU = /\b((?:grande )?salle [\p{L}\d'’ -]{3,40}|foyer [\p{L}'’ -]{3,30}|gymnase[\p{L}'’ -]{0,30}|stade[\p{L}'’ -]{0,30}|place [\p{L}'’ -]{3,30}|terrain [\p{L}'’ -]{3,30}|[ée]glise[\p{L}'’ -]{0,25}|espace [\p{L}'’ -]{3,30}|parc [\p{L}'’ -]{3,30})/iu
const FESTIF = /\b(lotos?|brocantes?|vide[ -]?(?:grenier|dressing|maison|jardin|jouet|atelier)s?|foires? (?:a tout|aux?)|bric a brac|braderies?|bourses? aux?|puces|kermesses?|carnaval|bals?|the dansant|repas|soiree|chasse aux oeufs|banquet|concours de|feu d'artifice|fete (?:du village|patronale|communale|foraine)|marche de noel)\b/
/** Dernier contrôle : un titre qui en est un, une saison possible, et une date voisine sûre. `seul` : cette date ne sert qu'à lui. */
export function sure(e, voisine, seul = true) {
  const t = plat(e.t), m = +e.d.slice(5, 7), an = t.match(/\b20\d\d\b/g)
  if (an && !an.includes(e.d.slice(0, 4)) && !(an.includes('2026') && m === 12)) return false
  if (/noel/.test(t) && m < 11 && !(m === 1 && +e.d.slice(8) < 10) || /telethon/.test(t) && m < 11 || /oeufs/.test(t) && (m < 3 || m > 5) || /carnaval/.test(t) && (m < 2 || m > 6) || /fete nationale|14 juillet/.test(t) && m !== 7 || /feu d'artifice/.test(t) && voisine && (m < 6 || m > 9)) return false
  if (/^[^a-z0-9«"]|\d{5}|\d\/\d\d?\/|>|^(theatre (?:de |des |du |municipal|simone)|salle|hall|contact|nocturne|par |dans le cadre|samedis|en lien|a un|secret|le )|(prevu|propose par|duree|soirs de spectacle|inter)$|\bles \d|\([^)]*$|«[^»]*$/.test(t)) return false
  const page = plat((e.u ?? '').split('?')[0].replace(/\/$/, '').split('/').pop() ?? '').replace(/[-_]/g, ' ')
  return !voisine || (seul && !/pdf/.test(page) && !!t.match(FESTIF) && page.includes(t.match(FESTIF)[0].replace('-', ' '))) // page consacrée à cette sortie
}
function nommer(l, dates) {
  let t = l; for (const d of [...dates].sort((a, b) => b.i - a.i)) if (t.length === plat(l).length) t = t.slice(0, d.i) + ' ' + t.slice(d.i + d.n)
  t = t.replace(/(?<!\p{L})(?:(?:de|à|a|dès|à partir de) )?\d{1,2} ?[hH](?: ?\d\d)?(?: ?(?:à|-|–|a) ?\d{1,2} ?[hH](?: ?\d\d)?)?(?!\p{L})/gu, ' ')
  const h = plat(l).match(/\b(1\d|2[0-3]|0?[6-9]) ?h ?([0-5]\d)?\b/), lieu = t.match(LIEU)?.[1]?.replace(/(?:[\s,;:–-]|(?<!\p{L})(?:à|a|de|dès|le|du)(?!\p{L}))+$/u, '').trim() ?? ''
  t = t.replace(/\b(?:de |à |a |à partir de |dès )?\d{1,2} ?[hH](?: ?\d\d)?(?: ?(?:à|-|–|a) ?\d{1,2} ?[hH](?: ?\d\d)?)?\b/g, ' ').replace(/\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|sam|dim)\b\.?/gi, ' ').replace(/\(\s*\)|\s+/g, ' ').replace(/^[\s:;,.•*–—|/-]+|[\s:;,.•*–—|/(-]+$/g, '').replace(/^(?:le|du|et|au|à|a|les)\b[\s:–-]*/i, '')
  if (lieu && t.length === plat(t).length) { const i = t.indexOf(lieu); if (i > 5 && EVT.test(plat(t.slice(0, i)))) t = t.slice(0, i).replace(/(?:[\s,;:–(-]|(?<!\p{L})(?:à|a|au|le|la|les|de|dans|sur|en|du|des)(?!\p{L}))+$/iu, '') }
  t = t.replace(/[\s,;:–-]*(?<!\p{L})(?:le|du|de|à|a|au|dès|et)(?!\p{L})(?=\s*(?:$|[,;:]))/giu, '').replace(/\s+([,;:])/g, '$1').trim()
  t = t.replace(/^[^\p{L}\d«"]+/u, '')
  const q = plat(t), k = q.match(EVT)
  if (!k || k.index > 24 || t.length > 75 || /^(categorie|decouvrez|chaque|que|qui|pour|avec|des|un|une)\b/.test(q)) return null
  if (/\b(nous|vous|notre|votre|il|elle|ils|on|sera|seront|aura|auront|est|sont|a ete|cette|ce|celebre|revient|organisent?|organisee?s?|accueillera|assurent|cloturer|voir|proposent?)\b/.test(q)) {
    const g = !/^(?:l'|la|le|les|un|une)?\s*(?:grand |super )?(?:loto|brocante|vide|foire a tout|kermesse|carnaval)/.test(q) ? '' : q.match(/^.*?(loto|brocante|vide[ -]?greniers?|foire a tout|kermesse|carnaval)/)?.[1] ?? ''
    if (!g) return null
    t = g.replace(/vide[ -]?greniers?/, 'vide-grenier').replace('foire a tout', 'foire à tout')
  }
  if (/^(theatre|spectacles?|expositions?|concerts?|randonnees?|festival|brocante de|fete de la|fete (?:de|du|des))$/.test(plat(t)) || /(?<!\p{L})(du|de|des|la|le|les|et|au|aux|à|l'|d')$/iu.test(t) || /\d{1,2} (?:janv|fev|mars|avril|mai|juin|juil|aout|sept|oct|nov|dec)/.test(plat(t)) || /: :/.test(t)) return null
  t = t.replace(/\b(?:en savoir plus|lire la suite|info à venir)\b/gi, '').replace(/[»\s]+$/, (x) => (t.includes('«') ? x : '')).replace(/^(?:N )?(?:Du )?•\s*|^prochaine? /i, '').replace(/ ?[-–] ?P\.\d.*$|:? ?tarifs? ?:.*$/i, '').replace(/[\s:;,•–-]+$/, '').trim()
  if (t.length < 4) return null
  t = propreTitre(t).slice(0, 90); if (t === t.toUpperCase()) t = t.toLowerCase()
  return { t: t[0].toUpperCase() + t.slice(1), h: h ? h[1].padStart(2, '0') + ':' + (h[2] ?? '00') : '', l: lieu.slice(0, 45) }
}
export function extraire(texte, nom = '') {
  const annees = anneesDe(nom, texte.slice(0, 600)); if (!annees) return []
  const L = texte.split(/\n/).flatMap((l) => { const c = l.split(/ {3,}|\t|\|/).map((x) => x.trim()).filter(Boolean); return c.length > 1 && c.length < 6 && datesDe(c[0], { annees }).length && c[0].length < 45 ? [c.join(' : ')] : c }).filter((l) => l.length < 400)
  // « Calendrier des fêtes 2027 », « Saison 2026-2027 » : tout le document parle de cette période.
  const sur = /(calendrier|agenda|programme|saison|manifestations|festivites|animations)[^\n]{0,40}20[23]\d/.test(plat(nom + ' ' + texte.slice(0, 600))) && !/bulletin|magazine|journal|gazette/.test(plat(nom)) && !(annees.length === 1 && annees[0] === AN && JOUR.slice(5) > '12-01')
  const ctx = { annees, sur, mois: 0, moisAn: 0 }, r = [], seule = (l) => l !== undefined && l.length < 48 && !EVT.test(plat(l)) && datesDe(l, { annees }).length === 1 && /20\d\d|\b(lun|mar|mer|jeu|ven|sam|dim)/.test(plat(l))
  for (let i = 0; i < L.length; i++) {
    const l = L[i], p = plat(l), tete = p.match(new RegExp(`^[^a-z]*${reM}\\b[^a-z\\d]*(20\\d\\d)?[^a-z\\d]*$`))
    if (tete) { ctx.mois = mois(tete[1]); ctx.moisAn = +(tete[2] ?? 0); continue }
    if (!EVT.test(p) || NON.test(p)) { if (l.length > 160) ctx.mois = 0; continue }
    let dates = datesDe(l, ctx), src = dates
    if (!dates.length) {
      const h1 = seule(L[i - 1]) ? i - 1 : seule(L[i - 2]) && !datesDe(L[i - 1], { annees }).length && !EVT.test(plat(L[i - 1])) ? i - 2 : -1
      if (h1 >= 0 && seule(L[i + 1])) continue
      if (h1 >= 0) dates = datesDe(L[h1], { annees }); else if (seule(L[i + 1])) dates = datesDe(L[i + 1], { annees }); else continue
      src = []
    }
    if (dates.length > 3) continue
    const n = nommer(l, src); if (!n || n.t.length < 4 || !src.length && !/^[^\p{L}]*[\p{Lu}\d]/u.test(l)) continue
    for (const d of dates.length > 1 && l.length > 110 ? [] : dates) if (d.d && d.d >= JOUR && Date.parse(d.d) < Date.parse(JOUR) + 400 * 864e5) { const f = d.f > d.j && d.f - d.j < 5 ? iso(+d.d.slice(0, 4), d.m, d.f) : ''; r.push({ ...n, d: d.d, f, brut: l.slice(0, 160), v: !src.length }) }
  }
  return r
}

/* ------ Affiches ------ */
const NOMS = [[/super loto/, 'Super loto'], [/grand loto/, 'Grand loto'], [/\blotos?\b/, 'Loto'], [/vide[ -]?greniers?/, 'Vide-grenier'], [/brocantes?/, 'Brocante'], [/foire a tout/, 'Foire à tout'], [/vide[ -]?dressing/, 'Vide-dressing'], [/bric[ -]a[ -]brac/, 'Bric-à-brac'], [/bourse aux jouets/, 'Bourse aux jouets'], [/bourse aux vetements/, 'Bourse aux vêtements'], [/bourse aux livres/, 'Bourse aux livres'], [/bourse aux plantes/, 'Bourse aux plantes'], [/bourse aux velos/, 'Bourse aux vélos'], [/braderie/, 'Braderie'], [/marche de noel/, 'Marché de Noël'], [/chasse aux oeufs/, 'Chasse aux œufs'], [/the dansant/, 'Thé dansant'], [/repas dansant/, 'Repas dansant'], [/soiree dansante/, 'Soirée dansante'], [/concours de belote/, 'Concours de belote'], [/concours de petanque/, 'Concours de pétanque'], [/kermesse/, 'Kermesse'], [/\bcarnaval\b/, 'Carnaval'], [/fete du village/, 'Fête du village'], [/fete de la musique/, 'Fête de la musique'], [/feu d'artifice/, "Feu d'artifice"]]
/** Une affiche annonce une seule sortie, à une seule date. Au moindre doute, rien. `recente` : mise en ligne depuis moins de dix mois. */
export function affiche(texte, recente) {
  const p = plat(texte.replace(/\n/g, ' ; ')), noms = NOMS.filter(([x]) => x.test(p)).map((x) => x[1])
  if (!noms.length || p.length > 2500 || /annul|report[ee]/.test(p)) return null
  const ctx = { annees: [], sur: false }, brutes = datesDe(p, ctx).filter((x) => !/(?:avant|jusqu'au|limite|inscriptions?|reservations?)[^;]{0,25}$|\bau (?:\w+ )?$/.test(p.slice(Math.max(0, x.i - 40), x.i)))
  const an = [...new Set([...p.matchAll(/\b(20[1-3]\d)\b/g)].map((m) => m[1]))]
  const l = brutes.map((x) => {
    if (!x.js && !x.a) return ''
    if (x.a) return x.d // le jour de la semaine, s'il est écrit, doit concorder
    if (an.length === 1) { const d = iso(+an[0], x.m, x.j); return d && semaine(d) === JOURS.findIndex((y) => y.startsWith(x.js)) ? d : '' }
    return an.length || !recente ? '' : x.d
  })
  const bonnes = [...new Set(l.filter(Boolean))]
  if (bonnes.length !== 1 || l.some((d) => !d) && new Set(brutes.map((x) => x.m * 100 + x.j)).size > 1) return null
  const d = bonnes[0]; if (d < JOUR || Date.parse(d) > Date.parse(JOUR) + 400 * 864e5) return null
  const x = brutes[l.indexOf(d)], f = x.f > x.j && x.f - x.j < 4 ? iso(+d.slice(0, 4), x.m, x.f) : ''
  const h = p.match(/\b(?:a partir de|des|de|a|ouverture[^;\d]{0,20}) ?(0?[6-9]|1\d|2[0-2]) ?h(?:eures)? ?([0-5]\d)?\b/)
  const [n, suite] = noms.filter((y) => !(y === 'Loto' && noms.some((z) => /\bloto$/.test(z))))
  return { t: suite && suite !== n && !/loto/i.test(suite) ? `${n} et ${suite[0].toLowerCase() + suite.slice(1)}` : n, d, f, h: h ? h[1].padStart(2, '0') + ':' + (h[2] ?? '00') : '', l: '' }
}
const lancer = promisify(execFile), CACHE = 'sources/affiches.json', deja = existsSync(CACHE) ? lireJson(CACHE) : {}, lues = {}
let places = 4; const attente = [] // quatre lectures à la fois
async function lireImage(octets) {
  if (places) places--; else await new Promise((ok) => attente.push(ok))
  const f = `/tmp/aff-${createHash('md5').update(octets).digest('hex')}`
  try {
    writeFileSync(f, octets)
    const { stdout } = await lancer('identify', ['-format', '%w %h\n', f + '[0]'], { timeout: 20000 }); const [w, h] = stdout.split(/\s+/).map(Number)
    if (Math.min(w, h) < 280 || w * h > 6e7) return ''
    await lancer('convert', [f + '[0]', '-background', 'white', '-alpha', 'remove', '-resize', '1800x2400', '-colorspace', 'Gray', '-normalize', f + '.png'], { timeout: 40000 })
    const lu = await Promise.all([['--psm', '3'], ['--psm', '11']].map((o) => lancer('tesseract', [f + '.png', '-', '-l', 'fra', ...o], { timeout: 90000, env: { ...process.env, OMP_THREAD_LIMIT: '1' } }).then((x) => x.stdout, () => '')))
    return lu
  } catch { return '' } finally { rmSync(f, { force: true }); rmSync(f + '.png', { force: true }); const s = attente.shift(); if (s) s(); else places++ }
}
/** Deux lectures de la même image doivent dire la même date. */
export function accorder(textes, recente) {
  const r = textes.map((t) => affiche(t, recente)).filter(Boolean)
  return r.length && r.every((x) => x.d === r[0].d) ? r.sort((a, b) => !!b.h - !!a.h || b.t.length - a.t.length)[0] : null
}
/** Images de la page qui peuvent être une affiche : pas les logos, bandeaux ni photos de blasons. */
const imagesDe = (h, base) => { const $ = cheerio.load(h), l = new Map(); $('header,nav,footer').remove(); const pose = (u, n) => { try { const x = new URL(u, base); x.hash = ''; if (/\.(jpe?g|png|webp)$/i.test(x.pathname) && !/logo|blason|icon|picto|banniere|bandeau|header|avatar|sprite|favicon/i.test(x.pathname)) { const cle = x.href.replace(/-\d{2,4}x\d{2,4}(?=\.\w+$)/, ''); if (!l.has(cle)) l.set(cle, plat(n + ' ' + decodeURIComponent(cle.split('/').pop().replace(/%(?![0-9a-f]{2})/gi, ''))).replace(/[-_]/g, ' ')) } } catch { /* adresse mal écrite */ } }
  $('a[href]').each((_, a) => pose($(a).attr('href'), $(a).text() + ' ' + ($(a).attr('title') ?? ''))); $('img').each((_, i) => { const e = $(i); pose(e.attr('data-src') || e.attr('data-lazy-src') || e.attr('src') || '', (e.attr('alt') ?? '') + ' ' + (e.attr('title') ?? '')) }); return [...l] }

/* ------ Lecture des sites ------ */
async function lire(url, bin = false) {
  const r = await fetch(url, { redirect: 'follow', signal: AbortSignal.timeout(bin ? 60000 : 20000), headers: { 'user-agent': AGENT, accept: '*/*' } }), type = r.headers.get('content-type') ?? ''
  if (+(r.headers.get('content-length') ?? 0) > 40e6) { r.body?.cancel(); return { ok: false } }
  return bin || /pdf/.test(type) ? { ok: r.ok, url: r.url, pdf: /pdf/.test(type), octets: Buffer.from(await r.arrayBuffer()), modifie: r.headers.get('last-modified') ?? '' } : { ok: r.ok, statut: r.status, url: r.url, corps: await r.text() }
}
async function robots(origine) {
  const { ok, statut, corps = '' } = await lire(origine + '/robots.txt')
  if (statut === 404 || statut === 410 || /<html/i.test(corps)) return () => true
  if (!ok) return () => false
  let actif = false, entete = false; const regles = []
  for (const l of corps.split(/\r?\n/)) { const m = l.replace(/#.*/, '').match(/^\s*([\w-]+)\s*:\s*(.*?)\s*$/); if (!m) continue; const k = m[1].toLowerCase(); if (k === 'user-agent') { const c = m[2] === '*' || /mairiabot/i.test(m[2]); actif = entete ? actif || c : c; entete = true } else { entete = false; if (actif && (k === 'disallow' || k === 'allow') && m[2]) regles.push([k === 'allow', m[2]]) } }
  const re = (p) => new RegExp('^' + p.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$'))
  return (u) => { const x = new URL(u), c = x.pathname + x.search; const g = regles.filter(([, p]) => re(p).test(c)).sort((a, b) => b[1].length - a[1].length || b[0] - a[0])[0]; return !g || g[0] }
}
const CAL = /calendrier|agenda|manifestation|festivite|\bfetes?\b|animations?\b|programme|evenement/, BUL = /bulletin|journal|gazette|magazine|publication|lettre d'info|infos? municipal|echo|flash|le petit/, PAS = /scolaire|collecte|dechet|ordures|chasse|conseil municipal|deliberation|menu|inscription|formulaire|tarif|reglement|location|elections?|travaux|recensement|vaccin/
const texteHtml = (h) => { const $ = cheerio.load(h); $('script,style,noscript,nav,footer,form,select,iframe,svg').remove(); $('br,p,li,tr,h1,h2,h3,h4,h5,h6,div,article,section').each((_, x) => { $(x).append('\n') }); $('td,th').each((_, x) => { $(x).append('   ') }); return $('body').text().replace(/[^\S\n]*\n[^\S\n]*/g, '\n').replace(/\n+/g, '\n').replace(/\u00a0/g, ' ') }
const textesPdf = (o) => { writeFileSync('/tmp/' + process.pid + '.pdf', o); const f = '/tmp/' + process.pid + '.pdf'; return [['-layout'], []].map((a) => { try { return execFileSync('pdftotext', [...a, f, '-'], { maxBuffer: 5e7, timeout: 60000, stdio: ['ignore', 'pipe', 'ignore'] }).toString() } catch { return '' } }) }
const liensDe = (h, base) => { const $ = cheerio.load(h), l = new Map(); $('a[href]').each((_, a) => { try { const u = new URL($(a).attr('href'), base); u.hash = ''; const n = plat(($(a).text() || $(a).attr('title') || $(a).find('img').attr('alt') || '').slice(0, 160)); if (/^https?:$/.test(u.protocol) && !l.has(u.href)) l.set(u.href, n) } catch { /* lien mal écrit */ } }); return [...l] }

async function commune(c) {
  const res = [], notes = []; let libre, accueil
  try { libre = await robots(new URL(c.site).origin).catch(async () => { await attendre(15000); return robots(new URL(c.site).origin) }); if (!libre(c.site)) return { res, note: 'refusé' }; accueil = await lire(c.site).catch(() => ({ ok: false })); if (!accueil.ok) { await attendre(20000 + Math.random() * 30000); accueil = await lire(c.site) } if (!accueil.ok) throw new Error(accueil.statut) } catch (e) { return { res, note: 'injoignable ' + (e.cause?.code ?? e.message) } }
  // Un document hébergé ailleurs suit les règles de son hébergeur.
  const ailleurs = new Map(), permis = async (u) => { if (meme(u)) return libre(u); const o = new URL(u).origin; if (!ailleurs.has(o)) ailleurs.set(o, robots(o).catch(() => () => false)); return (await ailleurs.get(o))(u) }
  const hote = new URL(accueil.url).hostname.replace(/^www\./, ''), meme = (u) => new URL(u).hostname.replace(/^www\./, '') === hote
  if (/casino|slot|togel|poker|judi|\bbet\b/i.test(accueil.corps.match(/<title[^>]*>([\s\S]*?)<\/title>/i)?.[1] ?? '')) return { res, note: 'détourné' }
  const fiche = existsSync(`v1/c/${c.code}.json`) ? lireJson(`v1/c/${c.code}.json`).contenus?.rubriques ?? {} : {}
  const connus = ['publications', 'associations', 'decouvrir', 'salles'].flatMap((k) => [...(k === 'publications' ? fiche[k]?.liens ?? [] : []), ...(fiche[k]?.docs ?? [])]).map((x) => [x.url, plat(x.nom)])
  const pages = new Map(), docs = new Map(), score = (n, u) => { const t = n + ' ' + plat(decodeURIComponent(u.split('/').slice(3).join(' ').replace(/%(?![0-9a-f]{2})/gi, '')).replace(/[-_+.]/g, ' ')); if (PAS.test(n) || PAS.test(t) && !CAL.test(n)) return 0; const ancien = [...t.matchAll(/\b(20[012]\d)\b/g)].map((m) => +m[1]); if (ancien.length && Math.max(...ancien) < AN) return 0; return (CAL.test(n) ? 3 : 0) + (BUL.test(n) ? 2 : 0) + (CAL.test(t) || BUL.test(t) ? 1 : 0) + (new RegExp(`${AN}|${AN + 1}`).test(t) ? 2 : 0) }
  const trier = (l) => { for (const [u, n] of l) { const s = score(n, u); if (!s) continue; if (/\.pdf($|\?)|download|telecharg|\/media\/|wp-content\/uploads/i.test(u) && !/\.(jpe?g|png|webp|gif|docx?|xlsx?|zip)$/i.test(u)) { if (!docs.has(u)) docs.set(u, [s, n]) } else if (meme(u) && !/\.(jpe?g|png|webp|gif|docx?|ics|zip)$/i.test(u) && !pages.has(u)) pages.set(u, s) } }
  trier(liensDe(accueil.corps, accueil.url)); trier(connus)
  const garder = (l, u) => { for (const e of l) if (sure({ ...e, u }, e.v, l.filter((x) => x.v && x.d === e.d && x.t !== e.t).length === 0) && !res.some((x) => x.d === e.d && (cleTitre(x.t).slice(0, 5) === cleTitre(e.t).slice(0, 5) || plat(x.t).match(EVT)?.[0].slice(0, 5) === plat(e.t).match(EVT)?.[0].slice(0, 5)))) res.push({ ...e, u }) }
  garder(extraire(texteHtml(accueil.corps)), accueil.url)
  const images = new Map(), noter = (h, u, bonus) => { for (const [i, nom] of imagesDe(h, u)) { const an = [...(nom + ' ' + i).matchAll(/(?<!\d)(20[12]\d)(?!\d)/g)].map((m) => +m[1]), s = (FESTIF.test(nom) ? 6 : 0) + (/affiche|flyer|programme|fete|comite/.test(nom) ? 3 : 0) + bonus; if (an.length && Math.max(...an) < AN) continue; if (s && !images.has(i)) images.set(i, [s, u]) } }
  noter(accueil.corps, accueil.url, 2)
  const vues = new Set([accueil.url, c.site]); let n = 0
  while (n < 9) { const [u] = [...pages].filter(([x]) => !vues.has(x)).sort((a, b) => b[1] - a[1])[0] ?? []; if (!u) break; vues.add(u); if (!libre(u)) continue; n++; try { await attendre(500); const p = await lire(u); if (p.pdf) docs.set(u, [3, '']); else if (p.ok) { garder(extraire(texteHtml(p.corps)), p.url); noter(p.corps, p.url, CAL.test(plat(p.url)) ? 2 : 1); if (n < 7) trier(liensDe(p.corps, p.url)) } } catch { /* page injoignable */ } }
  let k = 0
  for (const [u, [, nom]] of [...docs].sort((a, b) => b[1][0] - a[1][0]).slice(0, 7)) { try { if (!(await permis(u))) continue; await attendre(500); const p = await lire(u, true); if (!p.ok || p.octets.subarray(0, 4).toString() !== '%PDF') continue; k++; const lus = textesPdf(p.octets), rec = Date.now() - Date.parse(p.modifie) < 300 * 864e5; const af = lus[0].length < 2500 && accorder(lus, rec); if (af && !res.some((x) => x.d === af.d)) { res.push({ ...af, u, brut: 'PDF affiche' }); continue } for (const t of lus) garder(extraire(t, nom + ' ' + decodeURIComponent(u.split('/').pop().replace(/%(?![0-9a-f]{2})/gi, '')).replace(/[-_+.]/g, ' ')), u) } catch { /* document illisible */ } }
  let ni = 0, na = 0
  for (const [i, [, page]] of [...images].sort((a, b) => b[1][0] - a[1][0]).slice(0, 10)) {
    const c5 = createHash('md5').update(i).digest('hex').slice(0, 12)
    try {
      if (!(c5 in deja)) {
        if (!(await permis(i))) continue
        await attendre(400); const p = await lire(i, true); if (!p.ok || p.octets.length < 25000) { lues[c5] = 0; continue }
        ni++; const dansUrl = i.match(/\/(20\d\d)\/(\d\d)\//), mis = dansUrl ? Date.parse(`${dansUrl[1]}-${dansUrl[2]}-01`) : Date.parse(p.modifie), t = await lireImage(p.octets)
        lues[c5] = (t && accorder(t, Date.now() - mis < 300 * 864e5)) || 0; if (process.env.ESSAI && t) console.log('@I', c.nom, '|', lues[c5] ? `${lues[c5].d} ${lues[c5].h} ${lues[c5].t}` : '-', '|', NOMS.some(([x]) => x.test(plat(t.join(' ')))) ? plat(t[0]).slice(0, 260) : '', '|', i.slice(0, 150))
      } else lues[c5] = deja[c5]
      const e = lues[c5]; if (e && e.d >= JOUR) { na++; if (!res.some((x) => x.d === e.d && (plat(x.t).match(FESTIF)?.[0].slice(0, 4) === plat(e.t).match(FESTIF)?.[0].slice(0, 4)))) res.push({ ...e, u: page, brut: 'AFFICHE ' + i }) }
    } catch { /* image illisible */ }
  }
  return { res, note: `${n} pages, ${k} PDF, ${ni} images lues, ${na} affiches` }
}

if (process.argv[1]?.endsWith('calendriers.mjs')) {
  const communes = communesDe().filter((c) => c.site && (!process.env.LISTE || process.env.LISTE.split(',').includes(c.nom))).filter((_, i) => !process.env.PART || i % 6 === +process.env.PART), file = [...communes], F = 'sources/calendriers-fetes.json', avant = existsSync(F) ? lireJson(F).evenements : [], tout = []
  const finir = async () => { for (let c; (c = file.shift()); ) { const r = await Promise.race([commune(c), attendre(600000).then(() => ({ res: [], note: 'injoignable trop long' }))]).catch((e) => ({ res: [], note: 'injoignable ' + e.message })); if (/^injoignable/.test(r.note)) tout.push(...avant.filter((e) => e.c === c.code && e.d >= JOUR)); else tout.push(...r.res.map((e) => ({ ...e, c: c.code }))); console.log(`@ ${c.nom} : ${r.res.length} [${r.note}]`); for (const e of r.res) console.log('@E', c.nom, '|', e.d, e.f, e.h, '|', e.t, '|', e.l, '|', e.brut, '|', e.u.slice(0, 110)) } }
  await Promise.all(Array.from({ length: 16 }, finir))
  tout.sort((a, b) => a.d.localeCompare(b.d) || a.c.localeCompare(b.c))
  console.log('@ TOTAL', tout.length, 'dans', new Set(tout.map((e) => e.c)).size, 'communes')
  if (tout.length < avant.filter((e) => e.d >= JOUR).length * 0.5) { console.log('Chute anormale : rien n\'est écrit.'); process.exit(1) }
  ecrireJson(CACHE, lues)
  ecrireJson(F, { date: JOUR, evenements: tout.map(({ brut, v, ...e }) => e) })
  process.exit(0)
}
