// Surveille les données en ligne : trop vieilles, trop maigres, ou robot en échec. Écrit veille.md s'il y a un souci.
import { existsSync, readdirSync, writeFileSync } from 'node:fs'
import { lireJson } from './outils.mjs'
const jour = process.env.JOUR ?? new Date().toISOString().slice(0, 10)
const age = (d) => Math.round((Date.parse(jour) - Date.parse(d.length === 7 ? d + '-01' : d)) / 864e5)
const soucis = [], bilan = []
/** Âge toléré : le rythme du robot, plus un passage manqué. */
function suivre(nom, robot, dates, max) {
  const l = dates.filter(Boolean).sort(), vieux = l.filter((d) => age(d) > max).length
  if (!l.length) return soucis.push(`**${nom}** : aucune donnée. Robot : ${robot}.`)
  bilan.push(`${nom} : ${l.at(-1)}${vieux ? `, ${vieux} fichier(s) en retard` : ''}`)
  if (age(l.at(-1)) > max) soucis.push(`**${nom}** : rien de neuf depuis le ${l.at(-1)}. Robot : ${robot}.`)
  else if (vieux > l.length * 0.25) soucis.push(`**${nom}** : ${vieux} fichiers sur ${l.length} en retard. Robot : ${robot}.`)
}
const tous = (d, f) => (existsSync('v1/' + d) ? readdirSync('v1/' + d).map((x) => f(lireJson(`v1/${d}/${x}`))) : [])
suivre('Actualités des communes', 'Infos du jour', tous('actus', (x) => x.lu), 4)
suivre('Sorties', 'Infos du jour', tous('evenements', (x) => x.date), 2)
suivre('Commerces', 'Infos du jour', tous('commerces', (x) => x.date), 16)
suivre('Soignants', 'Professionnels de santé', tous('sante', (x) => x.date), 22)
suivre('Fiches des communes', 'Fiches des communes', tous('c', (x) => x.contenus?.date), 16)
suivre('Ramassages', 'Calendriers de ramassage', [lireJson('sources/collectes.json').date], 9)
suivre('Artisans', 'Artisans (Sirene)', [lireJson('sources/artisans.json').edition], 70)
suivre('Permis', 'Cadastre et permis', tous('permis', (x) => x.edition), 100)

// Calendriers bientôt finis : la suite sera affichée « à confirmer ».
const fins = tous('collectes', (x) => x).filter((x) => x.collectes.length).map((x) => [x.source.n, x.collectes.reduce((m, y) => (y.type === 'ordures' && y.confirmeJusque > m ? y.confirmeJusque : m), '')])
const parSource = {}
for (const [n, f] of fins) { const p = (parSource[n] ??= [0, 0]); p[1]++; if (f && age(f) > -10) p[0]++ }
const bientot = Object.entries(parSource).filter(([, [n]]) => n)
bilan.push(`Calendriers finissant sous 10 jours : ${bientot.reduce((s, [, [n]]) => s + n, 0)} sur ${fins.length}`)
if (bientot.length) soucis.push(`**Calendriers de ramassage à renouveler** : ${bientot.map(([n, [a, b]]) => `${n} (${a} sur ${b})`).join(', ')}. Les dates suivantes sont affichées « à confirmer ».`)

// Dernier passage de chaque robot.
const { GH_TOKEN, GITHUB_REPOSITORY } = process.env
if (GH_TOKEN) {
  const api = async (u) => { const r = await fetch(`https://api.github.com/repos/${GITHUB_REPOSITORY}/${u}`, { headers: { authorization: `Bearer ${GH_TOKEN}`, accept: 'application/vnd.github+json' } }); if (!r.ok) throw new Error(`${u} ${r.status}`); return r.json() }
  for (const w of (await api('actions/workflows?per_page=100')).workflows) {
    if (!existsSync(w.path) || w.path.endsWith('veille.yml')) continue
    if (w.state !== 'active') { soucis.push(`**${w.name}** : robot arrêté par GitHub (${w.state}).`); continue }
    const [p] = (await api(`actions/workflows/${w.id}/runs?branch=main&status=completed&per_page=1`)).workflow_runs
    if (p) bilan.push(`${w.name} : ${p.conclusion} le ${p.created_at.slice(0, 10)}`)
    if (p && !['success', 'skipped', 'cancelled'].includes(p.conclusion)) soucis.push(`**${w.name}** : le dernier passage a échoué le ${p.created_at.slice(0, 10)}. [Voir](${p.html_url})`)
  }
}
console.log(bilan.map((x) => '@ ' + x).join('\n')); console.log(soucis.length ? '@ SOUCIS\n' + soucis.join('\n') : '@ Tout va bien')
if (soucis.length) writeFileSync('veille.md', soucis.map((x) => '- ' + x).join('\n') + '\n')
