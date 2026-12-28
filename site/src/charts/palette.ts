import type { AreaEnergy, EnergyKey } from '../lib/series'

/** Couleurs du rapport Power BI (docs/10_DESIGN_POWERBI.md). Une catégorie garde la sienne. */
export const INK = '#10233f'
export const ACCENT = '#d33039'
export const UP = '#1f7a5c'
export const DOWN = '#b52230'

export const ENERGY: Record<EnergyKey, string> = {
  essence: '#3e6fb0',
  diesel: '#9a4f2e',
  hybride: '#d9a02e',
  rechargeable: '#8a63b8',
  electrique: '#0e8f78',
  gaz: '#a9b1bb',
}

export const BRAND: Record<string, string> = {
  Renault: '#c98f1e',
  Peugeot: '#2f66b0',
  Citroën: '#c8442b',
  Dacia: '#12957e',
  Volkswagen: '#62b5e0',
}

/** Cinq pas d'une seule teinte, du clair au foncé, pour la carte. */
export const RAMPS: Record<AreaEnergy, string[]> = {
  electrique: ['#d5eae6', '#9fd0c7', '#66b3a6', '#38837a', '#0a5449'],
  hybride: ['#f8e9c9', '#ecc987', '#d9a02e', '#a97712', '#6b4a08'],
  essence: ['#dbe5f2', '#a9c1e0', '#6f97ca', '#3e6fb0', '#1f4277'],
  diesel: ['#f2ddd2', '#dcae97', '#bf7a58', '#9a4f2e', '#5f2c15'],
}
