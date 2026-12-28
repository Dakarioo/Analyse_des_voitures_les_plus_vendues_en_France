// Écrit le texte de la page dans index.html : lisible sans attendre le JavaScript.
import { readFile, readdir, writeFile } from 'node:fs/promises'
import { createServer } from 'vite'

const page = new URL('../dist/index.html', import.meta.url)
const vite = await createServer({ server: { middlewareMode: true }, appType: 'custom' })
try {
  const { render } = await vite.ssrLoadModule('/src/entry-server.tsx')
  const template = await readFile(page, 'utf8')
  const empty = '<div id="root"></div>'
  if (!template.includes(empty)) throw new Error('Point de montage introuvable dans index.html')

  const assets = await readdir(new URL('../dist/assets/', import.meta.url))
  const preload = [
    'barlow-latin-400-normal',
    'barlow-latin-700-normal',
    'barlow-condensed-latin-700-normal',
  ]
    .map((stem) => assets.find((name) => name.startsWith(stem) && name.endsWith('.woff2')))
    .map((name) => {
      if (!name) throw new Error('Police introuvable dans dist/assets')
      return `<link rel="preload" href="${vite.config.base}assets/${name}" as="font" type="font/woff2" crossorigin />`
    })
    .join('\n    ')

  const html = template
    .replace('</head>', `  ${preload}\n  </head>`)
    .replace(empty, () => `<div id="root">${render()}</div>`)
  await writeFile(page, html)
  console.log(`index.html : ${(html.length / 1024).toFixed(0)} ko, texte inclus`)
} finally {
  await vite.close()
}
