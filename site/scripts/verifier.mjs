/**
 * Contrôle le site public : la bonne version est en ligne, et chaque ressource répond.
 *   node scripts/verifier.mjs [index-xxxx.js]
 */
import { readdir } from 'node:fs/promises'
import { setTimeout as wait } from 'node:timers/promises'

const site = 'https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/'
const expected = process.argv[2] ?? ''
const attempts = 24

let page = ''
for (let i = 1; ; i++) {
  const response = await fetch(`${site}?v=${Date.now()}`)
  page = await response.text()
  if (response.ok && page.includes(expected)) break
  if (i === attempts)
    throw new Error(`Version attendue absente : statut ${response.status}, ${expected}`)
  await wait(15_000)
}

const series = await readdir(new URL('../public/data/', import.meta.url))
const captures = [...page.matchAll(/[\w./-]+\.webp/g)].map(([path]) => path)
const assets = [...page.matchAll(/(?:href|src)="([^"#]+\.(?:js|css|woff2|svg))"/g)].map(
  ([, path]) => path,
)
const pbix = page.match(/href="(https:\/\/github\.com\/[^"]+\.pbix)"/)?.[1]
if (!pbix || assets.length < 4 || captures.length < 2)
  throw new Error('Liens attendus absents de la page')

const targets = new Set(
  [...assets, ...captures, ...series.map((name) => `data/${name}`), 'partage.png', pbix].map(
    (path) => new URL(path, site).href,
  ),
)
const failures = []
await Promise.all(
  [...targets].map(async (url) => {
    const { ok, status, headers } = await fetch(url, { method: 'HEAD' })
    console.log(status, headers.get('content-length') ?? '', url)
    if (!ok) failures.push(`${status} ${url}`)
  }),
)
if (failures.length) throw new Error(failures.join('\n'))
console.log(`${targets.size} ressources accessibles, version ${expected || 'non précisée'}`)
