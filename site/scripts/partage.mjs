/**
 * Image de partage (1200 x 630) : le titre et le premier modèle de chaque année, lus dans les
 * données du site. À relancer quand ces données changent : npm run partage
 */
import { readFile } from 'node:fs/promises'
import { chromium } from '@playwright/test'

const read = (path) => readFile(new URL(path, import.meta.url), 'utf8')
const summary = JSON.parse(await read('../src/data/resume.json'))
const font = async (name) => {
  const file = new URL(`../node_modules/@fontsource/${name}.woff2`, import.meta.url)
  return `data:font/woff2;base64,${(await readFile(file)).toString('base64')}`
}
const face = async (family, name) =>
  `@font-face{font-family:'${family}';font-weight:600;src:url(${await font(name)})}`

const plate = ({ annee, modele }) => {
  const name = modele.split(' ')[1]
  return `<span class="plate${name === 'Clio' ? '' : ' plate-accent'}">
    <span class="plate-text">${name}</span>
    <span class="plate-band">${String(annee).slice(2)}</span></span>`
}
const html = `<style>
  ${await face('Barlow', 'barlow/files/barlow-latin-600-normal')}
  ${await face('Barlow Condensed', 'barlow-condensed/files/barlow-condensed-latin-600-normal')}
  ${await read('../src/styles/base.css')}
  ${await read('../src/styles/sections.css')}
  body { height: 630px; padding: 64px 68px; display: flex; flex-direction: column; font-weight: 600 }
  h1 { font-size: 84px }
  ol { display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-top: auto }
  .plate { display: flex; font-size: 56px }
  .plate-band { min-width: 0; font-size: 0.5em }
  .plate-text { padding-inline: 0.1em }
  p { margin-top: 26px; font-size: 25px; display: flex; justify-content: space-between }
  </style>
  <h1>Quelles voitures dominent<br>le marché français&nbsp;?</h1>
  <ol>${summary.modeles.premiers.map((item) => `<li>${plate(item)}</li>`).join('')}</ol>
  <p><span>Le modèle le plus immatriculé, année par année</span>
  <span class="author">Antonin CAVORY--DUPUIS</span></p>`

const browser = await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage({ viewport: { width: 1200, height: 630 } })
await page.setContent(html)
await page.evaluate(() => document.fonts.ready)
await page.screenshot({ path: 'public/partage.png' })
await browser.close()
