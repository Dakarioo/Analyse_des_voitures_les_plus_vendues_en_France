import { readFileSync } from 'node:fs'
import { type Locator, type Page, expect, test as base } from '@playwright/test'

/** Ouvre le site et refuse toute erreur de console ou ressource manquante, dans chaque test. */
export const test = base.extend<{ sansErreur: void }>({
  sansErreur: [
    async ({ page }, use) => {
      const problems: string[] = []
      page.on('console', (message) => {
        if (['error', 'warning'].includes(message.type())) problems.push(message.text())
      })
      page.on('pageerror', (error) => problems.push(error.message))
      page.on('response', (response) => {
        if (response.status() >= 400) problems.push(`${response.status()} ${response.url()}`)
      })
      await page.goto('./')
      await use()
      expect(problems).toEqual([])
    },
    { auto: true },
  ],
})
export { expect }

export const lire = (path: string) =>
  JSON.parse(readFileSync(new URL(`../${path}`, import.meta.url), 'utf8'))

/** Écriture française, refaite ici pour ne pas contrôler le site avec sa propre fonction. */
export const nombre = (value: number, digits = 0) =>
  value
    .toLocaleString('fr-FR', { minimumFractionDigits: digits, maximumFractionDigits: digits })
    .replace('-', '−')
    .replace(/\s/g, ' ')
export const part = (value: number, digits = 1) => `${nombre(value, digits)} %`
export const variation = (value: number) => `${value > 0 ? '+' : ''}${part(value)}`

/** Texte affiché, espaces insécables ramenées à des espaces simples. */
export const simple = (text: string) => text.replace(/\s+/g, ' ').trim()

/** Cadre d'un graphique, amené à l'écran pour que ses données se chargent. */
export async function graphique(page: Page, id: string): Promise<Locator> {
  await page.locator(`#${id}`).scrollIntoViewIfNeeded()
  const frame = page.locator(`#${id} figure.frame`)
  await expect(frame).toBeVisible()
  await frame.scrollIntoViewIfNeeded()
  return frame
}

/** Valeurs du tableau placé sous un graphique, ligne par ligne. */
export async function tableau(frame: Locator): Promise<string[][]> {
  const rows = await frame
    .locator('tbody tr')
    .evaluateAll((lines) =>
      lines.map((line) => [...line.children].map((cell) => cell.textContent ?? '')),
    )
  return rows.map((row) => row.map(simple))
}

/** Fait défiler toute la page : graphiques et images différés se chargent. */
export async function parcourir(page: Page) {
  for (let previous = -1; ;) {
    const position = await page.evaluate(() => {
      scrollBy({ top: innerHeight * 0.8, behavior: 'instant' })
      return scrollY
    })
    if (position === previous) break
    previous = position
    await page.waitForTimeout(60)
  }
  await page.waitForLoadState('networkidle')
  await expect(page.getByText('Chargement du graphique')).toHaveCount(0)
}
