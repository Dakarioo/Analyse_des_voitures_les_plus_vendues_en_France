// Convertit les captures du rapport Power BI en WebP, à deux largeurs.
// Les originaux restent dans powerbi/exports/captures : rien n'est dupliqué dans Git.
import { mkdir, readdir } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

const source = new URL('../../powerbi/exports/captures/', import.meta.url)
const target = new URL('../public/captures/', import.meta.url)
// Les deux dernières lignes de pixels montrent la barre d'onglets de Power BI Desktop.
const page = { left: 0, top: 0, width: 1443, height: 810 }
await mkdir(target, { recursive: true })

const files = (await readdir(source)).filter((name) => /^0[1-5]_.*\.png$/.test(name))
if (files.length !== 5) throw new Error(`5 captures attendues, ${files.length} trouvées`)

await Promise.all(
  files.flatMap((name) => {
    const image = sharp(fileURLToPath(new URL(name, source))).extract(page)
    const stem = name.replace('.png', '')
    return [
      image
        .clone()
        .webp({ quality: 92, effort: 6 })
        .toFile(fileURLToPath(new URL(`${stem}.webp`, target))),
      image
        .clone()
        .resize(860)
        .webp({ quality: 86, effort: 6 })
        .toFile(fileURLToPath(new URL(`${stem}-860.webp`, target))),
    ]
  }),
)
console.log(`${files.length} captures converties`)
