import { existsSync, readFileSync } from 'node:fs'
import { expect, graphique, lire, nombre, part, simple, tableau, test, variation } from './outils'

const resume = lire('src/data/resume.json')
const etl = lire('src/data/etl.json')
const serie = (name: string) => lire(`public/data/${name}.json`)

test('les chiffres cités sont ceux des données', async ({ page }) => {
  const text = simple(await page.locator('main').innerText())
  const { marche, modeles, marques, energies, territoires, acheteurs, recent } = resume
  for (const expected of [
    nombre(marche.volume),
    variation(marche.variation_2019_pct),
    nombre(marche.moyenne_avant),
    nombre(marche.moyenne_apres),
    `${nombre(-marche.chute_2020)} voitures de moins`,
    `${modeles.annees_en_tete} sur ${modeles.premiers.length}`,
    `la Clio réunit ${part(modeles.clio.part_pct)}`,
    `de ${part(marques.citroen.debut_pct)} à ${part(marques.citroen.fin_pct)}`,
    `${part(marques.dacia.fin_pct)}`,
    part(energies.hybrides_pct),
    `de ${part(energies.diesel_debut_pct)} en 2011 à ${part(energies.diesel_fin_pct)}`,
    `${nombre(energies.electriques)} voitures`,
    `${part(territoires.metropole_pct)}`,
    `contre ${part(territoires.outre_mer_pct)} outre-mer`,
    `${nombre(recent.cumul)} voitures, contre ${nombre(recent.cumul_precedent)}`,
    `${part(acheteurs.morales_du_marche_pct)} des immatriculations`,
    `${nombre(etl.tables_gold)} tables`,
  ])
    expect(text).toContain(expected)
})

test('le tableau du marché reprend la série annuelle', async ({ page }) => {
  const { annees, volumes, variations_pct } = serie('marche')
  expect(await tableau(await graphique(page, 'marche'))).toEqual(
    annees.map((year: number, i: number) => [
      String(year),
      nombre(volumes[i]),
      variations_pct[i] === null ? 'sans objet' : variation(variations_pct[i]),
    ]),
  )
})

test('le classement suit les données pour chaque année', async ({ page }) => {
  const { annees, modeles } = serie('modeles')
  const frame = await graphique(page, 'modeles')
  for (let i = annees.length - 1; i >= 0; i--) {
    await expect(frame.locator('output')).toHaveText(String(annees[i]))
    const expected = modeles
      .filter((m: { rangs: number[] }) => m.rangs[i] !== null && m.rangs[i]! <= 10)
      .sort((a: { rangs: number[] }, b: { rangs: number[] }) => a.rangs[i]! - b.rangs[i]!)
      .map((m: { nom: string; rangs: number[]; parts_pct: number[]; volumes: number[] }) => [
        m.nom,
        String(m.rangs[i]),
        part(m.parts_pct[i]!, 2),
        nombre(m.volumes[i]!),
      ])
    expect(expected).toHaveLength(10)
    expect((await tableau(frame)).map((row) => row.slice(0, 4))).toEqual(expected)
    if (i) await frame.getByRole('button', { name: 'Année précédente' }).click()
  }
})

test('les parts des marques et des énergies reprennent les séries', async ({ page }) => {
  const { marques } = serie('marques')
  expect(await tableau(await graphique(page, 'constructeurs'))).toEqual(
    marques.map((brand: { nom: string; parts_pct: (number | null)[] }) => [
      brand.nom,
      ...brand.parts_pct.map((value) => (value === null ? 'absente' : part(value))),
    ]),
  )
  const { annees, groupes } = serie('energies')
  expect(await tableau(await graphique(page, 'energies'))).toEqual(
    annees.map((year: number, i: number) => [
      String(year),
      ...groupes.map((group: { parts_pct: number[] }) => part(group.parts_pct[i]!)),
    ]),
  )
})

