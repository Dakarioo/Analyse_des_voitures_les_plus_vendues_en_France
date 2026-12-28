import { AxeBuilder } from '@axe-core/playwright'
import { expect, parcourir, test } from './outils'

for (const width of [320, 390, 768, 1024, 1440, 1920])
  test.describe(`largeur ${width}`, () => {
    test.use({ viewport: { width, height: width < 600 ? 800 : 900 } })
    test('rien ne déborde et tout se charge', async ({ page }) => {
      await parcourir(page)
      const { total, shown, outside } = await page.evaluate(() => {
        const edge = document.documentElement.clientWidth
        return {
          shown: edge,
          total: document.documentElement.scrollWidth,
          outside: [...document.querySelectorAll('header *, main *, footer *')]
            .filter(
              (element) =>
                !element.closest('.table-scroll, .code, .visually-hidden, dialog') &&
                element.getBoundingClientRect().right > edge + 1,
            )
            .map((element) => element.outerHTML.slice(0, 80)),
        }
      })
      expect(outside).toEqual([])
      expect(total).toBe(shown)
      const broken = await page
        .locator('main img')
        .evaluateAll((images) =>
          (images as HTMLImageElement[])
            .filter((img) => img.checkVisibility() && !img.naturalWidth)
            .map((img) => img.src),
        )
      expect(broken).toEqual([])
    })
  })

for (const width of [390, 1440])
  test.describe(`accessibilité, largeur ${width}`, () => {
    test.use({ viewport: { width, height: 900 }, contextOptions: { reducedMotion: 'reduce' } })
    test('axe ne relève aucun manquement WCAG 2.2 AA', async ({ page }) => {
      await parcourir(page)
      const { violations } = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'])
        .analyze()
      expect(
        violations.map((item) => `${item.id} : ${item.nodes.map((n) => n.target).join(' | ')}`),
      ).toEqual([])
    })
  })

test('la fenêtre de la galerie est accessible', async ({ page }) => {
  await page.locator('.gallery-open').click()
  const { violations } = await new AxeBuilder({ page }).include('dialog').analyze()
  expect(violations.map((item) => item.id)).toEqual([])
})

test.describe('mouvement réduit', () => {
  test.use({ contextOptions: { reducedMotion: 'reduce' } })
  test('les animations et transitions sont neutralisées', async ({ page }) => {
    const slow = await page.evaluate(
      () =>
        [...document.querySelectorAll('*')].filter((element) => {
          const { animationDuration, transitionDuration } = getComputedStyle(element)
          return [animationDuration, transitionDuration].some((value) =>
            value.split(',').some((time) => Number.parseFloat(time) > 0.02),
          )
        }).length,
    )
    expect(slow).toBe(0)
  })
})
