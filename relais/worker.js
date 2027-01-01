// Relais KoiKan (Cloudflare Workers). L'appli demande ici l'actualisation d'une commune ; le relais lance le robot sur GitHub.
// La clé GitHub reste dans les « secrets » de Cloudflare (GITHUB_TOKEN) : elle n'est ni dans ce fichier, ni dans l'appli.
// Aucune donnée personnelle : seul le numéro public de la commune arrive, et rien n'est enregistré.
const DEPOT = 'geny-agencement/mairia-donnees', AGE = 48 * 3600000, PAUSE = 1800
const ENTETES = { 'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET, POST, OPTIONS', 'content-type': 'application/json; charset=utf-8' }
const dire = (corps, status = 200) => new Response(typeof corps === 'string' ? corps : JSON.stringify(corps), { status, headers: { ...ENTETES, 'cache-control': 'no-store' } })

export default {
  async fetch(demande, env) {
    if (demande.method === 'OPTIONS') return new Response(null, { status: 204, headers: ENTETES })
    const chemin = new URL(demande.url).pathname
    if (chemin === '/') return dire({ etat: env.GITHUB_TOKEN ? 'pret' : 'cle manquante' })
    const code = chemin.match(/^\/c\/(\d[\dAB]\d{3})$/)?.[1]
    if (!code || (demande.method !== 'GET' && demande.method !== 'POST')) return dire({ etat: 'inconnu' }, 404)
    const github = (u, o = {}) => fetch('https://api.github.com/repos/' + DEPOT + u, { ...o, headers: { authorization: 'Bearer ' + env.GITHUB_TOKEN, 'user-agent': 'KoiKan-relais', 'x-github-api-version': '2022-11-28', accept: 'application/vnd.github.raw+json', ...o.headers } })
    try {
      const r = await github(`/contents/v1/actus/${code}.json`)
      if (r.status === 404) return dire({ etat: 'inconnu' }, 404)
      if (!r.ok) return dire({ etat: 'indisponible' }, 502)
      const texte = await r.text()
      if (demande.method === 'GET') return dire(texte)
      const { lu, essai } = JSON.parse(texte)
      // « lu » : dernière lecture réussie ; « essai » : dernière tentative. Un site en panne n'est pas relu à chaque visite.
      const dernier = [lu, essai].filter(Boolean).sort().at(-1)
      if (!dernier || Date.now() - Date.parse(dernier) < AGE) return dire({ etat: 'a jour' })
      // Plusieurs voisins au même moment : une seule lecture.
      const cle = new Request('https://koikan.invalid/demande/' + code)
      if (await caches.default.match(cle)) return dire({ etat: 'en cours' }, 202)
      const l = await github('/actions/workflows/demande.yml/dispatches', { method: 'POST', body: JSON.stringify({ ref: 'main', inputs: { commune: code } }) })
      if (!l.ok) return dire({ etat: 'indisponible' }, 502)
      await caches.default.put(cle, new Response('1', { headers: { 'cache-control': 'max-age=' + PAUSE } }))
      return dire({ etat: 'en cours' }, 202)
    } catch { return dire({ etat: 'indisponible' }, 502) }
  },
}
