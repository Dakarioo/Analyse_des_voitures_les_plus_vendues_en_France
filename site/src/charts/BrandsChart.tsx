import { useState } from 'react'
import { percent } from '../lib/format'
import type { BrandSeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { LineChart } from './LineChart'
import { BRAND, INK } from './palette'

const MAIN = Object.keys(BRAND)

/** Parts de marché : cinq marques à afficher ou masquer, plus une marque au choix. */
export function BrandsChart({ data }: { data: BrandSeries }) {
  const [hidden, setHidden] = useState<string[]>([])
  const [extra, setExtra] = useState('')
  const parts = (name: string) => data.marques.find((brand) => brand.nom === name)!.parts_pct
  const lines = [
    ...MAIN.filter((name) => !hidden.includes(name)).map((name) => ({
      name,
      values: parts(name),
      color: BRAND[name]!,
    })),
    ...(extra ? [{ name: extra, values: parts(extra), color: INK, dashed: true }] : []),
  ]
  const toggle = (name: string) =>
    setHidden(hidden.includes(name) ? hidden.filter((h) => h !== name) : [...hidden, name])

  return (
    <ChartFrame
      title="Part de marché des constructeurs"
      subtitle="En % des immatriculations déclarées à l'AEE. Marques, et non groupes"
      table={{
        columns: ['Marque', ...data.annees.map(String)],
        rows: data.marques.map((brand) => [
          brand.nom,
          ...brand.parts_pct.map((value) => (value === null ? 'absente' : percent(value))),
        ]),
      }}
    >
      <div className="controls">
        <div className="chips" role="group" aria-label="Marques affichées">
          {MAIN.map((name) => (
            <button
              key={name}
              type="button"
              aria-pressed={!hidden.includes(name)}
              onClick={() => toggle(name)}
            >
              <i style={{ background: BRAND[name] }} />
              {name}
            </button>
          ))}
        </div>
        <label>
          Ajouter{' '}
          <select value={extra} onChange={(event) => setExtra(event.target.value)}>
            <option value="">aucune autre marque</option>
            {data.marques
              .filter((brand) => !MAIN.includes(brand.nom))
              .map((brand) => (
                <option key={brand.nom}>{brand.nom}</option>
              ))}
          </select>
        </label>
      </div>
      {lines.length ? (
        <LineChart
          years={data.annees}
          lines={lines}
          height={400}
          label="Part de marché des constructeurs par année"
          format={(value) => percent(value)}
          tick={(value) => percent(value, 0)}
          endLabels={112}
        />
      ) : (
        <p className="empty">Choisir au moins une marque pour afficher le graphique.</p>
      )}
    </ChartFrame>
  )
}
