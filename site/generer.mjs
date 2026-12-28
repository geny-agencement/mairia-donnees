// Écrit le site dans _site/. Produit par le dépôt de l'appli (npm run web) : ne pas modifier ici.
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { pages } from './pages.mjs'
rmSync('_site', { recursive: true, force: true }); cpSync('site/fixe', '_site', { recursive: true })
const lire = (c) => (existsSync('v1/' + c) ? JSON.parse(readFileSync('v1/' + c, 'utf8')) : null)
const { fichiers } = pages({ codes: ["78557","78269","78517","28140","28085"], lire, complet: false, indexable: false, adresse: "https://geny-agencement.github.io/mairia-donnees", apk: "" })
for (const [chemin, texte] of fichiers) { mkdirSync('_site/' + chemin.replace(/[^/]*$/, ''), { recursive: true }); writeFileSync('_site/' + chemin, texte) }
console.log(fichiers.length, 'fichiers')
