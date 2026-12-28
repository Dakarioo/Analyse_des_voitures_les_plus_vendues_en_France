import { expect, graphique, lire, nombre, part, simple, test } from './outils'

const resume = lire('src/data/resume.json')

test('le menu mène aux cinq sections et signale la section affichée', async ({ page }) => {
  const menu = page.getByRole('navigation', { name: 'Sections' })
  await expect(menu.getByRole('link', { name: 'Étude' })).toHaveAttribute(
    'aria-current',
    'location',
  )
  for (const [name, id] of [
    ['Résultats', 'resultats'],
    ['Données et ETL', 'donnees'],
    ['Power BI', 'power-bi'],
    ['Méthode et limites', 'methode'],
  ] as const) {
    const link = menu.getByRole('link', { name })
    await link.click()
    await expect(page).toHaveURL(new RegExp(`#${id}$`))
    await expect(link).toHaveAttribute('aria-current', 'location')
    await expect(page.locator(`#${id} h2`).first()).toBeInViewport()
  }
  await page.reload()
  await expect(menu.getByRole('link', { name: 'Méthode et limites' })).toHaveAttribute(
    'aria-current',
    'location',
  )
})

test('le lien d’évitement et le clavier atteignent le contenu', async ({ page }) => {
  await page.keyboard.press('Tab')
  const skip = page.getByRole('link', { name: 'Aller au contenu' })
  await expect(skip).toBeFocused()
  await expect(skip).toBeInViewport()
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/#contenu$/)
})

test('la souris et les flèches lisent la courbe du marché', async ({ page }) => {
  const plot = (await graphique(page, 'marche')).getByRole('slider')
  await plot.scrollIntoViewIfNeeded()
  const box = (await plot.boundingBox())!
  await page.mouse.move(box.x + box.width - 8, box.y + 80)
  await expect(plot.locator('.tooltip')).toContainText('2025')
  expect(simple(await plot.locator('.tooltip').innerText())).toContain(nombre(resume.marche.volume))
  await page.mouse.move(5, 5)
  await expect(plot.locator('.tooltip')).toHaveCount(0)

  await plot.focus()
  await page.keyboard.press('Home')
  await expect(plot).toHaveAttribute('aria-valuetext', /^2011/)
  await page.keyboard.press('ArrowRight')
  await expect(plot).toHaveAttribute('aria-valuetext', /^2012/)
  await page.keyboard.press('Escape')
  await expect(plot.locator('.tooltip')).toHaveCount(0)
})

test('chaque graphique donne ses valeurs au clavier', async ({ page }) => {
  for (const id of [
    'marche',
    'modeles',
    'constructeurs',
    'energies',
    'territoires',
    'recent-marche',
    'recent-acheteurs',
  ]) {
    const plot = (await graphique(page, id)).getByRole('slider').last()
    await plot.focus()
    await page.keyboard.press('End')
    await expect(plot.locator('.tooltip')).toBeVisible()
    await page.keyboard.press('ArrowLeft')
    await expect(plot).toHaveAttribute('aria-valuetext', /\d/)
  }
})

test('le classement change d’année et suit un modèle', async ({ page }) => {
  const frame = await graphique(page, 'modeles')
  const year = frame.getByRole('slider', { name: 'Année du classement' })
  await year.focus()
  await page.keyboard.press('Home')
  await expect(frame.locator('output')).toHaveText('2011')
  await expect(frame.locator('.frame-title')).toHaveText('Dix premiers modèles de 2011')
  await expect(frame.getByRole('button', { name: 'Année précédente' })).toBeDisabled()

  await frame.locator('.ranking').getByRole('button', { name: 'Renault Clio' }).click()
  await expect(
    frame.getByRole('slider', { name: 'Rang de la Renault Clio par année' }),
  ).toBeVisible()
  await frame.getByLabel('Suivre un modèle').selectOption({ label: 'Peugeot 208' })
  const path = frame.getByRole('slider', { name: 'Rang de la Peugeot 208 par année' })
  await path.focus()
  await page.keyboard.press('End')
  await expect(path).toHaveAttribute('aria-valuetext', /^2025 : 2e/)
})

test('les marques et les énergies se filtrent', async ({ page }) => {
  const brands = await graphique(page, 'constructeurs')
  await expect(brands.locator('path.line')).toHaveCount(5)
  await brands.getByRole('button', { name: 'Volkswagen' }).click()
  await expect(brands.locator('path.line')).toHaveCount(4)
  await brands.getByLabel('Ajouter').selectOption('Toyota')
  await expect(brands.locator('.end-label', { hasText: 'Toyota' })).toBeVisible()
  await brands.getByLabel('Ajouter').selectOption('')
  for (const name of ['Renault', 'Peugeot', 'Citroën', 'Dacia'])
    await brands.getByRole('button', { name }).click()
  await expect(brands.getByText('Choisir au moins une marque')).toBeVisible()

  const energies = await graphique(page, 'energies')
  const electric = energies.getByRole('button', { name: 'Électrique et hydrogène' })
  await electric.click()
  await expect(electric).toHaveAttribute('aria-pressed', 'true')
  expect(simple(await energies.locator('svg').innerHTML())).toContain(
    part(resume.energies.electrique_pct).replace(' ', '&nbsp;'),
  )
  await energies.getByRole('button', { name: 'Tout afficher' }).click()
  await expect(electric).toHaveAttribute('aria-pressed', 'false')
})

