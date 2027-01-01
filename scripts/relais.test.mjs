// node --test scripts/relais.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import relais from '../relais/worker.js'
const jour = (n) => new Date(Date.now() - n * 864e5).toISOString().slice(0, 10)
function monde(fiche, statut = 200) {
  const lances = [], boite = new Map()
  globalThis.caches = { default: { match: async (r) => boite.get(r.url), put: async (r, x) => void boite.set(r.url, x) } }
  globalThis.fetch = async (u, o) => { if (u.includes('dispatches')) { lances.push(JSON.parse(o.body)); return new Response(null, { status: 204 }) } return new Response(JSON.stringify(fiche), { status: statut }) }
  return lances
}
const appel = (chemin, method = 'POST') => relais.fetch(new Request('https://r.dev' + chemin, { method }), { GITHUB_TOKEN: 'x' })
test('une info de plus de 48 h lance une seule lecture', async () => {
  const l = monde({ lu: jour(3), actus: [] })
  assert.equal((await appel('/c/78557')).status, 202); assert.equal((await appel('/c/78557')).status, 202)
  assert.deepEqual(l, [{ ref: 'main', inputs: { commune: '78557' } }])
})
test('une info récente, un essai récent ou une commune inconnue ne lancent rien', async () => {
  let l = monde({ lu: jour(0), actus: [] }); assert.equal((await (await appel('/c/78557')).json()).etat, 'a jour'); assert.equal(l.length, 0)
  l = monde({ lu: jour(9), essai: jour(0), actus: [] }); await appel('/c/78557'); assert.equal(l.length, 0)
  l = monde({}, 404); assert.equal((await appel('/c/99999')).status, 404); assert.equal((await appel('/c/../x')).status, 404); assert.equal(l.length, 0)
})
test('la lecture rend la fiche, et la clé ne sort jamais', async () => {
  monde({ lu: jour(3), actus: [] }); const r = await appel('/c/78557', 'GET'); assert.equal((await r.json()).lu, jour(3)); assert.equal(r.headers.get('authorization'), null)
})
