import { defineConfig } from '@playwright/test'

const base = '/Analyse_des_voitures_les_plus_vendues_en_France/'
/** SITE_URL permet de lancer les mêmes tests sur le site publié. */
const published = process.env.SITE_URL

export default defineConfig({
  testDir: 'tests',
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  workers: 4,
  timeout: 30_000,
  reporter: [['list']],
  use: {
    baseURL: published ?? `http://localhost:4173${base}`,
    channel: 'chrome',
    locale: 'fr-FR',
    viewport: { width: 1440, height: 900 },
    screenshot: 'only-on-failure',
  },
  ...(published
    ? {}
    : {
        webServer: {
          command: 'npm run preview',
          url: `http://localhost:4173${base}`,
          reuseExistingServer: !process.env.CI,
        },
      }),
})