test('la carte répond au clic, au survol et à la liste', async ({ page }) => {
  const frame = await graphique(page, 'territoires')
  await expect(frame.locator('.map-name')).toContainText('Hauts-de-Seine')
  expect(simple(await frame.locator('.map-value').innerText())).toBe(
    part(resume.territoires.premiers[0].part_pct),
  )
  await frame.getByRole('combobox', { name: 'Département' }).selectOption('976')
  await expect(frame.locator('.map-note')).toContainText('101e département sur 101')

  // Paris se choisit dans l'agrandissement.
  const paris = frame.locator('.map-zoom path').first()
  await paris.click()
  await page.mouse.move(5, 5)
  await expect(frame.locator('.map-name')).toContainText('Paris')
  await expect(frame.getByRole('combobox', { name: 'Département' })).toHaveValue('75')
  await frame.getByRole('button', { name: 'Diesel' }).click()
  await expect(frame.locator('.frame-title')).toHaveText('Part du diesel par département, 2025')
})

test('les étapes, les contrôles et les libellés se consultent', async ({ page }) => {
  const steps = page.getByRole('tablist', { name: 'Étapes du pipeline' })
  await steps.getByRole('tab', { name: 'Validation' }).click()
  await expect(page.locator('.stage-detail')).toContainText('Validation')
  await page.keyboard.press('ArrowRight')
  await expect(steps.getByRole('tab', { name: 'Gold' })).toBeFocused()
  await expect(page.locator('.stage-detail')).toContainText('Gold')

  await expect(page.locator('.quality-grid button')).toHaveCount(28)
  await expect(page.locator('.quality-grid .is-alert')).toHaveCount(4)
  await page.locator('.quality-grid').getByText('A3', { exact: true }).click()
  await expect(page.locator('.quality-detail')).toContainText('2016')

  const label = page.getByLabel('Modèle normalisé')
  const options = await label.locator('option').allInnerTexts()
  await label.selectOption({ label: options.at(-1)! })
  await expect(page.locator('.labels .caption')).toContainText(options.at(-1)!)
})

test('la galerie s’ouvre, se parcourt au clavier et rend le focus', async ({ page }) => {
  const open = page.locator('.gallery-open')
  await page
    .locator('.gallery ol')
    .getByRole('button', { name: /Évolution historique/ })
    .click()
  await expect(open.locator('img')).toHaveAttribute('src', /03_evolution_historique/)
  await open.click()
  const viewer = page.getByRole('dialog', { name: 'Captures du rapport Power BI' })
  await expect(viewer).toContainText('3 sur 5')
  await page.keyboard.press('ArrowRight')
  await expect(viewer).toContainText('4 sur 5')
  const image = viewer.locator('.viewer-image img')
  await expect
    .poll(() => image.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth))
    .toBe(1443)
  await page.keyboard.press('ArrowLeft')
  await page.keyboard.press('ArrowLeft')
  await expect(viewer).toContainText('2 sur 5')
  await page.keyboard.press('Escape')
  await expect(viewer).toBeHidden()
  await expect(open).toBeFocused()
})

test('le schéma ne montre que les relations du modèle Power BI', async ({ page }) => {
  const { relations } = lire('src/data/powerbi.json')
  const canvas = page.locator('.schema-canvas')
  await expect(canvas.locator('path')).toHaveCount(relations.length)
  await canvas.getByRole('button', { name: /dim_geographie/ }).click()
  await expect(canvas.locator('path.is-active')).toHaveCount(1)
  await expect(page.locator('.schema-detail')).toContainText('fait_immatriculations_geographiques')
})

test.describe('sur téléphone', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true })

  test('le menu s’ouvre, se ferme et navigue', async ({ page }) => {
    const toggle = page.getByRole('button', { name: 'Menu' })
    const menu = page.getByRole('navigation', { name: 'Sections' })
    await expect(menu).toBeHidden()
    await toggle.tap()
    await expect(menu).toBeVisible()
    await menu.getByRole('link', { name: 'Power BI' }).focus()
    await page.keyboard.press('Escape')
    await expect(toggle).toBeFocused()
    await expect(menu).toBeHidden()
    await toggle.tap()
    await menu.getByRole('link', { name: 'Power BI' }).tap()
    await expect(menu).toBeHidden()
    await expect(page.locator('#power-bi h2')).toBeInViewport()
  })

  test('le doigt lit un graphique et le schéma devient une liste', async ({ page }) => {
    const plot = (await graphique(page, 'marche')).getByRole('slider')
    await plot.scrollIntoViewIfNeeded()
    const box = (await plot.boundingBox())!
    await page.touchscreen.tap(box.x + box.width - 6, box.y + 90)
    await expect(plot.locator('.tooltip')).toContainText('2025')
    await expect(page.locator('.schema-canvas')).toBeHidden()
    await expect(page.locator('.schema-list > li')).toHaveCount(3)
  })
})
