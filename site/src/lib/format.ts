/** Écriture française des nombres. Aucune valeur n'est calculée ici, seulement mise en forme. */

const NBSP = '\u00a0'
const whole = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 })
const decimals = [0, 1, 2].map(
  (digits) =>
    new Intl.NumberFormat('fr-FR', {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }),
)

/** Signe moins, et espace insécable ordinaire : l'espace fine se voit à peine dans Barlow. */
const minus = (text: string) => text.replace('-', '\u2212').replaceAll('\u202f', NBSP)

/** Espaces insécables de la ponctuation française, pour les textes lus dans les données. */
export const french = (text: string) =>
  text.replace(/ (?=[:;?!%»])/g, NBSP).replaceAll('« ', `«${NBSP}`)

export const integer = (value: number) => minus(whole.format(value))

export const percent = (value: number, digits = 1) =>
  `${minus(decimals[digits]!.format(value))}${NBSP}%`

export const signedPercent = (value: number, digits = 1) =>
  `${value > 0 ? '+' : ''}${percent(value, digits)}`

/** 2 258 277 devient « 2,3 M » : réservé aux graduations. */
export const millions = (value: number) =>
  value === 0 ? '0' : `${decimals[1]!.format(value / 1e6)}${NBSP}M`

export const megabytes = (bytes: number) => `${decimals[1]!.format(bytes / 1e6)}${NBSP}Mo`
export const gigabytes = (bytes: number) => `${decimals[1]!.format(bytes / 1e9)}${NBSP}Go`

export const ordinal = (rank: number) => (rank === 1 ? '1er' : `${rank}e`)

export const list = (items: (string | number)[]) =>
  new Intl.ListFormat('fr-FR', { type: 'conjunction' }).format(items.map(String))

export const day = (iso: string) =>
  new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long', timeZone: 'UTC' }).format(new Date(iso))
