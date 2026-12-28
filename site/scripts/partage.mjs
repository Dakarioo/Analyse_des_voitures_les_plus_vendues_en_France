/** Génère la carte de partage à partir de la page compilée. npm run build puis npm run partage. */
import { copyFile } from 'node:fs/promises'
import { chromium } from '@playwright/test'
import { preview } from 'vite'

const server = await preview({ preview: { host: '127.0.0.1', port: 0 } })
try {
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 630 } })
    await page.goto(server.resolvedUrls.local[0], { waitUntil: 'networkidle' })
    await page.addStyleTag({
      content: `
    .header,.actions,.lead,.leaders,.key-figures{display:none}
    .hero{padding-block:60px 100px}
    .hero h1{font-size:62px;margin-block:30px}
    .eyebrow,.byline{font-size:18px}
    .metrics{padding-block:22px;margin-top:-38px}
    .metrics dt{font-size:17px}
    .metrics small{font-size:14px}
    .cover-art{width:60%;left:auto}
    .cover-art img{mask-image:linear-gradient(90deg,transparent 4%,black 16%)}
  `,
    })
    await page.evaluate(() => document.fonts.ready)
    await page.screenshot({ path: 'public/partage.png' })
    await copyFile('public/partage.png', 'dist/partage.png')
  } finally {
    await browser.close()
  }
} finally {
  await server.close()
}
