import { useEffect, useState } from 'react'

type Values = (number | null)[]

export interface MarketSeries {
  annees: number[]
  volumes: number[]
  variations_pct: Values
  mensuel: {
    annee: number
    mois_publies: number
    mois: string[]
    precedente: number[]
    courante: Values
  }
  perimetre: { annees: number[]; ecarts_pct: number[]; ruptures: number[]; provisoires: number[] }
}

export interface ModelSeries {
  annees: number[]
  provisoires: number[]
  totaux: number[]
  modeles: {
    id: number
    nom: string
    marque: string
    volumes: Values
    parts_pct: Values
    rangs: Values
    evolutions_pct: Values
  }[]
}

export interface BrandSeries {
  annees: number[]
  marques: { nom: string; parts_pct: Values }[]
}

export type EnergyKey = 'essence' | 'diesel' | 'hybride' | 'rechargeable' | 'electrique' | 'gaz'

export interface EnergySeries {
  annees: number[]
  groupes: { cle: EnergyKey; nom: string; volumes: number[]; parts_pct: number[] }[]
}

export type AreaEnergy = 'electrique' | 'hybride' | 'essence' | 'diesel'

export interface AreaSeries {
  annees: number[]
  france: Record<AreaEnergy, number[]>
  departements: {
    code: string
    nom: string
    region: string
    volumes: number[]
    parts_pct: Record<AreaEnergy, number[]>
  }[]
}

export interface MapSeries {
  largeur: number
  hauteur: number
  contours: Record<string, string>
  /** Paris et la petite couronne, agrandis. */
  encart: { largeur: number; hauteur: number; contours: Record<string, string> }
}

export interface BuyerSeries {
  annees: number[]
  acheteurs: {
    nom: string
    electriques: number[]
    part_electrique_pct: number[]
    part_du_marche_pct: number[]
  }[]
}

interface Catalogue {
  marche: MarketSeries
  modeles: ModelSeries
  marques: BrandSeries
  energies: EnergySeries
  territoires: AreaSeries
  carte: MapSeries
  acheteurs: BuyerSeries
}

const pending = new Map<string, Promise<unknown>>()

export const seriesUrl = (name: keyof Catalogue) => `${import.meta.env.BASE_URL}data/${name}.json`

function load<Name extends keyof Catalogue>(name: Name): Promise<Catalogue[Name]> {
  let request = pending.get(name)
  if (!request) {
    request = fetch(seriesUrl(name)).then((response) => {
      if (!response.ok) throw new Error(`${name} : réponse ${response.status}`)
      return response.json()
    })
    pending.set(name, request)
    // Un échec réseau ne doit pas condamner les essais suivants.
    request.catch(() => pending.delete(name))
  }
  return request as Promise<Catalogue[Name]>
}

export type Loaded<T> = { state: 'waiting' } | { state: 'failed' } | { state: 'ready'; data: T }

type Tuple<Names extends readonly (keyof Catalogue)[]> = {
  -readonly [Index in keyof Names]: Catalogue[Names[Index]]
}

/** Charge des séries quand `active` devient vrai, une seule fois pour toute la page. */
export function useSeries<const Names extends readonly (keyof Catalogue)[]>(
  names: Names,
  active: boolean,
): Loaded<Tuple<Names>> {
  const [result, setResult] = useState<Loaded<Tuple<Names>>>({ state: 'waiting' })
  const key = names.join()
  useEffect(() => {
    if (!active) return
    let alive = true
    Promise.all(key.split(',').map((name) => load(name as keyof Catalogue))).then(
      (data) => alive && setResult({ state: 'ready', data: data as Tuple<Names> }),
      () => alive && setResult({ state: 'failed' }),
    )
    return () => {
      alive = false
    }
  }, [key, active])
  return result
}

export type SeriesName = keyof Catalogue
export type SeriesOf<Names extends readonly SeriesName[]> = Tuple<Names>
