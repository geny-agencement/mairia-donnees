// Nettoie sources/rubriques.json : intitulés parasites, doublons, documents périmés ou mal classés.
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const norme = (s) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().replace(/[-'’_]/g, ' ').replace(/\s+/g, ' ').trim()
const titre = (s) => {
  let t = s.replace(/remove red eye|file download|&[a-z]+;|\p{Extended_Pictographic}|\uFE0F/giu, ' ').replace(/\s*\[?\.{3}\]?\s*$|…$/, '').replace(/\s*\(pdf\)|[,.]?\s*pdf$|\s*compressed$|\(\d\)$|-\d$/gi, '').replace(/^[\s–—:;.•>-]+|[\s:;>–—-]+$/g, '').replace(/\s+/g, ' ').trim()
  if (t.length > 72) t = t.slice(0, 72).replace(/\s\S*$/, '') + '…'
  // Tout en capitales : plus lisible en minuscules, sauf les sigles.
  if (t.length > 6 && t === t.toUpperCase() && /[A-Z]{4}/.test(t)) t = t.toLowerCase().replace(/\b(pv|plu|plui|padd|oap|ppri|ccas|cias|cm|cr)\b/g, (x) => x.toUpperCase())
  t = t.replace(/^(odj|ojcm)( cm)?( du)?(?=\s)/i, 'Ordre du jour du conseil,').replace(/\b(\d{1,2})[ .](\d{2})[ .](20\d\d)\b/g, '$1/$2/$3')
  return t && t[0].toUpperCase() + t.slice(1)
}
const MAUVAIS_LIEN = { demarches: /dommages|secheresse|resultats? d/, intercommunalite: /plan local|urbanisme|petite enfance/, salles: /skatepark|loisirs pres/, solidarite: /commissions ccas|conseil consultatif/, publications: /inscription/, decouvrir: /chenilles|projet|journees du patrimoine 20/, commerces: /quelles demarches/, urbanisme: /^nouveaux|^nouvelle/, transports: /^nouvelle|subway/, ecole: /^transports?/ }
const VAGUE = /^(ici|en cliquant ici|formulaire ici|le guide|guide|reglement|annexe|photos?|le rapport|telecharger|consultez ce document|programme.*pdf|document|affiche|lien|fichier|version|avis|convocation)$|https?:|^skm|scan|tampon|signe\b|[ãâ]\S*[âã]|^\d+$|convocation|nominati|subvention|^listes? (pour|des eleves|dossiers|des dossiers)|listes? (de |des |d )?(dossiers|affichage|decisions? d urba|permis)|dossiers (traites|deposes)|\b(madame|monsieur|mme|mlle)\b|membres|proclamation|scrutin|arr?ete|^ar \d/
const MINIMUM = { conseil: 2025, ecole: 2025, salles: 2020, publications: 2023, transports: 2024, demarches: 2020, solidarite: 2020 }
const DOCS_MAX = { conseil: 6, urbanisme: 8 }
const annee = (s) => Math.max(0, ...[...s.matchAll(/20[012]\d/g)].map((m) => +m[0]).filter((a) => a <= 2027))
const casse = (n) => n.toLowerCase().replace(/(^|[\s'-])(\p{L})/gu, (_, a, b) => a + b.toUpperCase()).replace(/\b(De|Du|Des|La|Le)\b(?=\s)/g, (x) => x.toLowerCase())

export function nettoyer(d) {
  for (const c of Object.values(d.communes)) {
    if (c.maire) c.maire.nom = casse(c.maire.nom).replace(/^./, (x) => x.toUpperCase())
    for (const e of c.ecoles ?? []) { e.nom = titre(e.nom).replace(/^Ecole/, 'École').replace(/^École (primaire|elementaire|maternelle)$/i, (_, t) => `École ${t.replace('elementaire', 'élémentaire')}`); e.tel = e.tel.replace(/\D/g, '').replace(/(\d\d)(?=\d)/g, '$1 ') }
    for (const [cle, r] of Object.entries(c.rubriques)) {
      const noms = new Set()
      const unique = (l) => { const n = norme(l.nom); return n.length > 2 && !noms.has(n) && noms.add(n) }
      r.liens = r.liens.filter((l) => !MAUVAIS_LIEN[cle]?.test(norme(l.nom))).map((l) => ({ nom: titre(l.nom), url: l.url })).filter(unique).slice(0, 3)
      r.docs = !r.liens.length ? [] : r.docs
        .filter((l) => !VAGUE.test(norme(l.nom)) && !/Ã|Â/.test(l.nom))
        .filter((l) => { const a = annee(l.nom + ' ' + l.url); return !a || a >= (MINIMUM[cle] ?? 0) })
        .map((l) => ({ nom: titre(l.nom), url: l.url })).filter((l) => l.nom.length > 3).filter(unique).slice(0, DOCS_MAX[cle] ?? 5)
      if (!r.liens.length) delete c.rubriques[cle]
    }
  }
  return d
}
const F = 'sources/rubriques.json'
if (process.argv[1] === fileURLToPath(import.meta.url)) writeFileSync(F, JSON.stringify(nettoyer(JSON.parse(readFileSync(F, 'utf8'))), null, 0) + '\n')
