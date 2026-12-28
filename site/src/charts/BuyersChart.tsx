import { integer, percent } from '../lib/format'
import type { BuyerSeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { LineChart } from './LineChart'
import { ACCENT, INK } from './palette'

const COLORS: Record<string, string> = { 'Personne physique': INK, 'Personne morale': ACCENT }
const NAMES: Record<string, string> = {
  'Personne physique': 'Personnes physiques',
  'Personne morale': 'Personnes morales',
}
const START = 2019

/** Part de l'électrique chez les particuliers et chez les personnes morales. */
export function BuyersChart({ data }: { data: BuyerSeries }) {
  const from = data.annees.indexOf(START)
  const years = data.annees.slice(from)
  return (
    <ChartFrame
      title="Part de l'électrique selon l'acheteur"
      subtitle="En % des voitures neuves de chaque type d'acheteur"
      table={{
        columns: [
          'Année',
          ...data.acheteurs.flatMap(({ nom }) => [
            `${NAMES[nom]}, part`,
            `${NAMES[nom]}, voitures électriques`,
          ]),
        ],
        rows: data.annees.map((year, i) => [
          year,
          ...data.acheteurs.flatMap((buyer) => [
            percent(buyer.part_electrique_pct[i]!),
            integer(buyer.electriques[i]!),
          ]),
        ]),
      }}
    >
      <p className="legend">
        {data.acheteurs.map(({ nom }) => (
          <span key={nom}>
            <i style={{ background: COLORS[nom] }} /> {NAMES[nom]}
          </span>
        ))}
      </p>
      <LineChart
        years={years}
        lines={data.acheteurs.map((buyer) => ({
          name: NAMES[buyer.nom]!,
          values: buyer.part_electrique_pct.slice(from),
          color: COLORS[buyer.nom]!,
        }))}
        height={300}
        label="Part de l'électrique selon l'acheteur, par année"
        format={(value) => percent(value)}
        tick={(value) => percent(value, 0)}
      />
    </ChartFrame>
  )
}
