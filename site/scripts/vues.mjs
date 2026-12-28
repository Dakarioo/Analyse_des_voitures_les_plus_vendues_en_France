/**
 * Captures du site publié, pour le rapport et le README : npm run vues
 * SITE_URL permet de photographier une autre version, par exemple celle de « npm run preview ».
 */
import { mkdir } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'

const site =
  process.env.SITE_URL ??
  'https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/'
const folder = new URL('../../reports/captures_site/identite/', import.meta.url)
await mkdir(folder, { recursive: true })

const browser = await chromium.launch({ channel: 'chrome' })
const open = async (options) => {
  const page = await browser.newPage({ reducedMotion: 'reduce', ...options })
  await page.goto(site, { waitUntil: 'networkidle' })
  return page
}
/** Amène un élément sous l'en-tête, laisse les graphiques se charger, puis photographie l'écran. */
const shoot = async (page, selector, name) => {
  for (let i = 0; i < 3; i++) {
    await page
      .locator(selector)
      .first()
      .evaluate((element) => element.scrollIntoView())
    await page.waitForTimeout(350)
  }
  await page.waitForLoadState('networkidle')
  await page.screenshot({ path: fileURLToPath(new URL(`${name}.png`, folder)) })
}

const desktop = { viewport: { width: 1440, height: 900 } }
await Promise.all([
  (async () => {
    const page = await open(desktop)
    await shoot(page, '#introduction', '01_introduction')
    await shoot(page, '#modeles', '02_classement')
    await shoot(page, '#territoires .finding-chart', '03_carte')
  })(),
  (async () => {
    const page = await open(desktop)
    await shoot(page, '#donnees h3', '04_pipeline')
    await shoot(page, '#power-bi', '05_power_bi')
    await shoot(page, '#modele', '06_modele')
    await shoot(page, '#power-bi h3', '10_galerie')
    await shoot(page, '#marche', '11_marche')
    await shoot(page, '#methode', '12_methode')
    await shoot(page, '.footer', '13_pied_de_page')
  })(),
  (async () => {
    const page = await open({ viewport: { width: 768, height: 1024 } })
    await shoot(page, '#introduction', '14_tablette_introduction')
    await shoot(page, '#constructeurs .finding-chart', '07_tablette')
  })(),
  (async () => {
    const page = await open({ viewport: { width: 390, height: 844 }, isMobile: true })
    await shoot(page, '#introduction', '08_telephone_introduction')
    await shoot(page, '#modeles .finding-chart', '09_telephone_classement')
    await shoot(page, '#power-bi h3', '15_telephone_galerie')
  })(),
])
await browser.close()