test('la carte reprend les parts de chaque énergie', async ({ page }) => {
  type Area = { code: string; nom: string; volumes: number[]; parts_pct: Record<string, number[]> }
  const { annees, departements } = serie('territoires') as {
    annees: number[]
    departements: Area[]
  }
  const frame = await graphique(page, 'territoires')
  for (const [label, key] of [
    ['Électrique', 'electrique'],
    ['Hybride', 'hybride'],
    ['Essence', 'essence'],
    ['Diesel', 'diesel'],
  ] as const) {
    await frame.getByRole('button', { name: label }).click()
    for (const i of [annees.length - 1, 0]) {
      await frame.getByLabel('Année').selectOption(String(i))
      const shown = new Map((await tableau(frame)).map(([name, ...cells]) => [name, cells]))
      expect(shown.size).toBe(101)
      for (const area of departements)
        expect(shown.get(`${area.nom} (${area.code})`)!.slice(1)).toEqual([
          part(area.parts_pct[key]![i]!),
          nombre(area.volumes[i]!),
        ])
    }
  }
})

test("2026 n'est comparée qu'aux mois publiés", async ({ page }) => {
  const { mois, precedente, courante } = serie('marche').mensuel
  const rows = await tableau(await graphique(page, 'recent-marche'))
  expect(rows).toEqual(
    mois.map((month: string, i: number) =>
      courante[i] == null
        ? [month, nombre(precedente[i]), 'non publié', 'pas encore publié']
        : [
            month,
            nombre(precedente[i]),
            nombre(courante[i]),
            variation((100 * (courante[i] - precedente[i])) / precedente[i]),
          ],
    ),
  )
  const { annees, acheteurs } = serie('acheteurs')
  expect(await tableau(await graphique(page, 'recent-acheteurs'))).toEqual(
    annees.map((year: number, i: number) => [
      String(year),
      ...acheteurs.flatMap((buyer: { part_electrique_pct: number[]; electriques: number[] }) => [
        part(buyer.part_electrique_pct[i]!),
        nombre(buyer.electriques[i]!),
      ]),
    ]),
  )
})

test('les liens vers le dépôt désignent des fichiers existants', async ({ page }) => {
  const root = new URL('../../', import.meta.url)
  const seen = new Set<string>()
  for (const label of ['Étapes du pipeline', 'Extraits du code', 'Mesures DAX']) {
    for (const tab of await page.getByRole('tablist', { name: label }).getByRole('tab').all()) {
      await tab.click()
      for (const link of await page.locator('a[href*="github.com/Dakarioo"]').all())
        seen.add((await link.getAttribute('href'))!)
    }
  }
  let checked = 0
  for (const href of seen) {
    const path = href.match(/\/(?:blob|tree|raw)\/main\/([^#]+)(?:#L(\d+)-L(\d+))?/)
    if (!path) continue
    const target = new URL(path[1]!, root)
    expect(existsSync(target), href).toBe(true)
    if (path[3])
      expect(readFileSync(target, 'utf8').split('\n').length).toBeGreaterThanOrEqual(+path[3])
    checked++
  }
  expect(checked).toBeGreaterThan(12)
})

test.describe('sans JavaScript', () => {
  test.use({ javaScriptEnabled: false })
  test('le texte et les chiffres restent lisibles', async ({ page }) => {
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(
      /Quelles voitures dominent le marché français/,
    )
    const text = simple(await page.locator('body').innerText())
    expect(text).toContain(nombre(resume.marche.volume))
    expect(text).toContain('Antonin CAVORY--DUPUIS')
    expect(text).toContain("Une immatriculation n'est pas une vente")
  })
})

test('la page est décrite pour les moteurs et le partage', async ({ page, request }) => {
  await expect(page.locator('html')).toHaveAttribute('lang', 'fr')
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', /ETL/)
  await expect(page.locator('meta[property="og:title"]')).toHaveCount(1)
  for (const file of ['partage.png', 'favicon.svg'])
    expect((await request.get(new URL(file, page.url()).href)).status()).toBe(200)
})

test('la couverture date le total officiel et distingue les volumes de l’ETL', async ({ page }) => {
  const metrics = page.locator('.metrics')
  const plate = metrics.locator('.plate')
  await expect(plate.locator('.plate-year')).toHaveText(String(resume.derniere_annee).slice(-2))
  expect(simple(await plate.locator('.plate-text').innerText())).toBe(nombre(resume.marche.volume))
  const labels = simple(await metrics.innerText())
  expect(labels).toContain(variation(resume.marche.variation_2019_pct))
  expect(labels).toContain(Math.floor(lire('src/data/etl.json').lignes_lues / 1e6) + ' M')
  await expect(page.locator('.leaders li')).toHaveCount(resume.modeles.premiers.length)
  await expect(page.locator('.byline .author')).toHaveText('Antonin CAVORY--DUPUIS')
})
